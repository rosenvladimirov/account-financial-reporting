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
    group_assets = fields.Boolean(
        string='Group Asset by view',
        default=True,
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
        # _logger.info("RES %s:%s:%s" % (asset_report_model, self._context, action))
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
        self._recalculate_depreciation()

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
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year+1)))
        for year in years:
            date_from = fields.Date.from_string(self.date_from).replace(day=1, month=1, year=year)
            if fields.Date.from_string(self.date_from) > date_from:
                date_from = self.date_from
            else:
                date_from = fields.Date.to_string(date_from)
            date_to = fields.Date.from_string(self.date_to).replace(day=31, month=12, year=year)
            if fields.Date.from_string(self.date_to) < date_to:
                date_to = self.date_to
            else:
                date_to = fields.Date.to_string(date_to)

            query_inject_depreciation = \
    """WITH detail_report as
    (SELECT
        asset_id,
        account_id,
        sum(initial_debit) as initial_debit,
        sum(initial_credit) as initial_credit,
        sum(initial_balance) as initial_balance,
        sum(initial_amount_currency) as initial_amount_currency,
        sum(debit) as debit,
        sum(credit) as credit,
        sum(balance) as balance,
        sum(amount_currency) as amount_currency,
        sum(end_debit) as end_debit,
        sum(end_credit) as end_credit,
        sum(end_balance) as end_balance,
        sum(end_amount_currency) as end_amount_currency
        FROM (SELECT
                aml.asset_id as asset_id,
                aml.account_id as account_id,
                SUM(COALESCE(aml.debit, 0.0)) as initial_debit,
                SUM(COALESCE(aml.credit, 0.0)) as initial_credit,
                SUM(COALESCE(aml.balance, 0.0)) as initial_balance,
                SUM(COALESCE(aml.amount_currency, 0.0)) as initial_amount_currency,
                0.0 as debit,
                0.0 as credit,
                0.0 as balance,
                0.0 as amount_currency,
                0.0 as end_debit,
                0.0 as end_credit,
                0.0 as end_balance,
                0.0 as end_amount_currency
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
                    0.0 as initial_debit,
                    0.0 as initial_credit,
                    0.0 as initial_balance,
                    0.0 as initial_amount_currency,
                    SUM(COALESCE(aml.debit, 0.0)) as debit,
                    SUM(COALESCE(aml.credit, 0.0)) as credit,
                    SUM(COALESCE(aml.balance, 0.0)) as balance,
                    SUM(COALESCE(aml.amount_currency, 0.0)) as amount_currency,
                    0.0 as end_debit,
                    0.0 as end_credit,
                    0.0 as end_balance,
                    0.0 as end_amount_currency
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
            UNION ALL
                SELECT
                    aml.asset_id as asset_id,
                    aml.account_id as account_id,
                    0.0 as initial_debit,
                    0.0 as initial_credit,
                    0.0 as initial_balance,
                    0.0 as initial_amount_currency,
                    0.0 as debit,
                    0.0 as credit,
                    0.0 as balance,
                    0.0 as amount_currency,
                    SUM(COALESCE(aml.debit, 0.0)) as end_debit,
                    SUM(COALESCE(aml.credit, 0.0)) as end_credit,
                    SUM(COALESCE(aml.balance, 0.0)) as end_balance,
                    SUM(COALESCE(aml.amount_currency, 0.0)) as end_amount_currency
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
            ORDER BY asset_id, account_id) as det
        GROUP BY asset_id, account_id
        ORDER BY asset_id)
    INSERT INTO report_account_acc_asset_detail as rd (
                    create_uid,
                    create_date,
                    report_id,
                    asset_id,
                    account_id,
                    initial_debit,
                    initial_credit,
                    initial_balance,
                    initial_amount_currency,
                    debit,
                    credit,
                    balance,
                    amount_currency,
                    end_debit,
                    end_credit,
                    end_balance,
                    end_amount_currency,
                    fy_period,
                    company_id)
                SELECT
                    %s as create_uid,
                    NOW() as create_date,
                    %s as report_id,
                    detail_report.asset_id,
                    detail_report.account_id,
                    detail_report.initial_debit,
                    detail_report.initial_credit,
                    detail_report.initial_balance,
                    detail_report.initial_amount_currency,
                    detail_report.debit,
                    detail_report.credit,
                    detail_report.balance,
                    detail_report.amount_currency,
                    detail_report.end_debit,
                    detail_report.end_credit,
                    detail_report.end_balance,
                    detail_report.end_amount_currency,
                    %s as fy_period,
                    %s as company_id
                FROM detail_report"""
            query_inject_depreciation_params = (
                self.company_id.id, date_from,
                self.company_id.id, date_from, date_to,
                self.company_id.id, date_to,
                self.env.uid, self.id, year, self.company_id.id,
            )
            # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
            # _logger.info("SQL AFTER DETAIL %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        for line in self.asset_detail_ids:
            line.threshold = line.asset_id.profile_id.method_time == 'number' and line.asset_id.profile_id.method_number == 1 or False

    def _inject_depreciation_group(self):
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
        query_inject_depreciation_params = (
            self.env.uid, self.id, self.company_id.id, self.company_id.id, self.date_to,
        )

        # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
        # _logger.info("SQL AFTER GROUP %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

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
        query_inject_depreciation_params = (
            self.env.uid, self.id, self.company_id.id, self.company_id.id, self.date_to,
        )
        # _logger.info("SQL AFTER GROUP %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _recalculate_depreciation(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year+1)))
        for year in years:
            date_from = fields.Date.from_string(self.date_from).replace(day=1, month=1, year=year)
            if fields.Date.from_string(self.date_from) > date_from:
                date_from = self.date_from
            else:
                date_from = fields.Date.to_string(date_from)
            date_to = fields.Date.from_string(self.date_to).replace(day=31, month=12, year=year)
            if fields.Date.from_string(self.date_to) < date_to:
                date_to = self.date_to
            else:
                date_to = fields.Date.to_string(date_to)
            date_range = pd.date_range(date_from, date_to, freq='M')

            # _inject_depreciation_detail
            child_ids = self.asset_detail_ids.\
                filtered(lambda r: r.asset_id.state not in ('draft', 'sell') and r.fy_period == year)

            for line in child_ids:
                line.threshold = line.asset_id.profile_id.method_time == 'number'\
                                 and line.asset_id.profile_id.method_number == 1 and not line.asset_id.parent_id
                line.depreciation_base = line.asset_id.depreciation_base
                line.date_buy = line.asset_id.date_buy
                line.date_remove = line.asset_id.date_remove
                line.date_start = line.asset_id.date_start

                if date_from <= line.asset_id.date_buy <= date_to:
                    line.fy_enter_base = line.asset_id.depreciation_base
                if line.asset_id.date_remove and date_from <= line.asset_id.date_remove <= date_to:
                    line.fy_exit_base = line.asset_id.depreciation_base
                line.fy_depreciation_base = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).fy_depreciation_base
                line.depreciation_begin = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).value_begin_depreciated
                line.depreciation_end = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).value_depreciated
                line.residual = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).value_residual
                line.fy_residual = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).fy_value_residual

            # _inject_depreciation_group
            for line in self.asset_group_ids:
                if self.threshold:
                    child_ids = self.asset_detail_ids.\
                        filtered(lambda r: r.fy_period == year and r.asset_id == line.asset_id and not r.threshold)
                    if len(child_ids.ids) > 0:
                        line.child_ids |= child_ids.filtered(lambda r: r.asset_id.state not in ('draft', 'sell'))
                    else:
                        line.child_ids |= self.asset_detail_ids.filtered(
                            lambda r: r.fy_period == year and r.asset_id == line.asset_id and not r.threshold)
                else:
                    child_ids = self.asset_detail_ids.\
                        filtered(lambda r: r.fy_period == year and r.asset_id.parent_id == line.asset_id)
                    if len(child_ids.ids) > 0:
                        line.child_ids |= child_ids.filtered(lambda r: r.asset_id.state not in ('draft', 'sell'))
                    else:
                        line.child_ids |= self.asset_detail_ids.\
                            filtered(lambda r: r.fy_period == year and r.asset_id == line.asset_id)

                # check for accounts and fix from in movement
                account_move_line_ids = self.env['account.move.line']. \
                    search([('asset_id', '=', line.asset_id.id), ('stock_move_id', '!=', False)])
                for account_move_line_id in account_move_line_ids:
                    move = account_move_line_id.stock_move_id
                    if move.product_id.valuation == 'real_time' and move._is_in():
                        account_id = move.account_move_line_ids.filtered(lambda r: r.debit > 0.0).mapped(
                            'account_id')
                        if len(account_id.ids):
                            account_id = account_id[0]
                        if account_id != line.category_account_id:
                            line.category_account_id = account_id

                # line.child_ids = self.asset_detail_ids.filtered(lambda r: r.asset_id == line.asset_id)
                # line.threshold = line.asset_id.profile_id.method_time == 'number' and line.asset_id.profile_id.method_number == 1
                # initial_debit = initial_credit = initial_amount_currency = debit = credit = amount_currency = 0.0

                for inx, x in enumerate(line.child_ids):
                    if inx == 0:
                        line.depreciation_base = x.depreciation_base
                        if date_from <= line.asset_id.date_buy <= date_to:
                            line.fy_enter_base = x.depreciation_base
                        if line.asset_id.date_remove and date_from <= line.asset_id.date_remove <= date_to:
                            line.fy_exit_base = x.depreciation_base
                        line.depreciation_begin = x.depreciation_begin
                        line.fy_depreciation_base = x.fy_depreciation_base
                        line.depreciation_period = x.depreciation_period
                        line.depreciation_end = x.depreciation_end
                        line.residual = x.residual
                        line.fy_residual = x.fy_residual
                    line.initial_debit += x.initial_debit
                    line.initial_credit += x.initial_credit
                    line.initial_amount_currency += x.initial_amount_currency
                    line.debit += x.debit
                    line.credit += x.credit
                    line.amount_currency += x.amount_currency
                    line.end_debit += x.end_debit
                    line.end_credit += x.end_credit
                    line.end_amount_currency += x.end_amount_currency

            # _inject_category_group
            for line in self.asset_account_ids:
                # if self.threshold:
                #     child_ids = self.asset_detail_ids.\
                #         filtered(lambda r: r.fy_period == year and r.asset_id.profile_id == line.asset_id.profile_id and not r.threshold)
                #     if len(child_ids.ids) > 0:
                #         line.child_ids |= child_ids
                #     else:
                #         line.child_ids |= self.asset_detail_ids.filtered(
                #             lambda r: r.fy_period == year and r.asset_id.profile_id == line.asset_id.profile_id and not r.threshold)
                # else:
                #     child_ids = self.asset_detail_ids.\
                #         filtered(lambda r: r.fy_period == year and r.asset_id.profile_id == line.asset_id.profile_id)
                #     if len(child_ids.ids) > 0:
                #         line.child_ids |= child_ids
                #     else:
                #         line.child_ids |= self.asset_detail_ids.\
                #             filtered(lambda r: r.fy_period == year and r.asset_id == line.asset_id)

                line.group_child_ids = self.asset_group_ids.filtered(lambda r: r.category_account_id == line.category_account_id)

                for x in self.asset_group_ids.filtered(lambda r: r.category_account_id == line.category_account_id):
                    line.depreciation_base += x.depreciation_base
                    line.fy_enter_base += x.fy_enter_base
                    line.fy_exit_base += x.fy_exit_base
                    line.depreciation_begin += x.depreciation_begin
                    line.fy_depreciation_base += x.fy_depreciation_base
                    line.depreciation_period += x.depreciation_period
                    line.depreciation_end += x.depreciation_end
                    line.residual += x.residual
                    line.fy_residual += x.fy_residual

                    line.initial_debit += x.initial_debit
                    line.initial_credit += x.initial_credit
                    line.debit += x.debit
                    line.credit += x.credit
                    line.end_debit += x.end_debit
                    line.end_credit += x.end_credit

        # self.asset_group_ids.filtered(lambda r: r.depreciation_base == 0.0).unlink()
        # self.asset_bg_group_ids.filtered(lambda r: r.depreciation_base == 0.0).unlink()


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
    account_id = fields.Many2one(
        comodel_name='account.account',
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
    # For asset information
    depreciation_base = fields.Float(digits=(16, 2))
    fy_enter_base = fields.Float(digits=(16, 2))
    fy_exit_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    threshold = fields.Boolean()
    date_buy = fields.Date('Buy date')
    date_remove = fields.Date('Remove date')
    date_start = fields.Date('Date depreciation start')
    # for account data information
    initial_debit = fields.Float(digits=(16, 2))
    initial_credit = fields.Float(digits=(16, 2))
    initial_balance = fields.Monetary(
        compute='_store_initial_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    initial_amount_currency = fields.Float(digits=(16, 2))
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

    end_debit = fields.Float(digits=(16, 2))
    end_credit = fields.Float(digits=(16, 2))
    end_balance = fields.Monetary(
        compute='_store_end_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    end_amount_currency = fields.Float(digits=(16, 2))

    @api.depends('initial_debit', 'initial_credit')
    def _store_initial_balance(self):
        for line in self:
            line.balance = line.initial_debit - line.initial_credit

    @api.depends('debit', 'credit')
    def _store_balance(self):
        for line in self:
            line.balance = line.debit - line.credit

    @api.depends('end_debit', 'end_credit')
    def _store_end_balance(self):
        for line in self:
            line.end_balance = line.end_debit - line.end_credit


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

    initial_debit = fields.Float(digits=(16, 2))
    initial_credit = fields.Float(digits=(16, 2))
    initial_balance = fields.Monetary(
        compute='_store_initial__balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    initial_amount_currency = fields.Float(digits=(16, 2))

    end_debit = fields.Float(digits=(16, 2))
    end_credit = fields.Float(digits=(16, 2))
    end_balance = fields.Monetary(
        compute='_store_end_balance',
        store=True,
        currency_field='company_currency_id',
        help="Technical field holding the debit - credit in order to open meaningful graph views from reports"
    )
    end_amount_currency = fields.Float(digits=(16, 2))

    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency'
    )
    depreciation_base = fields.Float(digits=(16, 2))
    fy_enter_base = fields.Float(digits=(16, 2))
    fy_exit_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_residual = fields.Float(digits=(16, 2))

    @api.depends('initial_debit', 'initial_credit')
    def _store_initial__balance(self):
        for line in self:
            line.initial_balance = line.initial_debit - line.initial_credit

    @api.depends('debit', 'credit')
    def _store_balance(self):
        for line in self:
            line.balance = line.debit - line.credit

    @api.depends('end_debit', 'end_credit')
    def _store_end_balance(self):
        for line in self:
            line.end_balance = line.end_debit - line.end_credit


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
    fy_enter_base = fields.Float(digits=(16, 2))
    fy_exit_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_residual = fields.Float(digits=(16, 2))

    initial_debit = fields.Float(digits=(16, 2))
    initial_credit = fields.Float(digits=(16, 2))
    debit = fields.Float(digits=(16, 2))
    credit = fields.Float(digits=(16, 2))
    end_debit = fields.Float(digits=(16, 2))
    end_credit = fields.Float(digits=(16, 2))
    end_amount_currency = fields.Float(digits=(16, 2))

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
