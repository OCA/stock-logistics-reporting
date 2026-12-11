# Copyright 2026 Camptocamp SA
# @author Iván Todorovich <ivan.todorovich@camptocamp.com>
# @author Simone Orsi <simahawk@gmail.com>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl)

from odoo import models
from odoo.fields import Domain


class StockForecastedProductProduct(models.AbstractModel):
    _inherit = "stock.forecasted_product_product"

    def _get_quant_domain(self, location_ids, products):
        # OVERRIDE: leave out the excluded locations and their sub-locations.
        # The report counts the goods of every location under the warehouse
        # view location: those outside the stock location count as stock in
        # transit, which covers the waiting deliveries.
        domain = super()._get_quant_domain(location_ids, products)
        excluded = self.env["stock.location"].search(
            [("exclude_from_forecast_report", "=", True)]
        )
        if not excluded:
            return domain
        excluded = self.env["stock.location"].search([("id", "child_of", excluded.ids)])
        return Domain(domain) & Domain("location_id", "not in", excluded.ids)
