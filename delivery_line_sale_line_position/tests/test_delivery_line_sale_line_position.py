# Copyright 2026 Nikolas Zimmermann
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html)

from lxml import etree, html

from odoo import Command
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestDeliveryLineSaleLinePosition(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_1, cls.product_2 = cls.env["product.product"].create(
            [
                {"name": "Test Product 1", "is_storable": True, "tracking": "lot"},
                {"name": "Test Product 2", "is_storable": True},
            ]
        )
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.lot = cls.env["stock.lot"].create(
            {"name": "TEST-LOT-1", "product_id": cls.product_1.id}
        )
        quant_model = cls.env["stock.quant"]
        stock_location = cls.warehouse.lot_stock_id
        quant_model._update_available_quantity(
            cls.product_1, stock_location, 10, lot_id=cls.lot
        )
        quant_model._update_available_quantity(cls.product_2, stock_location, 10)
        # The section between the products has no position
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "warehouse_id": cls.warehouse.id,
                "order_line": [
                    Command.create(
                        {"product_id": cls.product_1.id, "product_uom_qty": 3}
                    ),
                    Command.create({"display_type": "line_section", "name": "Section"}),
                    Command.create(
                        {"product_id": cls.product_2.id, "product_uom_qty": 5}
                    ),
                ],
            }
        )
        cls.order.action_confirm()
        cls.picking = cls.order.picking_ids
        cls.picking.action_assign()

    @classmethod
    def _validate_picking(cls):
        cls.picking.move_ids.picked = True
        cls.picking._action_done()

    def _set_lots_on_delivery_slip(self, enabled):
        group = self.env.ref("stock.group_lot_on_delivery_slip")
        command = Command.link if enabled else Command.unlink
        self.env.user.write({"group_ids": [command(group.id)]})

    def _render_table(self, picking, table_name):
        """Return header names and rows of a table of the delivery slip."""
        content = self.env["ir.actions.report"]._render_qweb_html(
            "stock.report_deliveryslip", picking.ids
        )[0]
        (table,) = html.fromstring(content).xpath(f"//table[@name='{table_name}']")
        rows = [
            [" ".join(cell.text_content().split()) for cell in row.xpath("./td")]
            for row in table.xpath("./tbody/tr")
        ]
        return [cell.get("name") for cell in table.xpath("./thead/tr/th")], rows

    def test_position_on_moves(self):
        moves = self.picking.move_ids
        self.assertEqual(len(moves), 2)
        for product, position in ((self.product_1, "001"), (self.product_2, "002")):
            move = moves.filtered(lambda m, product=product: m.product_id == product)
            self.assertEqual(move.position_sale_line, position)
            self.assertEqual(
                move.move_line_ids.mapped("position_sale_line"), [position]
            )

    def test_report_not_done(self):
        header, rows = self._render_table(self.picking, "stock_move_table")
        self.assertEqual(header[:2], ["th_sm_pos", "th_sm_product"])
        self.assertEqual([row[0] for row in rows], ["001", "002"])
        self.assertEqual({len(row) for row in rows}, {len(header)})

    def test_report_not_done_without_sale(self):
        picking = self.picking.copy()
        picking.move_ids.sale_line_id = False
        header, rows = self._render_table(picking, "stock_move_table")
        self.assertEqual(header[0], "th_sm_product")
        self.assertEqual({len(row) for row in rows}, {len(header)})

    def test_report_done_with_lots(self):
        self._set_lots_on_delivery_slip(True)
        self._validate_picking()
        header, rows = self._render_table(self.picking, "stock_move_line_table")
        self.assertEqual(header[:2], ["th_sml_pos", "th_sml_product"])
        self.assertEqual([row[0] for row in rows], ["001", "002"])
        self.assertEqual({len(row) for row in rows}, {len(header)})

    def test_report_done_aggregated(self):
        """Aggregated lines can be of several sale lines: no position is shown."""
        self._set_lots_on_delivery_slip(False)
        self._validate_picking()
        header, rows = self._render_table(self.picking, "stock_move_line_table")
        self.assertEqual(header[0], "th_sml_product")
        self.assertEqual({len(row) for row in rows}, {len(header)})

    def test_views(self):
        """The position is an own column in front of the product."""
        arch = etree.fromstring(
            self.env["stock.picking"].get_view(
                self.env.ref("stock.view_picking_form").id, "form"
            )["arch"]
        )
        (move_list,) = arch.xpath("//field[@name='move_ids']/list")
        self.assertTrue(
            move_list.xpath(
                "./field[@name='position_sale_line']"
                "/following-sibling::*[1]/descendant-or-self::*[@name='product_id']"
            )
        )
        arch = etree.fromstring(
            self.env["stock.move.line"].get_view(
                self.env.ref("stock.view_stock_move_line_detailed_operation_tree").id,
                "list",
            )["arch"]
        )
        self.assertTrue(
            arch.xpath(
                "./field[@name='position_sale_line']"
                "/following-sibling::*[1][@name='product_id']"
            )
        )
