# © 2021 Rosen Vladimirov (BioPrint Ltd.)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import pandas as pd

from odoo import models, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class AccountAsset(models.Model):
    _inherit = 'account.asset'

    account_id = fields.Many2one('account.account', string='Account name', compute='_compute_account_id', store=True)

    @api.multi
    def _compute_account_id(self):
        for asset in self:
            if asset.product_id:
                accounts = asset.product_id.product_tmpl_id._get_product_accounts()
                if accounts:
                    asset.account_id = accounts['stock_valuation']

    @api.onchange('product_id', 'categ_id', 'profile_id')
    @api.depends('account_id')
    def onchange_product_id(self):
        if self.profile_id:
            self.account_id = self.profile_id.account_asset_id
        if self.product_id and not self.account_id:
            accounts = self.product_id.product_tmpl_id._get_product_accounts()
            # _logger.info("ACCOUNTS %s" % accounts)
            if accounts:
                self.account_id = accounts['stock_valuation']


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
    clear_movement = fields.Boolean(
        string='With account move'
    )
    asset_detail_ids = fields.One2many(
        comodel_name='report_account_acc_asset_detail',
        inverse_name='report_id'
    )
    asset_group_ids = fields.One2many(
        comodel_name='report_account_acc_asset_group',
        inverse_name='report_id'
    )
    asset_account_ids = fields.One2many(
        comodel_name='report_account_acc_asset_account',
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
        # asset_report_model = self
        asset_report_model = self.env['report_account_acc_asset'].browse(context.get('active_id'))

        if report_type == 'qweb-pdf':
            action = self._get_default_qweb(report_sub_type)
        elif report_type == 'xlsx':
            action = self._get_default_xlsx()
        _logger.info("RES %s:%s:%s" % (asset_report_model, self._context, action))
        if action:
            return action.sudo().with_context(context, active_model=asset_report_model._name).report_action(asset_report_model.ids)
        return super(ReportAccountAccAsset, self).sudo().print_report(report_type=report_type, report_sub_type=report_sub_type)

    def _get_html(self):
        result = {}
        rcontext = {}
        context = dict(self.env.context)
        report = self.browse(context.get('active_id'))
        if report:
            rcontext['o'] = report.sudo()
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
            return _('Group Account/Description')
        elif name == 'periods':
            return _('Periods/Percentage')
        elif name == 'move_separator':
            return _('Account moves')
        elif name == 'enter':
            return _('Date Start/Buy')
        elif name == 'commissioning':
            return _('Commissioning')
        elif name == 'base_fy':
            if self.clear_movement:
                return _('Account/Depreciation base in Fiscal year')
            else:
                return _('Depreciation base in Fiscal year')
        elif name == 'base':
            if self.clear_movement:
                return _('Account/Depreciation base')
            else:
                return _('Depreciation base')
        elif name == 'begin':
            if self.clear_movement:
                return _('Initial Debit/Depreciation begin of year')
            else:
                return _('Depreciation begin of year')
        elif name == 'mounth':
            return _('Amount per month for')
        elif name == 'total':
            if self.clear_movement:
                return _('Initial Credit/Depreciation Value for period')
            else:
                return _('Depreciation Value for period')
        elif name == 'end':
            if self.clear_movement:
                return _('Debit/Depreciation End of year')
            else:
                return _('Depreciation End of year')
        elif name == 'residual':
            if self.clear_movement:
                return _('Credit/Residual')
            else:
                return _('Residual')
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
        # self._prepare_asset_base()
        # self._inject_depreciation_detail(include_old=True)
        self._inject_depreciation_detail()
        self._inject_depreciation_group()
        self._inject_depreciation_account()

    # def _prepare_asset_base(self):
    #     query_inject_depreciation = \
    #         """INSERT INTO report_account_acc_asset_detail
    # (report_id, create_uid, create_date, company_id, asset_id)
    # (SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, acc.id
    # FROM account_asset acc
    # WHERE acc.type = 'normal' AND acc.active = TRUE)"""
    #     query_inject_depreciation_params = (
    #         self.id, self.env.uid, self.company_id.id,
    #     )
    #     _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
    #     self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
    #
    #     query_inject_depreciation = \
    #         """INSERT INTO report_account_acc_asset_group
    # (report_id, create_uid, create_date, company_id, asset_id)
    # (SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, acc.id
    # FROM account_asset acc
    # WHERE acc.type = 'normal' AND acc.active = TRUE)"""
    #     query_inject_depreciation_params = (
    #         self.id, self.env.uid, self.company_id.id,
    #     )
    #     _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
    #     self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_depreciation_detail(self):
        # date_range = pd.date_range(self.date_from, self.date_to, freq='M')
        period = """ AND aml.date >= %s AND aml.date <= %s """
        # if self.include_old:
        #     period = """ AND aml.date <= %s """
        query_inject_depreciation = \
"""WITH detail_report as
(SELECT
    asset_id,
    account_id,
    sum(initail_debit) as initail_debit,
    sum(initail_credit) as initail_credit,
    sum(initail_balance) as initail_balance,
    sum(initail_amount_currency) as initail_amount_currency,
    sum(debit) as debit,
    sum(credit) as credit,
    sum(balance) as balance,
    sum(amount_currency) as amount_currency
    FROM (SELECT
            aml.asset_id as asset_id,
            aml.account_id as account_id,
            SUM(COALESCE(aml.debit, 0.0)) as initail_debit,
            SUM(COALESCE(aml.credit, 0.0)) as initail_credit,
            SUM(COALESCE(aml.balance, 0.0)) as initail_balance,
            SUM(COALESCE(aml.amount_currency, 0.0)) as initail_amount_currency,
            0.0 as debit,
            0.0 as credit,
            0.0 as balance,
            0.0 as amount_currency
        FROM
            account_move_line aml
        LEFT JOIN
            account_account aa
                on (aa.id = aml.account_id)
        LEFT JOIN
            res_currency currency
                on (currency.id = aml.currency_id)
        LEFT JOIN
            account_asset as aass
                on aml.asset_id = aass.id
        WHERE aml.company_id = %s AND aml.asset_id IS NOT NULL AND aass.active AND aml.date < %s
        GROUP BY aml.company_id, aml.asset_id, aml.account_id
        UNION ALL
            SELECT
                aml.asset_id as asset_id,
                aml.account_id as account_id,
                0.0 as initail_debit,
                0.0 as initail_credit,
                0.0 as initail_balance,
                0.0 as initail_amount_currency,
                SUM(COALESCE(aml.debit, 0.0)) as debit,
                SUM(COALESCE(aml.credit, 0.0)) as credit,
                SUM(COALESCE(aml.balance, 0.0)) as balance,
                SUM(COALESCE(aml.amount_currency, 0.0)) as amount_currency
            FROM
                account_move_line aml
            LEFT JOIN
                account_account aa
                    on (aa.id = aml.account_id)
            LEFT JOIN
                res_currency currency
                    on (currency.id = aml.currency_id)
            LEFT JOIN
                account_asset as aass
                    on aml.asset_id = aass.id
            WHERE aml.company_id = %s AND aml.asset_id IS NOT NULL AND aass.active AND aml.date >= %s AND aml.date <= %s
            GROUP BY aml.company_id, aml.asset_id, aml.account_id
        ORDER BY asset_id, account_id) as det
    GROUP BY asset_id, account_id
    ORDER BY asset_id)
INSERT INTO report_account_acc_asset_detail as rd (
                create_uid,
                create_date,
                report_id,
                asset_id,
                account_id,
                initail_debit,
                initail_credit,
                initail_balance,
                initail_amount_currency,
                debit,
                credit,
                balance,
                amount_currency,
                company_id)
            SELECT
                %s as create_uid,
                NOW() as create_date,
                %s as report_id,
                detail_report.asset_id,
                detail_report.account_id,
                detail_report.initail_debit,
                detail_report.initail_credit,
                detail_report.initail_balance,
                detail_report.initail_amount_currency,
                detail_report.debit,
                detail_report.credit,
                detail_report.balance,
                detail_report.amount_currency,
                %s as company_id
            FROM detail_report"""
        # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
        query_inject_depreciation_params = (
            self.company_id.id, self.date_from, self.company_id.id, self.date_from, self.date_to, self.env.uid, self.id,
            self.company_id.id,
        )
        # if self.include_old:
        #     query_inject_depreciation_params = (
        #         self.company_id.id, self.date_from, self.company_id.id, self.date_to, self.env.uid, self.id,
        #         self.company_id.id,
        #     )
        _logger.info("SQL AFTER DETAIL %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        for line in self.asset_detail_ids:
            line.threshold = line.asset_id.profile_id.method_time == 'number' and line.asset_id.profile_id.method_number == 1 or False

    def _inject_depreciation_group(self):
        # date_range = pd.date_range(self.date_from, self.date_to, freq='M')
        query_inject_depreciation = \
"""INSERT INTO report_account_acc_asset_group (
                create_uid,
                create_date,
                report_id,
                category_account_id,
                asset_id,
                company_id
            )
            SELECT
                %s as create_uid,
                NOW() as create_date,
                %s as report_id,
                pc.value_reference as category_account_id,
                aml.asset_id as asset_id,
                aml.company_id as company_id
            FROM
                account_move_line aml
            LEFT JOIN
                account_account aa
                    on (aa.id = aml.account_id)
            LEFT JOIN
                account_asset as aass
                    on aml.asset_id = aass.id
			LEFT JOIN
                product_product pp
                    on (pp.id = aass.product_id)
            LEFT JOIN
                product_template pt
                    on (pt.id = pp.product_tmpl_id)
            LEFT JOIN
                (SELECT split_part(res_id, ',', 2)::integer as res_id, split_part(value_reference, ',', 2)::integer as value_reference FROM ir_property WHERE name = 'property_stock_valuation_account_id' and split_part(res_id, ',', 1) = 'product.category' and split_part(value_reference, ',', 1) = 'account.account' and company_id = %s) as pc
                    on pc.res_id = pt.categ_id
            LEFT JOIN
                res_currency currency
                    on (currency.id = aml.currency_id)
            WHERE aml.company_id = %s AND aml.asset_id IS NOT NULL AND aass.active AND aml.date <= %s
            GROUP BY aml.company_id, category_account_id, aml.asset_id"""
        # query_inject_depreciation_params = (
        #             self.env.uid, self.id, self.company_id.id, self.company_id.id, self.date_from, self.date_to,
        #             )
        query_inject_depreciation_params = (
            self.env.uid, self.id, self.company_id.id, self.company_id.id, self.date_to,
        )

        # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
        # _logger.info("SQL AFTER GROUP %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
        for line in self.asset_group_ids:
            # check for accounts and fix from in movement

            line.threshold = line.asset_id.profile_id.method_time == 'number' and line.asset_id.profile_id.method_number == 1
            # date_range = pd.date_range(self.date_from, self.date_to, freq='M')
            # if self.threshold:
            #     line.child_ids = self.asset_detail_ids.filtered(lambda r: r.asset_id == line.asset_id and not r.threshold)
            # else:
            line.child_ids = self.asset_detail_ids.filtered(lambda r: r.asset_id == line.asset_id)
            # line.acc_child_ids = self.asset_account_ids.filtered(lambda r: r.category_account_id == line.category_account_id)
            initail_debit = initail_credit = initail_amount_currency = debit = credit = amount_currency = 0.0
            for x in line.child_ids:
                initail_debit += x.initail_debit
                initail_credit += x.initail_credit
                initail_amount_currency += x.initail_amount_currency
                debit += x.debit
                credit += x.credit
                amount_currency += x.amount_currency
            line.initail_debit = initail_debit
            line.initail_credit = initail_credit
            line.initail_amount_currency = initail_amount_currency

            line.debit = debit
            line.credit = credit
            line.amount_currency = amount_currency

            line.depreciation_base = line.asset_id.depreciation_base
            line.fy_depreciation_base = line.asset_id.with_context(
                dict(self._context, force_date=fields.Date.from_string(self.date_from))).fy_depreciation_base
            line.depreciation_begin = line.asset_id.with_context(
                dict(self._context, force_date=fields.Date.from_string(self.date_from))).value_begin_depreciated
            # line.depreciation_period =
            line.depreciation_end = line.asset_id.with_context(
                dict(self._context, force_date=fields.Date.from_string(self.date_from))).value_depreciated
            line.residual = line.asset_id.with_context(
                dict(self._context, force_date=fields.Date.from_string(self.date_from))).value_residual

        # for line in self.asset_account_ids:
        #     depreciation_base = fy_depreciation_base = depreciation_begin = depreciation_end = residual = 0.0
        #     for x in self.asset_group_ids.filtered(lambda r: r.category_account_id == line.category_account_id):
        #         depreciation_base += x.depreciation_base
        #         fy_depreciation_base += x.fy_depreciation_base
        #         depreciation_begin += x.depreciation_begin
        #         depreciation_end += depreciation_end
        #         residual += residual
        #     line.depreciation_base = depreciation_base
        #     line.fy_depreciation_base = fy_depreciation_base
        #     line.depreciation_begin = depreciation_begin
        #     line.depreciation_end = depreciation_end
        #     line.residual = residual


    def _inject_depreciation_account(self):
        query_inject_depreciation = \
"""INSERT INTO report_account_acc_asset_account (
                create_uid,
                create_date,
                report_id,
                category_account_id,
                company_id
            )
            SELECT
                %s as create_uid,
                NOW() as create_date,
                %s as report_id,
                pc.value_reference as category_account_id,
                aml.company_id as company_id
            FROM
                account_move_line aml
            LEFT JOIN
                account_account aa
                    on (aa.id = aml.account_id)
            LEFT JOIN
                account_asset as aass
                    on aml.asset_id = aass.id
			LEFT JOIN
                product_product pp
                    on (pp.id = aass.product_id)
            LEFT JOIN
                product_template pt
                    on (pt.id = pp.product_tmpl_id)
            LEFT JOIN
                (SELECT split_part(res_id, ',', 2)::integer as res_id, split_part(value_reference, ',', 2)::integer as value_reference FROM ir_property WHERE name = 'property_stock_valuation_account_id' and split_part(res_id, ',', 1) = 'product.category' and split_part(value_reference, ',', 1) = 'account.account' and company_id = %s) as pc
                    on pc.res_id = pt.categ_id
            LEFT JOIN
                res_currency currency
                    on (currency.id = aml.currency_id)
            WHERE aml.company_id = %s AND aml.asset_id IS NOT NULL AND aass.active AND aml.date <= %s GROUP BY aml.company_id, category_account_id"""
        # query_inject_depreciation_params = (
        #             self.env.uid, self.id, self.company_id.id, self.company_id.id, self.date_from, self.date_to,
        #             )
        query_inject_depreciation_params = (
            self.env.uid, self.id, self.company_id.id, self.company_id.id, self.date_to,
        )

        # _logger.info("SQL AFTER GROUP %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        for line in self.asset_account_ids:
            line.group_child_ids = self.asset_group_ids.\
                filtered(lambda r: r.category_account_id == line.category_account_id)
            depreciation_base = fy_depreciation_base = 0.0
            depreciation_begin = depreciation_end = 0.0
            residual = fy_residual = 0.0
            debit = credit = initail_debit = initail_credit = 0.0
            for x in self.asset_group_ids.filtered(lambda r: r.category_account_id == line.category_account_id):
                depreciation_base += x.depreciation_base
                line.fy_depreciation_base += x.fy_depreciation_base
                depreciation_begin += x.depreciation_begin
                depreciation_end += x.depreciation_end
                residual += x.residual
                fy_residual += x.fy_residual

                initail_debit += x.initail_debit
                initail_credit += x.initail_credit
                debit += x.debit
                credit += x.credit

            line.depreciation_base = depreciation_base
            line.fy_depreciation_base = fy_depreciation_base
            line.depreciation_begin = depreciation_begin
            line.depreciation_end = depreciation_end
            line.residual = residual
            line.initail_debit = initail_debit
            line.initail_credit = initail_credit
            line.debit = debit
            line.credit = credit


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

    initail_debit = fields.Float(digits=(16, 2))
    initail_credit = fields.Float(digits=(16, 2))
    initail_balance = fields.Monetary(
        compute='_store_initail_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    initail_amount_currency = fields.Float(digits=(16, 2))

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

    @api.depends('initail_debit', 'initail_credit')
    def _store_initail_balance(self):
        for line in self:
            line.balance = line.initail_debit - line.initail_credit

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
    report_group_id = fields.Many2one(
        comodel_name='report_account_acc_asset_account',
        string='Parent Asset Report',
        ondelete='cascade',
        index=True)
    threshold = fields.Boolean()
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
        string='Asset account'
    )
    category_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Category Account'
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

    initail_debit = fields.Float(digits=(16, 2))
    initail_credit = fields.Float(digits=(16, 2))
    initail_balance = fields.Monetary(
        compute='_store_initail__balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    initail_amount_currency = fields.Float(digits=(16, 2))

    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency'
    )

    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_residual = fields.Float(digits=(16, 2))

    @api.depends('initail_debit', 'initail_credit')
    def _store_initail__balance(self):
        for line in self:
            line.initail_balance = line.initail_debit - line.initail_credit

    @api.depends('debit', 'credit')
    def _store_balance(self):
        for line in self:
            line.balance = line.debit - line.credit


class ReportAccountAccAssetAccount(models.TransientModel):
    _name = 'report_account_acc_asset_account'
    _inherit = 'account_financial_report_abstract'

    # Filters fields, used for data computation
    report_id = fields.Many2one(
        comodel_name='report_account_acc_asset',
        ondelete='cascade',
        index=True)
    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Asset Account'
    )
    category_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Category Account'
    )
    group_child_ids = fields.One2many(
        comodel_name='report_account_acc_asset_group',
        inverse_name='report_group_id',
        string='Report Account Details'
    )
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_residual = fields.Float(digits=(16, 2))

    initail_debit = fields.Float(digits=(16, 2))
    initail_credit = fields.Float(digits=(16, 2))
    debit = fields.Float(digits=(16, 2))
    credit = fields.Float(digits=(16, 2))

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
