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

    asset_detail_ids = fields.One2many(
        comodel_name='report_account_acc_asset_detail',
        inverse_name='report_id'
    )
    asset_group_ids = fields.One2many(
        comodel_name='report_account_acc_asset_group',
        inverse_name='report_id'
    )

    def _get_default_qweb(self, report_sub_type=False):
        report_name = 'account_financial_report.account_asset_report_qweb'
        report_type = 'qweb-pdf'
        return self.env['ir.actions.report'].search(
                    [('report_name', '=', report_name),
                     ('report_type', '=', report_type)], limit=1)

    def _get_default_xlsx(self):
        report_name = 'a_f_r.account_asset_xlsx'
        report_type = 'xlsx'
        return self.env['ir.actions.report'].search(
                [('report_name', '=', report_name),
                 ('report_type', '=', report_type)], limit=1)

    @api.multi
    def print_report(self, report_type='qweb-pdf', report_sub_type=False):
        self.ensure_one()
        context = dict(self.env.context)
        action = False
        asset_report_model = self.env['report_account_asset'].browse(context.get('active_id'))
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
            result['html'] = self.env.ref('account_financial_report.report_account_asset_report').render(rcontext)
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

    @api.multi
    def compute_data_for_report(self):
        self.ensure_one()

    def _inject_depreciation_detail(self):
        date_range = pd.date_range(self.date_from, self.date_to, freq='M')
        query_inject_depreciation = \
"""INSERT INTO report_account_acc_asset_detail (
                create_uid,
                create_date,
                report_id,
                move_line_id,
                asset_id,
                account_id,
                account,
                account_code,
                account_type,
                date,
                label,
                debit,
                credit,
                balance,
                company_currency_id,
                amount_currency,
                currency_id,
                currency_name,
                tax_id,
                taxes_description,
                company_id
            )
            SELECT
                %s as create_uid,
                NOW() as create_date,
                %s as report_id,
                aml.id as move_line_id,
                aml.asset_id as asset_id,
                aml.account_id as account_id,
                aa.name as account,
                aa.code as account_code,
                aa.internal_type as account_type,
                aml.date as date,
                aml.name as label,
                SUM(COALESCE(aml.debit, 0.0)) as debit,
                SUM(COALESCE(aml.credit, 0.0)) as credit,
                SUM(COALESCE(aml.balance, 0.0)) as balance,
                aml.company_currency_id as currency_id,
                SUM(COALESCE(aml.amount_currency, 0.0)) as amount_currency,
                aml.currency_id as currency_id,
                currency.name as currency_name,
                aml.tax_line_id as tax_id,
                CASE
                    WHEN
                      aml.tax_line_id is not null
                THEN
                    COALESCE(at.description, at.name)
                WHEN
                    aml.tax_line_id is null
                THEN
                    (SELECT
                      array_to_string(
                          array_agg(COALESCE(at.description, at.name)
                      ), ', ')
                    FROM
                        account_move_line_account_tax_rel aml_at_rel
                    LEFT JOIN
                        account_tax at on (at.id = aml_at_rel.account_tax_id)
                    WHERE
                        aml_at_rel.account_move_line_id = aml.id)
                ELSE
                    ''
                END as taxes_description,
                aml.company_id as company_id
            FROM
                account_move_line aml
            LEFT JOIN
                account_account aa
                    on (aa.id = aml.account_id)
            LEFT JOIN
                account_tax at
                    on (at.id = aml.tax_line_id)
            LEFT JOIN
                res_currency currency
                    on (currency.id = aml.currency_id)
            WHERE company_id = %s AND asset_id IS NOT NULL AND aml.date >= %s AND aml.date <= %s
            GROUP BY asset_id, account_id"""
        query_inject_depreciation_params = (
                    self.env.uid, self.id, self.company_id.id,
                    )
        _logger.info("SQL BEFORE %s" % query_inject_depreciation)
        # _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)


class ReportAccountAccAssetDetail(models.TransientModel):
    _name = 'report_account_acc_asset_detail'
    _inherit = 'account_financial_report_abstract'

    report_id = fields.Many2one(
        comodel_name='report_account_asset',
        ondelete='cascade',
        index=True)
    asset_id = fields.Many2one(
        comodel_name='account.asset',
        string='Asset',
        required=True,
        index=True,
    )
    move_line_id = fields.Many2one(
        comodel_name='account.move.line',
        required=True,
        ondelete='cascade',
    )
    account_id = fields.Many2one(
        comodel_name='account.account'
    )
    account = fields.Char()
    account_code = fields.Char()
    account_type = fields.Char()
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    company_currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='company_id.currency_id',
    )
    date = fields.Date()
    entry = fields.Char()
    label = fields.Char()
    currency_name = fields.Char()
    taxes_description = fields.Char()
    tax_id = fields.Many2one(
        comodel_name='account.tax'
    )
    debit = fields.Float(digits=(16, 2))
    credit = fields.Float(digits=(16, 2))
    balance = fields.Monetary(
        compute='_store_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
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
        comodel_name='report_account_asset',
        ondelete='cascade',
        index=True)
    asset_id = fields.Many2one(
        comodel_name='account.asset',
        string='Asset',
    )
    child_ids = fields.One2many(
        comodel_name='report_account_asset_detail',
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
    account__id = fields.Many2one(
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

    @api.depends('debit', 'credit')
    def _store_balance(self):
        for line in self:
            line.balance = line.debit - line.credit
