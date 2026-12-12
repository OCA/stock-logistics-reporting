# Copyright 2026 Camptocamp SA
# @author Iván Todorovich <ivan.todorovich@camptocamp.com>
# @author Simone Orsi <simahawk@gmail.com>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl)
{
    "name": "Stock Forecast Report Exclude Location",
    "summary": "Leave locations out of the forecasted report",
    "version": "19.0.1.0.0",
    "category": "Inventory",
    "author": "Camptocamp, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/stock-logistics-reporting",
    "license": "LGPL-3",
    "depends": [
        # Odoo
        "stock",
    ],
    "data": [
        "views/stock_location.xml",
    ],
}
