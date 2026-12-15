# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from datetime import timedelta

from freezegun import freeze_time

from odoo import fields
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestStockMoveDelayReport(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})
        cls.customer = cls.env["res.partner"].create({"name": "Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Product", "is_storable": True}
        )
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )

    @classmethod
    def _create_done_move(cls, picking_type, partner, days_late):
        now = fields.Datetime.now()
        picking = cls.env["stock.picking"].create(
            {
                "picking_type_id": picking_type.id,
                "partner_id": partner.id,
                "move_ids": [
                    fields.Command.create(
                        {
                            "product_id": cls.product.id,
                            "product_uom_qty": 1.0,
                            "date": now,
                        }
                    )
                ],
            }
        )
        picking.action_confirm()
        with freeze_time(now + timedelta(days=days_late)):
            picking.move_ids.write({"quantity": 1.0, "picked": True})
            picking._action_done()
        cls.env.flush_all()
        return picking.move_ids

    def _get_report(self, move):
        return self.env["stock.move.delay.report"].search([("move_id", "=", move.id)])

    def test_late_receipt(self):
        move = self._create_done_move(self.warehouse.in_type_id, self.vendor, 3)
        report = self._get_report(move)
        self.assertEqual(report.supplier_id, self.vendor)
        self.assertEqual(report.date_delay, 3)
        self.assertEqual(report.done_on_time, 0)

    def test_receipt_on_time(self):
        move = self._create_done_move(self.warehouse.in_type_id, self.vendor, 0)
        report = self._get_report(move)
        self.assertEqual(report.date_delay, 0)
        self.assertEqual(report.done_on_time, 100)

    def test_delivery_is_on_the_company(self):
        move = self._create_done_move(self.warehouse.out_type_id, self.customer, 2)
        report = self._get_report(move)
        self.assertEqual(report.supplier_id, self.env.company.partner_id)
        self.assertEqual(report.date_delay, 2)

    def test_internal_transfer_is_not_reported(self):
        move = self._create_done_move(self.warehouse.int_type_id, self.vendor, 1)
        self.assertEqual(move.state, "done")
        self.assertFalse(self._get_report(move))
