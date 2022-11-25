# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class AssetReportXslx(models.AbstractModel):
    _name = 'report.a_f_r.account_asset_xlsx'
    _inherit = 'report.account_financial_report.abstract_report_xlsx'

    def _get_report_name(self, report):
        report_name = _('Accounting depreciation plan')
        return self._get_report_complete_name(report, report_name)

    def _get_report_columns(self, report):
        res = {
            0: {'header': _('Description'), 'field': 'asset_id', 'type': 'many2one', 'width': 35},
            1: {'header': _('Periods'), 'field': 'method_number', 'type': 'char', 'width': 10},
            2: {'header': _('Percentage'), 'field': 'fiscal_method_percentage', 'type': 'char', 'width': 10, 'alt_col': 1},
            3: {'header': _('Commissioning'), 'field': 'date_start', 'width': 10},
            4: {'header': _('Depreciation Base'), 'field': 'depreciation_base', 'type': 'amount', 'width': 16},
            5: {'header': _('FY Depreciation Base'), 'field': 'fy_depreciation_base', 'type': 'amount', 'width': 16},
            6: {'header': _('Depreciated Value on Begin of year'), 'field': 'depreciation_begin', 'type': 'amount',
                'width': 16}
        }
        index = len(res)
        for inx, line in enumerate(report._get_periods(type='depreciation')):
            month = index - 2
            res[index] = {'header': _('Month %s' % month), 'field': line, 'type': 'amount', 'width': 16}
            index += 1
        index += 1

        res.update({
            index: {'header': _('Depreciated Value on Period'), 'field': 'depreciation_period', 'type': 'amount',
                    'width': 16},
            index + 1: {'header': _('Depreciated Value on End of year'), 'field': 'depreciation_end', 'type': 'amount',
                        'width': 16},
            index + 2: {'header': _('Residual Value on End of year'), 'field': 'residual', 'type': 'amount',
                        'width': 16},

        })
        # _logger.info("RES %s" % res)
        return res

    def _generate_report_content(self, workbook, report):
        groups = report.asset_group_ids

        if report.type_report in ['depreciation', 'boot']:
            groups = report.asset_group_ids
        elif report.type_report == 'tax':
            groups = report.asset_bg_group_ids

        self.write_array_header()

        for asset in groups:
            asset_views = asset.asset_id.name and asset.asset_id.name or _('Unknown')
            # _logger.info("LINE %s" % asset.asset_id and asset.asset_id.name and asset.asset_id.name or 'Unknown' or 'Unknown')
            if report.group_assets:
                self.write_array_title(asset_views)
            if not report.group_assets and asset.asset_id:
                self.write_line(asset)
            for depreciation in asset.child_ids.\
                sorted(lambda r: '%s-%s' % (r.asset_id.id, r.fy_period)).\
                    filtered(lambda r: report.group_assets or not r.parent_id):
                # _logger.info("LINE %s:%s" % (depreciation.asset_id.name, depreciation.date_start))
                self.write_line(depreciation)
                if report.compare or report.type_report == 'boot':
                    self.write_line(depreciation.depreciation_report)

    def _get_report_filters(self, report):
        return [
            [_('Period at filter'), report.date_range_id.name],
            [_('Target type depreciation'), report.type_report],
        ]

    def _get_col_count_filter_name(self):
        return 2

    def _get_col_count_filter_value(self):
        return 2
