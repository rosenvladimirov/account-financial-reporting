# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class AssetReportAccXslx(models.AbstractModel):
    _name = 'report.a_f_r.account_asset_acc_xlsx'
    _inherit = 'report.account_financial_report.abstract_report_xlsx'

    def _get_report_name(self, report):
        report_name = _('Accounting depreciation report')
        return self._get_report_complete_name(report, report_name)

    def _get_report_columns(self, report):
        res = {
            0: {'header': _('Description'), 'field': 'asset_id', 'type': 'many2one', 'width': 35},
            1: {'header': _('Account'), 'field': 'account_id', 'type': 'many2one', 'width': 35},
            2: {'header': _('Debit'), 'field': 'debit', 'type': 'amount', 'width': 16},
            3: {'header': _('Credit'), 'field': 'credit', 'type': 'amount', 'width': 16},
            4: {'header': _('Balance'), 'field': 'balance', 'type': 'amount', 'width': 16},
            5: {'header': _('Amount Currency'), 'field': 'amount_currency', 'type': 'amount', 'width': 16},
        }
        # _logger.info("RES %s" % res)
        return res

    def _generate_report_content(self, workbook, report):
        for asset in report.asset_detail_ids:
            self.write_array_title(asset)

    def _get_report_filters(self, report):
        return [
            [_('Period at filter'), report.date_range_id.name],
            [_('Target type depreciation'), report.type_report],
        ]

    def _get_col_count_filter_name(self):
        return 2

    def _get_col_count_filter_value(self):
        return 2
