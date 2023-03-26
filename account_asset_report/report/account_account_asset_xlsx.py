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
        res = [{
            0: {'header': _('Description'), 'field': 'category_account_id', 'type': 'many2one', 'width': 35},
            1: {'header': _('Enter date'), 'field': False, 'separator': True, 'type': 'string', 'width': 15},
            2: {'header': _('Remove date'), 'field': False, 'separator': True, 'type': 'string', 'width': 15},
            3: {'header': _('Description date'), 'field': False, 'separator': True, 'type': 'string', 'width': 15},
            4: {'header': _('Desperation base'), 'field': 'depreciation_base', 'type': 'amount', 'width': 16},
            5: {'header': _('FY Enter'), 'field': 'fy_enter_base', 'type': 'amount', 'width': 16},
            6: {'header': _('FY Exit'), 'field': 'fy_exit_base', 'type': 'amount', 'width': 16},
            7: {'header': _('FY Desperation base'), 'field': 'fy_depreciation_base', 'type': 'amount', 'width': 16},
            8: {'header': _('Desperation begin of year'), 'field': 'depreciation_begin', 'type': 'amount', 'width': 16},
            9: {'header': _('Desperation base end of year'), 'field': 'depreciation_end', 'type': 'amount',
                'width': 16},
            10: {'header': _('Residual'), 'field': 'residual', 'type': 'amount', 'width': 16},
        }, {
            0: {'header': _('Description'), 'field': 'asset_id', 'type': 'many2one', 'width': 35},
            1: {'header': _('Enter date'), 'field': 'date_bay', 'type': 'many2one', 'width': 15},
            2: {'header': _('Remove date'), 'field': 'date_remove', 'type': 'many2one', 'width': 15},
            3: {'header': _('Description date'), 'field': 'date_start', 'type': 'many2one', 'width': 15},
            4: {'header': _('Desperation base'), 'field': 'depreciation_base', 'type': 'amount', 'width': 16},
            5: {'header': _('FY Enter'), 'field': 'fy_enter_base', 'type': 'amount', 'width': 16},
            6: {'header': _('FY Exit'), 'field': 'fy_exit_base', 'type': 'amount', 'width': 16},
            7: {'header': _('FY Desperation base'), 'field': 'fy_depreciation_base', 'type': 'amount', 'width': 16},
            8: {'header': _('Desperation begin of year'), 'field': 'depreciation_begin', 'type': 'amount', 'width': 16},
            9: {'header': _('Desperation base end of year'), 'field': 'depreciation_end', 'type': 'amount',
                'width': 16},
            10: {'header': _('Residual'), 'field': 'residual', 'type': 'amount', 'width': 16},
        }]
        # _logger.info("RES %s" % res)
        return res

    def _generate_report_content(self, workbook, report):
        for account in report.asset_account_ids. \
                sorted(lambda r: '%s' % r.category_account_id.code and r.category_account_id.code or ''):
            self.write_line(account, index=0)
            for asset in account.group_child_ids:
                self.write_line(asset, index=1)

    def _get_report_filters(self, report):
        return [
            [_('Period at filter'), report.date_range_id.name],
            # [_('Target type depreciation'), report.type_report],
        ]

    def _get_col_count_filter_name(self):
        return 1

    def _get_col_count_filter_value(self):
        return 1
