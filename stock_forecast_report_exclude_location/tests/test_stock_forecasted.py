# Copyright 2026 Camptocamp SA
# @author Iván Todorovich <ivan.todorovich@camptocamp.com>
# @author Simone Orsi <simahawk@gmail.com>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl)

from odoo.fields import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestStockForecastedExcludeLocation(TransactionCase):
    """Goods in excluded locations are left out of the forecast."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.product = cls.env["product.product"].create(
            {"name": "Held Widget", "type": "consu", "is_storable": True}
        )
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        # Next to the stock location, like the quality control location.
        cls.held_location = cls.env["stock.location"].create(
            {
                "name": "Held",
                "usage": "internal",
                "location_id": cls.warehouse.view_location_id.id,
                "exclude_from_forecast_report": True,
            }
        )

    def _create_delivery(self, qty):
        """Confirm a delivery of `qty` units from the warehouse stock."""
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": self.warehouse.out_type_id.id,
                "location_id": self.warehouse.lot_stock_id.id,
                "location_dest_id": self.customer_location.id,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": qty,
                            "location_id": self.warehouse.lot_stock_id.id,
                            "location_dest_id": self.customer_location.id,
                        }
                    )
                ],
            }
        )
        picking.action_confirm()
        return picking

    def _put_in(self, location, qty):
        """Put `qty` units of the product in `location`."""
        self.env["stock.quant"]._update_available_quantity(self.product, location, qty)

    def test_excluded_location_not_available(self):
        """Goods in an excluded location do not make a delivery available.

        Scenario:
            1. Put 10 units in the excluded location only.
            2. Confirm a delivery of 5 units.
        Expected:
            - The delivery waits and shows as not available.
        """
        self._put_in(self.held_location, 10)
        picking = self._create_delivery(5)
        self.assertEqual(picking.state, "confirmed")
        self.assertEqual(picking.move_ids.forecast_availability, -5)
        self.assertEqual(picking.products_availability_state, "late")

    def test_excluded_sublocation_not_available(self):
        """Goods in a sub-location of an excluded location do not count either.

        Scenario:
            1. Put 10 units in a sub-location of the excluded location only.
            2. Confirm a delivery of 5 units.
        Expected:
            - The delivery waits and shows as not available.
        """
        shelf = self.env["stock.location"].create(
            {
                "name": "Shelf A",
                "usage": "internal",
                "location_id": self.held_location.id,
            }
        )
        self._put_in(shelf, 10)
        picking = self._create_delivery(5)
        self.assertEqual(picking.state, "confirmed")
        self.assertEqual(picking.move_ids.forecast_availability, -5)
        self.assertEqual(picking.products_availability_state, "late")

    def test_not_excluded_location_available(self):
        """Goods in a location not excluded still cover a delivery (core).

        Scenario:
            1. Untick the option on the location, put 10 units in it only.
            2. Confirm a delivery of 5 units.
        Expected:
            - The delivery shows as available: the goods count as stock in
              transit.
        """
        self.held_location.exclude_from_forecast_report = False
        self._put_in(self.held_location, 10)
        picking = self._create_delivery(5)
        self.assertEqual(picking.state, "confirmed")
        self.assertEqual(picking.products_availability_state, "available")

    def test_stock_available(self):
        """Goods in the stock location still make a delivery available.

        Scenario:
            1. Put 10 units in the stock location and 10 in the excluded one.
            2. Confirm a delivery of 5 units.
        Expected:
            - The delivery shows as available.
        """
        self._put_in(self.warehouse.lot_stock_id, 10)
        self._put_in(self.held_location, 10)
        picking = self._create_delivery(5)
        self.assertEqual(picking.products_availability_state, "available")
