# © 2021 Rosen Vladimirov (BioPrint Ltd.)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import pandas as pd

from odoo import models, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class ReportAccountAccAsset(models.TransientModel):
    _name = 'report_account_acc_asset'
    _inherit = 'account_financial_report_abstract'

    # Filters fields, used for data computation
    name = fields.Char('Name', default=lambda self: 'Depreciation Report - %s-%s' % (
    self.company_id.name, self.company_id.currency_id.name))
    date_at = fields.Date()

    date_range_id = fields.Many2one(
        comodel_name='date.range',
        string='Date range'
    )
    date_range_name = fields.Char("Date range name")
    fy_date_from = fields.Date()
    date_from = fields.Date()
    date_to = fields.Date()
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    threshold = fields.Boolean(
        string='Show only on up the threshold'
    )
    include_old = fields.Boolean(
        string='Include fully depreciated ones',
    )
    asset_detail_ids = fields.One2many(
        comodel_name='report_account_acc_asset_detail',
        inverse_name='report_id'
    )
    asset_group_ids = fields.One2many(
        comodel_name='report_account_acc_asset_group',
        inverse_name='report_id'
    )

    def _get_default_qweb(self, report_sub_type=False):
        report_name = 'account_financial_report.account_acc_asset_report_qweb'
        report_type = 'qweb-pdf'
        return self.env['ir.actions.report'].search(
                    [('report_name', '=', report_name),
                     ('report_type', '=', report_type)], limit=1)

    def _get_default_xlsx(self):
        report_name = 'a_f_r.account_asset_acc_xlsx'
        report_type = 'xlsx'
        return self.env['ir.actions.report'].search(
                [('report_name', '=', report_name),
                 ('report_type', '=', report_type)], limit=1)

    @api.multi
    def print_report(self, report_type='qweb-pdf', report_sub_type=False):
        self.ensure_one()
        context = dict(self.env.context)
        action = False
        asset_report_model = self.env['report_account_acc_asset'].browse(context.get('active_id'))
        if report_type == 'qweb-pdf':
            action = self._get_default_qweb(report_sub_type)
        elif report_type == 'xlsx':
            action = self._get_default_xlsx()

        if action:
            return action.sudo().with_context(context, active_model=asset_report_model).report_action(asset_report_model)
        return super(ReportAccountAccAsset, self).sudo().print_report(report_type=report_type, report_sub_type=report_sub_type)

    def _get_html(self):
        result = {}
        rcontext = {}
        context = dict(self.env.context)
        report = self.browse(context.get('active_id'))
        if report:
            rcontext['o'] = report
            result['html'] = self.env.ref('account_financial_report.report_account_acc_asset_report').render(rcontext)
        return result

    @api.model
    def get_html(self, given_context=None):
        return self._get_html()

    def get_buttons(self, given_context=None):
        #_logger.info("GET BUTTONS %s-%s" % (self, given_context))
        retr = []
        retr.append({'name': _('Print to PDF'), 'action': 'print_report', 'data_id': 'asset', 'ttype': 'qweb-pdf'})
        retr.append({'name': _('Export to XLSX'), 'action': 'print_report', 'data_id': 'asset', 'ttype': 'xlsx'})
        return retr

    def get_names(self, name):
        if name == 'counter':
            return _('Nr')
        elif name == 'description':
            return _('Description')
        elif name == 'periods':
            return _('Periods/Percentage')
        elif name == 'commissioning':
            return _('Commissioning')
        elif name == 'base':
            return _('Depreciation Base')
        elif name == 'begin':
            return _('Depreciated Value on Begin of year')
        elif name == 'mounth':
            return _('Amount per month for')
        elif name == 'total':
            return _('Depreciated Value for period')
        elif name == 'end':
            return _('Depreciated Value on End of year')
        elif name == 'residual':
            return _('Residual Value')
        elif name == 'unknown':
            return _('Unknown')
        elif name == 'total1':
            return _('Total for')
        elif name == 'tatal2':
            return _('Compare total for')

        if self.type_report == 'depreciation':
            if name == 'name_report':
                return _('ANNUAL ACCOUNTING DEPRECIATION PLAN')
            elif name == 'mounth_name':
                return _('accounting depreciation')
            else:
                return _('ANNUAL ACCOUNTING DEPRECIATION PLAN')
        elif self.type_report == 'tax':
            if name == 'name_report':
                return _('ANNUAL TAX DEPRECIATION PLAN')
            elif name == 'mounth_name':
                return _('tax depreciation')
            else:
                return _('ANNUAL TAX DEPRECIATION PLAN')
        elif self.type_report == 'boot':
            if name == 'name_report':
                return _('ANNUAL ACCOUNTING/TAX DEPRECIATION PLAN')
            elif name == 'mounth_name':
                return _('accounting/tax depreciation')
            else:
                return _('ANNUAL ACCOUNTING/TAX DEPRECIATION PLAN')

        if self.type_group == 'depreciation':
            if name == 'name_report':
                return _('ANNUAL TAX DEPRECIATION PLAN')
            elif name == 'mounth_name':
                return _('group by depreciation profile')
            else:
                return _('ANNUAL TAX DEPRECIATION PLAN')
        elif self.type_group == 'tax':
            if name == 'name_report':
                return _('ANNUAL TAX DEPRECIATION PLAN')
            elif name == 'mounth_name':
                return _('group by tax profile')
            else:
                return _('ANNUAL TAX DEPRECIATION PLAN')

    @api.multi
    def compute_data_for_report(self):
        self.ensure_one()
        self._inject_depreciation_detail()
        self._inject_depreciation_group()

    def _inject_depreciation_detail(self):
        # date_range = pd.date_range(self.date_from, self.date_to, freq='M')
        period = """ AND aml.date >= %s AND aml.date <= %s """
        if self.include_old:
            period = """ AND aml.date <= %s """

        query_inject_depreciation = \
"""INSERT INTO report_account_acc_asset_detail (
                create_uid,
                create_date,
                report_id,
                asset_id,
                account_id,
                debit,
                credit,
                balance,
                amount_currency,
                currency_id,
                company_id
            )
            SELECT
                %s as create_uid,
                NOW() as create_date,
                %s as report_id,
                aml.asset_id as asset_id,
                aml.account_id as account_id,
                SUM(COALESCE(aml.debit, 0.0)) as debit,
                SUM(COALESCE(aml.credit, 0.0)) as credit,
                SUM(COALESCE(aml.balance, 0.0)) as balance,
                SUM(COALESCE(aml.amount_currency, 0.0)) as amount_currency,
                aml.currency_id as currency_id,
                aml.company_id as company_id
            FROM
                account_move_line aml
            LEFT JOIN
                account_account aa
                    on (aa.id = aml.account_id)
            LEFT JOIN
                res_currency currency
                    on (currency.id = aml.currency_id)
            WHERE aml.company_id = %s AND aml.asset_id IS NOT NULL""" + period + \
            """GROUP BY aml.company_id, aml.asset_id, aml.account_id, aml.currency_id"""

        query_inject_depreciation_params = (
                    self.env.uid, self.id, self.company_id.id, self.date_from, self.date_to,
                    )
        if self.include_old:
            query_inject_depreciation_params = (
                self.env.uid, self.id, self.company_id.id, self.date_to,
            )

        # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
        _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
        for line in self.asset_detail_ids:
            line.threshold = line.asset_id.profile_id.method_time == 'number' and line.asset_id.profile_id.method_number == 1

    def _inject_depreciation_group(self):
        # date_range = pd.date_range(self.date_from, self.date_to, freq='M')
        period = """ AND aml.date >= %s AND aml.date <= %s """
        if self.include_old:
            period = """ AND aml.date <= %s """
        query_inject_depreciation = \
"""INSERT INTO report_account_acc_asset_group (
                create_uid,
                create_date,
                report_id,
                asset_id,
                debit,
                credit,
                balance,
                amount_currency,
                currency_id,
                company_id
            )
            SELECT
                %s as create_uid,
                NOW() as create_date,
                %s as report_id,
                aml.asset_id as asset_id,
                SUM(COALESCE(aml.debit, 0.0)) as debit,
                SUM(COALESCE(aml.credit, 0.0)) as credit,
                SUM(COALESCE(aml.balance, 0.0)) as balance,
                SUM(COALESCE(aml.amount_currency, 0.0)) as amount_currency,
                aml.currency_id as currency_id,
                aml.company_id as company_id
            FROM
                account_move_line aml
            LEFT JOIN
                account_account aa
                    on (aa.id = aml.account_id)
            LEFT JOIN
                res_currency currency
                    on (currency.id = aml.currency_id)
            WHERE aml.company_id = %s AND aml.asset_id IS NOT NULL""" + period + \
            """GROUP BY aml.company_id, aml.asset_id, aml.currency_id"""
        query_inject_depreciation_params = (
                    self.env.uid, self.id, self.company_id.id, self.date_from, self.date_to,
                    )
        if self.include_old:
            query_inject_depreciation_params = (
                self.env.uid, self.id, self.company_id.id, self.date_to,
            )

        # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
        #_logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
        for line in self.asset_group_ids:
            line.child_ids = self.asset_detail_ids.filtered(lambda r: r.asset_id == line.asset_id)
            if self.threshold:
                line.child_ids = self.asset_detail_ids.filtered(lambda r: r.asset_id == line.asset_id and not r.threshold)
            line.debit = sum([x.debit for x in line.child_ids])
            line.credit = sum([x.credit for x in line.child_ids])
            # line.balance = sum([x.balance for x in line.child_ids])
            line.amount_currency = sum([x.amount_currency for x in line.child_ids])


class ReportAccountAccAssetDetail(models.TransientModel):
    _name = 'report_account_acc_asset_detail'
    _inherit = 'account_financial_report_abstract'

    report_id = fields.Many2one(
        comodel_name='report_account_acc_asset',
        ondelete='cascade',
        index=True)
    report_group_id = fields.Many2one(
        comodel_name='report_account_acc_asset_group',
        string='Parent Asset Report',
        ondelete='cascade',
        index=True)
    asset_id = fields.Many2one(
        comodel_name='account.asset',
        string='Asset',
        required=True,
        index=True,
    )
    # move_line_id = fields.Many2one(
    #     comodel_name='account.move.line',
    #     ondelete='cascade',
    # )
    account_id = fields.Many2one(
        comodel_name='account.account',
    )
    # account = fields.Char(
    #     related='account_id.name',
    # )
    # account_code = fields.Char(
    #     related='account_id.code',
    # )
    # account_type = fields.Char(
    #     related='account_id.internal_type.name',
    # )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    company_currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='company_id.currency_id',
    )
    # date = fields.Date()
    # entry = fields.Char()
    # label = fields.Char()
    # currency_name = fields.Char()
    # taxes_description = fields.Char()
    # tax_id = fields.Many2one(
    #     comodel_name='account.tax'
    # )
    threshold = fields.Boolean()
    debit = fields.Float(digits=(16, 2))
    credit = fields.Float(digits=(16, 2))
    balance = fields.Monetary(
        compute='_store_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    amount_currency = fields.Float(digits=(16, 2))
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency'
    )

    @api.depends('debit', 'credit')
    def _store_balance(self):
        for line in self:
            line.balance = line.debit - line.credit


class ReportAccountAccAssetGroup(models.TransientModel):
    _name = 'report_account_acc_asset_group'
    _inherit = 'account_financial_report_abstract'

    # Filters fields, used for data computation
    report_id = fields.Many2one(
        comodel_name='report_account_acc_asset',
        ondelete='cascade',
        index=True)
    asset_id = fields.Many2one(
        comodel_name='account.asset',
        string='Asset',
    )
    child_ids = fields.One2many(
        comodel_name='report_account_acc_asset_detail',
        inverse_name='report_group_id',
        string='Report Details'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    company_currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='company_id.currency_id',
    )
    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Account'
    )
    debit = fields.Float(digits=(16, 2))
    credit = fields.Float(digits=(16, 2))
    balance = fields.Monetary(
        compute='_store_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    amount_currency = fields.Float(digits=(16, 2))
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency'
    )

    @api.depends('debit', 'credit')
    def _store_balance(self):
        for line in self:
            line.balance = line.debit - line.credit
