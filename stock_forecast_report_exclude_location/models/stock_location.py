# Copyright 2026 Camptocamp SA
# @author Simone Orsi <simahawk@gmail.com>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl)

from odoo import fields, models


class StockLocation(models.Model):
    _inherit = "stock.location"

    exclude_from_forecast_report = fields.Boolean(
        string="Exclude from Forecasted Report",
        help="The goods in this location and its sub-locations are left out of "
        "the forecasted report: they do not make a waiting delivery show as "
        "available.",
    )
