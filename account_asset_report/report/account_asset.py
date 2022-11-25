# © 2021 Rosen Vladimirov (BioPrint Ltd.)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import pandas as pd

from odoo import models, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class ReportAccountAsset(models.TransientModel):
    _name = 'report_account_asset'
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
    base_type = fields.Selection([
        ('asset', 'By asset'),
        ('profile', 'By profile')
    ],
        string='Group by',
        default='asset',
    )
    type_report = fields.Selection([
        ('boot', 'Boot'),
        ('depreciation', 'Asset depreciation'),
        ('tax', 'Tax Asset depreciation'),
        ('none', 'Without asset depreciation'),
    ],
        string='Type report',
        default='depreciation',
    )
    type_group = fields.Selection([
        ('tax', 'Tax profile'),
        ('depreciation', 'Depreciation profile'),
        ('none', 'Without grouping'),
    ],
        string='Group By',
        default='none',
    )
    compare = fields.Boolean(
        string='Compare depreciation board'
    )
    threshold = fields.Boolean(
        string='Show only on up the threshold'
    )
    group_periods = fields.Boolean(
        string='Group periods',
    )
    group_assets = fields.Boolean(
        string='Group Asset by view',
        default=True,
    )
    include_old = fields.Boolean(
        string='Include fully depreciated ones',
        default=True,
    )
    asset_detail_ids = fields.One2many(
        comodel_name='report_account_asset_detail',
        inverse_name='report_id'
    )
    asset_group_ids = fields.One2many(
        comodel_name='report_account_asset_group',
        inverse_name='report_id'
    )
    asset_bg_group_ids = fields.One2many(
        comodel_name='report_account_asset_bg_group',
        inverse_name='report_id'
    )
    asset_bg_detail_ids = fields.One2many(
        comodel_name='report_account_asset_bg_detail',
        inverse_name='report_id'
    )
    asset_category_ids = fields.One2many(
        comodel_name='report_account_asset_profile',
        inverse_name='report_id'
    )
    asset_bg_category_ids = fields.One2many(
        comodel_name='report_account_asset_bg_profile',
        inverse_name='report_id'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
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
            return action.sudo().with_context(context, active_model=asset_report_model._name).report_action(
                asset_report_model.ids)
        return super(ReportAccountAsset, self).sudo().print_report(report_type=report_type,
                                                                   report_sub_type=report_sub_type)

    def _get_html(self):
        result = {}
        rcontext = {}
        context = dict(self.env.context)
        report = self.browse(context.get('active_id'))
        if report:
            rcontext['o'] = report.sudo()
            result['html'] = self.env.ref('account_financial_report.report_account_asset_report').render(rcontext)
        return result

    @api.model
    def get_html(self, given_context=None):
        return self._get_html()

    def get_buttons(self, given_context=None):
        # _logger.info("GET BUTTONS %s-%s" % (self, given_context))
        retr = []
        retr.append({'name': _('Print to PDF'), 'action': 'print_report', 'data_id': 'asset', 'ttype': 'qweb-pdf'})
        retr.append({'name': _('Export to XLSX'), 'action': 'print_report', 'data_id': 'asset', 'ttype': 'xlsx'})
        return retr

    def get_names(self, name):
        if name == 'fy_period':
            return _('Year')
        if name == 'counter':
            return _('Nr')
        elif name == 'state':
            return _('State')
        elif name == 'description':
            return _('Description')
        elif name == 'periods':
            return _('Periods/Percentage')
        elif name == 'commissioning':
            return _('Commissioning')
        elif name == 'fy_commissioning':
            return _('FY Commissioning')
        elif name == 'leave':
            return _('Date on remove')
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
        elif name == 'fy_residual':
            return _('FY Residual Value')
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
        self._prepare_asset_base()
        self._inject_depreciation_detail()
        self._inject_depreciation_bg_detail()

        # self._inject_depreciation_group()  # calculate by _recalculate_depreciation
        # self._inject_depreciation_bg_group()  # calculate by _recalculate_depreciation

        # self._inject_category_group()  # calculate by _recalculate_depreciation
        # self._inject_category_bg_group()  # calculate by _recalculate_depreciation

        self._recalculate_depreciation()
        self.invalidate_cache()

    def _get_periods(self, line=False, type=None, value=False, year=False):
        if not year:
            year = line and 'fy_period' in line._fields and line.fy_period or False
        if year or type == 'sum':
            if isinstance(year, str):
                year = fields.Date.from_string(year).year
            if not year:
                year = fields.Date.from_string(self.date_to).year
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
        else:
            year = fields.Date.from_string(self.date_to).year
            date_from = fields.Date.from_string(self.date_from).replace(day=1, month=1, year=year)
            date_from = fields.Date.to_string(date_from)

            date_to = fields.Date.from_string(self.date_to).replace(day=31, month=12, year=year)
            date_to = fields.Date.to_string(date_to)

            # date_from = self.date_from
            # date_to = self.date_to
        date_range = pd.date_range(date_from, date_to, freq='M')
        if type == 'depreciation':
            if line:
                return [getattr(line, "depreciation%s" % x.month) for x in date_range]
            return ["depreciation%s" % x.month for x in date_range]
        elif type == 'month':
            return ['%s' % x.month for x in date_range]
        elif type == 'sum':
            if line:
                sum_value = [getattr(line, "depreciation%s" % x.month) for x in date_range]
                size = len(sum_value) - len(value)
                if size > 0:
                    value += [0.0] * size
                # _logger.info("SUM %s:%s:%s" % (value, sum_value, size))
                return [value[inx] + line for inx, line in enumerate(sum_value)]
            return [0.0] * len(date_range)
        return ["%s" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]

    def _prepare_asset_base(self):
        # first get views
        query_inject_depreciation = \
            """INSERT INTO report_account_asset_group
    (report_id, create_uid, create_date, company_id, asset_id)
    (SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, acc.id
    FROM account_asset acc
    WHERE acc.type = 'view' AND acc.active = TRUE)"""
        query_inject_depreciation_params = (
            self.id, self.env.uid, self.company_id.id,
        )
        # _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        # After it fake asset for without parents
        query_inject_depreciation = \
            """INSERT INTO report_account_asset_group(report_id, create_uid, create_date, company_id) VALUES(%s, %s, NOW(), %s)"""
        query_inject_depreciation_params = (
            self.id, self.env.uid, self.company_id.id,
        )
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        # Asset profiles
        query_inject_depreciation = \
            """INSERT INTO report_account_asset_profile
    (profile_id, report_id, create_uid, create_date, company_id)
    (SELECT DISTINCT (profile_id) AS profile_id, %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id
    FROM account_asset acc
    WHERE acc.type = 'normal' AND acc.active = TRUE
    ORDER BY profile_id)"""
        query_inject_depreciation_params = (
            self.id, self.env.uid, self.company_id.id,
        )
        # _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        query_inject_depreciation = \
            """INSERT INTO report_account_asset_bg_group
(report_id, create_uid, create_date, company_id, asset_id)
(SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, acc.id
    FROM account_asset acc
    WHERE acc.type = 'view' AND acc.active = TRUE)"""
        query_inject_depreciation_params = (
            self.id, self.env.uid, self.company_id.id,
        )
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
        query_inject_depreciation = \
            """INSERT INTO report_account_asset_bg_group(report_id, create_uid, create_date, company_id) VALUES(%s, %s, NOW(), %s)"""
        query_inject_depreciation_params = (
            self.id, self.env.uid, self.company_id.id,
        )
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

        # Asset tax profiles
        query_inject_depreciation = \
            """INSERT INTO report_account_asset_bg_profile
    (profile_id, report_id, create_uid, create_date, company_id)
    (SELECT DISTINCT (tax_profile_id) AS profile_id, %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id
    FROM account_asset acc
    WHERE acc.type = 'normal' AND acc.active = TRUE
    ORDER BY tax_profile_id)"""
        query_inject_depreciation_params = (
            self.id, self.env.uid, self.company_id.id,
        )
        # _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
        self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_depreciation_detail(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            query_inject_depreciation = \
                """WITH depreciation AS
    (SELECT * FROM crosstab($$SELECT asset.asset_id, regexp_replace(asset.line_date::varchar, '[^0-9\\.]+', '', 'g') AS period, asset.amount
        FROM account_asset_line asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.company_id = %%s AND (asset.move_check = TRUE OR asset.init_entry) AND asset.type = 'depreciate' AND asset.line_date::varchar = ANY (ARRAY[%s]) ORDER BY 1$$, $$VALUES %s$$) AS t (%s))
    INSERT INTO report_account_asset_detail
        (report_id, create_uid, create_date, company_id, asset_id, parent_id, profile_id, state, fy_period, %s)
    SELECT %%s AS report_id, %%s AS create_uid, NOW() AS create_date, %%s AS company_id, asset.asset_id, acc.parent_id, acc.profile_id, acc.state, %%s AS fy_period, %s
        FROM depreciation asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.active = TRUE AND acc.state != 'draft'
        ORDER BY asset_id;""" % (
                    ", ".join(["'%s'" % x.strftime('%Y-%m-%d')[:10] for x in date_range]),
                    ",".join(["('%s')" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]),
                    "asset_id int, %s" % ",".join(['"depreciation%s" float' % x.month for x in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    "%s" % ", ".join(['%s' % 'coalesce("depreciation%s", 0.00)' % x.month for x in date_range]),)
            query_inject_depreciation_params = (
                self.company_id.id, self.id, self.env.uid, self.company_id.id, year
            )
            # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
            _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
            # insert old assets
            if year == years[0]:
                query_inject_depreciation = \
                    """WITH depreciation AS
        (SELECT DISTINCT ON (asset.asset_id) asset_id, acc.parent_id, acc.profile_id, asset.line_date FROM account_asset_line asset
            INNER JOIN account_asset AS acc
                ON asset.asset_id = acc.id
            WHERE acc.company_id = %s AND asset.type = 'depreciate')
        INSERT INTO report_account_asset_detail (report_id, create_uid, create_date, company_id, asset_id, parent_id, profile_id, state, fy_period)
            SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, asset.asset_id, acc.parent_id, acc.profile_id, 'old', %s AS fy_period
                FROM depreciation asset
                INNER JOIN account_asset AS acc
                    ON asset.asset_id = acc.id
                FULL JOIN report_account_asset_detail detail
                    ON detail.report_id = %s AND detail.asset_id = asset.asset_id
                WHERE line_date < %s AND detail.asset_id IS NULL AND acc.active = TRUE AND acc.state != 'draft'
                ORDER BY asset_id"""
                query_inject_depreciation_params = (
                    self.company_id.id, self.id, self.env.uid, self.company_id.id, year - 1, self.id, self.date_from
                )

                # _logger.info(
                #     "SQL INSERT OLDS AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
                self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)
                # insert all without desperation
                query_inject_depreciation = \
                    """INSERT INTO report_account_asset_detail (report_id, create_uid, create_date, company_id, asset_id, parent_id, profile_id, state, fy_period)
            SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, asset.id, asset.parent_id, asset.profile_id, asset.state, %s
                FROM account_asset asset
                WHERE asset.active = TRUE AND asset.state != 'draft' AND asset.method_number = 0
                ORDER BY id"""
                query_inject_depreciation_params = (
                    self.id, self.env.uid, self.company_id.id, year
                )
                # _logger.info("SQL INSERT WITHOUT AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
                self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_depreciation_group(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            query_inject_depreciation = \
                """WITH depreciation AS
    (SELECT * FROM crosstab($$SELECT asset.asset_id, regexp_replace(asset.line_date::varchar, '[^0-9\\.]+', '', 'g') AS period, asset.amount
        FROM account_asset_line asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.company_id = %%s AND (asset.move_check = TRUE OR asset.init_entry) AND asset.type = 'depreciate' AND asset.line_date::varchar = ANY (ARRAY[%s]) ORDER BY 1$$, $$VALUES %s$$) AS t (%s))
    UPDATE report_account_asset_group grp
        SET (report_id, create_uid, create_date, company_id,  %s) =
    (SELECT %%s AS report_id, %%s AS create_uid, NOW() AS create_date, %%s AS company_id, %s
    FROM (SELECT %s, %s
        FROM depreciation asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE grp.report_id = %%s AND grp.asset_id = acc.parent_id AND acc.active = TRUE AND acc.state != 'draft'
        UNION ALL
        SELECT %s, %s
        FROM report_account_asset_group as raagr
        INNER JOIN account_asset AS acc
            ON raagr.asset_id = acc.id
        WHERE raagr.report_id = %%s AND raagr.asset_id = acc.parent_id) as detail);""" % (
                    ", ".join(["'%s'" % x.strftime('%Y-%m-%d')[:10] for x in date_range]),
                    ",".join(["('%s')" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]),
                    "asset_id int, %s" % ",".join(['"depreciation%s" float' % x.month for x in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    "%s" % ", ".join(
                        ['%s' % 'sum(coalesce("depreciation%s"+"old_depreciation%s", 0.00))' % (x.month, x.month) for x
                         in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as old_depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as depreciation%s' % x.month for x in date_range]),
                    ", ".join(['depreciation%s as old_depreciation%s' % (x.month, x.month) for x in date_range]),
                )
            query_inject_depreciation_params = (
                self.company_id.id, self.id, self.env.uid, self.company_id.id, self.id, self.id,
            )
            _logger.info("SQL GROUP BEFORE UPDATE %s" % query_inject_depreciation)
            _logger.info("SQL GROUP UPDATE %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_category_group(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            query_inject_depreciation = \
                """WITH depreciation AS
    (SELECT * FROM crosstab($$SELECT asset.asset_id, regexp_replace(asset.line_date::varchar, '[^0-9\\.]+', '', 'g') AS period, asset.amount
        FROM account_asset_line asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.company_id = %%s AND (asset.move_check = TRUE OR asset.init_entry) AND asset.type = 'depreciate' AND asset.line_date::varchar = ANY (ARRAY[%s]) ORDER BY 1$$, $$VALUES %s$$) AS t (%s))
    UPDATE report_account_asset_profile prof
        SET (report_id, create_uid, create_date, company_id, %s) =
    (SELECT %%s AS report_id, %%s AS create_uid, NOW() AS create_date, %%s AS company_id, %s
        FROM (SELECT %s, %s
        FROM depreciation asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE prof.report_id = %%s AND prof.profile_id = acc.profile_id AND acc.active = TRUE AND acc.state != 'draft'
        UNION ALL
        SELECT %s, %s
        FROM report_account_asset_profile as raagr
        WHERE raagr.report_id = %%s AND raagr.profile_id = prof.profile_id) as detail);""" % (
                    ", ".join(["'%s'" % x.strftime('%Y-%m-%d')[:10] for x in date_range]),
                    ",".join(["('%s')" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]),
                    "asset_id int, %s" % ",".join(['"depreciation%s" float' % x.month for x in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    "%s" % ", ".join(
                        ['%s' % 'sum(coalesce("depreciation%s"+"old_depreciation%s", 0.00))' % (x.month, x.month) for x
                         in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as old_depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as depreciation%s' % x.month for x in date_range]),
                    ", ".join(['depreciation%s as old_depreciation%s' % (x.month, x.month) for x in date_range]),
                )
            query_inject_depreciation_params = (
                self.company_id.id, self.id, self.env.uid, self.company_id.id, self.id, self.id
            )
            # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
            _logger.info("SQL PROFILE UPDATE %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_depreciation_bg_detail(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            query_inject_depreciation = \
                """WITH depreciation AS
    (SELECT * FROM crosstab($$SELECT asset.asset_id, regexp_replace(asset.line_date::varchar, '[^0-9\\.]+', '', 'g') AS period, asset.amount
        FROM account_bg_asset_line asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.company_id = %%s AND (asset.type = 'depreciate' OR asset.type = 'storno') AND asset.line_date::varchar = ANY (ARRAY[%s]) ORDER BY 1$$, $$VALUES %s$$) AS t (%s))
    INSERT INTO report_account_asset_bg_detail
        (report_id, create_uid, create_date, company_id, asset_id, parent_id, profile_id, fy_period, %s)
    SELECT %%s AS report_id, %%s AS create_uid, NOW() AS create_date, %%s AS company_id, asset.asset_id, acc.parent_id, acc.tax_profile_id, %%s AS fy_period, %s
        FROM depreciation asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.active = TRUE AND acc.state != 'draft'
        ORDER BY asset_id;""" % (
                    ", ".join(["'%s'" % x.strftime('%Y-%m-%d')[:10] for x in date_range]),
                    ",".join(["('%s')" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]),
                    "asset_id int, %s" % ",".join(['"depreciation%s" float' % x.month for x in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    "%s" % ", ".join(['%s' % 'coalesce("depreciation%s", 0.00)' % x.month for x in date_range]),)
            query_inject_depreciation_params = (
                self.company_id.id, self.id, self.env.uid, self.company_id.id, year
            )
            # _logger.info("SQL BEFORE %s" % query_inject_taxtags)
            # _logger.info("SQL AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

            # insert old assets
            if year == years[0]:
                query_inject_depreciation = \
                    """WITH depreciation AS
        (SELECT DISTINCT ON (asset_id) asset_id, acc.parent_id, acc.tax_profile_id, asset.line_date  FROM account_asset_line asset
            INNER JOIN account_asset AS acc
                ON asset.asset_id = acc.id
            WHERE acc.company_id = %s AND (asset.type = 'depreciate' OR asset.type = 'storno'))
        INSERT INTO report_account_asset_bg_detail (report_id, create_uid, create_date, company_id, asset_id, parent_id, profile_id, state, fy_period)
            SELECT %s AS report_id, %s AS create_uid, NOW() AS create_date, %s AS company_id, asset.asset_id, acc.parent_id, acc.tax_profile_id, acc.state, %s AS fy_period
                FROM depreciation asset
                INNER JOIN account_asset AS acc
                    ON asset.asset_id = acc.id
                FULL JOIN report_account_asset_bg_detail detail
                    ON detail.report_id = %s AND detail.asset_id = asset.asset_id
                WHERE line_date < %s AND detail.asset_id IS NULL AND acc.active = TRUE AND acc.state != 'draft'
                ORDER BY asset_id, line_date"""
                query_inject_depreciation_params = (
                    self.company_id.id, self.id, self.env.uid, self.company_id.id, year - 1, self.id, self.date_from
                )
                # _logger.info(
                #     "SQL INSERT OLDS AFTER %s" % (query_inject_depreciation % query_inject_depreciation_params))
                self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_depreciation_bg_group(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            query_inject_depreciation = \
                """WITH depreciation AS
    (SELECT * FROM crosstab($$SELECT asset.asset_id, regexp_replace(asset.line_date::varchar, '[^0-9\\.]+', '', 'g') AS period, asset.amount
        FROM account_bg_asset_line asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.company_id = %%s AND (asset.type = 'depreciate' OR asset.type = 'storno') AND asset.line_date::varchar = ANY (ARRAY[%s]) ORDER BY 1$$, $$VALUES %s$$) AS t (%s))
    UPDATE report_account_asset_bg_group grp
        SET (report_id, create_uid, create_date, company_id, %s) =
    (SELECT %%s AS report_id, %%s AS create_uid, NOW() AS create_date, %%s AS company_id, %s
        FROM (SELECT %s, %s
        FROM depreciation asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE grp.report_id = %%s AND grp.asset_id = acc.parent_id AND acc.active = TRUE AND acc.state != 'draft'
        UNION ALL
        SELECT %s, %s
        FROM report_account_asset_bg_group as raagr
        INNER JOIN account_asset AS acc
            ON raagr.asset_id = acc.id
        WHERE raagr.report_id = %%s AND raagr.asset_id = acc.parent_id) as detail);""" % (
                    ", ".join(["'%s'" % x.strftime('%Y-%m-%d')[:10] for x in date_range]),
                    ",".join(["('%s')" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]),
                    "asset_id int, %s" % ",".join(['"depreciation%s" float' % x.month for x in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    "%s" % ", ".join(
                        ['%s' % 'sum(coalesce("depreciation%s"+"old_depreciation%s", 0.00))' % (x.month, x.month) for x in
                         date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as old_depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as depreciation%s' % x.month for x in date_range]),
                    ", ".join(['depreciation%s as old_depreciation%s' % (x.month, x.month) for x in date_range]),
                )
            query_inject_depreciation_params = (
                self.company_id.id, self.id, self.env.uid, self.company_id.id, self.id, self.id,
            )
            # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
            _logger.info("SQL BG GROUP %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _inject_category_bg_group(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            query_inject_depreciation = \
                """WITH depreciation AS
    (SELECT * FROM crosstab($$SELECT asset.asset_id, regexp_replace(asset.line_date::varchar, '[^0-9\\.]+', '', 'g') AS period, asset.amount
        FROM account_bg_asset_line asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE acc.company_id = %%s AND (asset.type = 'depreciate' OR asset.type = 'storno') AND asset.line_date::varchar = ANY (ARRAY[%s]) ORDER BY 1$$, $$VALUES %s$$) AS t (%s))
    UPDATE report_account_asset_bg_profile prof
        SET (report_id, create_uid, create_date, company_id, %s) =
    (SELECT %%s AS report_id, %%s AS create_uid, NOW() AS create_date, %%s AS company_id, %s
        FROM (SELECT %s, %s
        FROM depreciation asset
        INNER JOIN account_asset AS acc
            ON asset.asset_id = acc.id
        WHERE prof.report_id = %%s AND prof.profile_id = acc.tax_profile_id AND acc.active = TRUE AND acc.state != 'draft'
        UNION ALL
        SELECT %s, %s
        FROM report_account_asset_bg_profile as raagr
        WHERE raagr.report_id = %%s AND raagr.profile_id = prof.profile_id) as detail);""" % (
                    ", ".join(["'%s'" % x.strftime('%Y-%m-%d')[:10] for x in date_range]),
                    ",".join(["('%s')" % x.strftime('%Y-%m-%d')[:10].replace('-', '') for x in date_range]),
                    "asset_id int, %s" % ",".join(['"depreciation%s" float' % x.month for x in date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    "%s" % ", ".join(
                        ['%s' % 'sum(coalesce("depreciation%s"+"old_depreciation%s", 0.00))' % (x.month, x.month) for x in
                         date_range]),
                    ", ".join(['depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as old_depreciation%s' % x.month for x in date_range]),
                    ", ".join(['0.0 as depreciation%s' % x.month for x in date_range]),
                    ", ".join(['depreciation%s as old_depreciation%s' % (x.month, x.month) for x in date_range]),
                )
            query_inject_depreciation_params = (
                self.company_id.id, self.id, self.env.uid, self.company_id.id, self.id, self.id,
            )
            # _logger.info("SQL BEFORE %s" % query_inject_depreciation)
            _logger.info("SQL BG PROFILE %s" % (query_inject_depreciation % query_inject_depreciation_params))
            self.env.cr.execute(query_inject_depreciation, query_inject_depreciation_params)

    def _recalculate_depreciation(self):
        years = list(set(range(fields.Date.from_string(self.date_from).year,
                               fields.Date.from_string(self.date_to).year + 1)))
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
            for line in self.asset_detail_ids.filtered(lambda r: r.fy_period == year):
                line.threshold = not line.asset_id.parent_id \
                                 and line.profile_id.method_time == 'number' \
                                 and line.profile_id.method_number == 1
                line.depreciation_base = line.asset_id.depreciation_base
                line.fy_depreciation_base = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).fy_depreciation_base
                line.depreciation_begin = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).value_begin_depreciated
                line.depreciation_period = sum(self._get_periods(line=line, type='depreciation'))
                line.depreciation_end = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).value_depreciated
                line.residual = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).value_residual
                line.fy_residual = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).fy_value_residual

            # _inject_depreciation_group
            for line in self.asset_group_ids:
                if self.threshold:
                    child_ids = self.asset_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.parent_id == line.asset_id and not r.threshold)
                    if len(child_ids.ids) > 0:
                        line.child_ids |= child_ids
                    else:
                        line.child_ids |= self.asset_detail_ids.filtered(
                            lambda r: r.fy_period == year and r.asset_id == line.asset_id and not r.threshold)
                else:
                    child_ids = self.asset_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.parent_id == line.asset_id)
                    if len(child_ids.ids) > 0:
                        line.child_ids |= child_ids
                    else:
                        line.child_ids |= self.asset_detail_ids. \
                            filtered(lambda r: r.fy_period == year and r.asset_id == line.asset_id)
                for x in line.child_ids:
                    line.depreciation_base += x.depreciation_base
                    line.depreciation_begin += x.depreciation_begin
                    line.fy_depreciation_base += x.fy_depreciation_base
                    for y in date_range:
                        old_value = getattr(line, "depreciation%s" % y.month)
                        setattr(line, "depreciation%s" % y.month, old_value + getattr(x, "depreciation%s" % y.month))
                    line.depreciation_period += x.depreciation_period
                    line.depreciation_end += x.depreciation_end
                    line.residual += x.residual
                    line.fy_residual += x.fy_residual

            # _inject_category_group
            for line in self.asset_category_ids:
                if self.threshold:
                    line.child_ids = self.asset_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.profile_id == line.profile_id and not r.threshold)
                else:
                    line.child_ids = self.asset_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.profile_id == line.profile_id)

                for x in line.child_ids:
                    line.depreciation_base += x.depreciation_base
                    line.depreciation_begin += x.depreciation_begin
                    line.fy_depreciation_base += x.fy_depreciation_base
                    for y in date_range:
                        old_value = getattr(line, "depreciation%s" % y.month)
                        setattr(line, "depreciation%s" % y.month, old_value + getattr(x, "depreciation%s" % y.month))
                    line.depreciation_period += x.depreciation_period
                    line.depreciation_end += x.depreciation_end
                    line.residual += x.residual
                    line.fy_residual += x.fy_residual

            # _inject_depreciation_bg_detail
            for line in self.asset_bg_detail_ids.filtered(lambda r: r.fy_period == year):
                line.threshold = not line.asset_id.parent_id \
                                 and line.asset_id.method_tax_time == 'percentage' \
                                 and line.asset_id.fiscal_method_percentage == 0.0
                line.depreciation_base = line.asset_id.depreciation_base - line.asset_id.fiscal_correction_value
                line.fy_depreciation_base = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).fy_depreciation_base
                line.depreciation_begin = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).tax_value_begin_depreciated
                line.depreciation_period = sum(self._get_periods(line=line, type='depreciation'))
                line.depreciation_end = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).tax_value_depreciated
                line.residual = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).tax_value_residual
                line.fy_residual = line.asset_id.with_context(
                    dict(self._context, force_date=fields.Date.from_string(date_from))).tax_fy_value_residual

            # _inject_depreciation_bg_group
            for line in self.asset_bg_group_ids:
                if self.threshold:
                    child_ids = self.asset_bg_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.parent_id == line.asset_id and not r.threshold)
                    if len(child_ids.ids) > 0:
                        line.child_ids |= child_ids
                    else:
                        line.child_ids |= self.asset_bg_detail_ids.filtered(
                            lambda r: r.fy_period == year and r.asset_id == line.asset_id and not r.threshold)
                else:
                    child_ids = self.asset_bg_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.parent_id == line.asset_id)
                    if len(child_ids.ids) > 0:
                        line.child_ids |= child_ids
                    else:
                        line.child_ids |= self.asset_bg_detail_ids. \
                            filtered(lambda r: r.fy_period == year and r.asset_id == line.asset_id)
                for x in line.child_ids:
                    line.depreciation_base += x.depreciation_base
                    line.depreciation_begin += x.depreciation_begin
                    line.fy_depreciation_base += x.fy_depreciation_base
                    for y in date_range:
                        old_value = getattr(line, "depreciation%s" % y.month)
                        setattr(line, "depreciation%s" % y.month, old_value + getattr(x, "depreciation%s" % y.month))
                    line.depreciation_period += x.depreciation_period
                    line.depreciation_end += x.depreciation_end
                    line.residual += x.residual
                    line.fy_residual += x.fy_residual

            # _inject_category_bg_group
            for line in self.asset_bg_category_ids:
                if self.threshold:
                    line.child_ids = self.asset_bg_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.profile_id == line.profile_id and not r.threshold)
                else:
                    line.child_ids = self.asset_bg_detail_ids. \
                        filtered(lambda r: r.fy_period == year and r.profile_id == line.profile_id)

                for x in line.child_ids:
                    line.depreciation_base += x.depreciation_base
                    line.depreciation_begin += x.depreciation_begin
                    line.fy_depreciation_base += x.fy_depreciation_base
                    for y in date_range:
                        old_value = getattr(line, "depreciation%s" % y.month)
                        setattr(line, "depreciation%s" % y.month, old_value + getattr(x, "depreciation%s" % y.month))
                    line.depreciation_period += x.depreciation_period
                    line.depreciation_end += x.depreciation_end
                    line.residual += x.residual
                    line.fy_residual += x.fy_residual

        self.asset_group_ids.filtered(lambda r: r.depreciation_base == 0.0).unlink()
        self.asset_bg_group_ids.filtered(lambda r: r.depreciation_base == 0.0).unlink()


class ReportAccountAssetDetail(models.TransientModel):
    _name = 'report_account_asset_detail'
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
    parent_id = fields.Many2one(
        comodel_name='account.asset',
        string='Parent Asset',
        index=True,
    )
    report_group_id = fields.Many2one(
        comodel_name='report_account_asset_group',
        string='Parent Asset Report',
        ondelete='cascade',
        index=True)
    report_category_id = fields.Many2one(
        comodel_name='report_account_asset_profile',
        string='Parent Asset Profile Report',
        ondelete='cascade',
        index=True)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    depreciation_report = fields.One2many(
        comodel_name='report_account_asset_bg_detail',
        compute='_compute_account_asset_bg_detail',
        string='Depreciation report'
    )
    profile_id = fields.Many2one(
        comodel_name='account.asset.profile',
        string='Asset Profile',
    )
    state = fields.Selection([
        ('old', _('Before begin date')),
        ('draft', _('Draft')),
        ('sell', _('Wait for selling')),
        ('open', _('Running')),
        ('close', _('Close')),
        ('removed', _('Removed')),
    ], 'State')
    date_start = fields.Date('Commissioning', related='asset_id.date_start')
    method_number = fields.Integer(related="asset_id.method_number")
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    threshold = fields.Boolean()
    depreciation1 = fields.Float(digits=(16, 2))
    depreciation2 = fields.Float(digits=(16, 2))
    depreciation3 = fields.Float(digits=(16, 2))
    depreciation4 = fields.Float(digits=(16, 2))
    depreciation5 = fields.Float(digits=(16, 2))
    depreciation6 = fields.Float(digits=(16, 2))
    depreciation7 = fields.Float(digits=(16, 2))
    depreciation8 = fields.Float(digits=(16, 2))
    depreciation9 = fields.Float(digits=(16, 2))
    depreciation10 = fields.Float(digits=(16, 2))
    depreciation11 = fields.Float(digits=(16, 2))
    depreciation12 = fields.Float(digits=(16, 2))

    @api.multi
    def _compute_account_asset_bg_detail(self):
        for record in self:
            if record.report_id:
                record.depreciation_report = record.report_id.asset_bg_detail_ids.filtered(
                    lambda r: r.asset_id == record.asset_id)


class ReportAccountAssetGroup(models.TransientModel):
    _name = 'report_account_asset_group'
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
    depreciation_report = fields.One2many(
        comodel_name='report_account_asset_bg_group',
        compute='_compute_account_asset_group',
        string='Depreciation report'
    )
    state = fields.Selection([
        ('old', _('Before begin date')),
        ('draft', _('Draft')),
        ('sell', _('Wait for selling')),
        ('open', _('Running')),
        ('close', _('Close')),
        ('removed', _('Removed')),
        ('group', _('Groups')),
    ], 'State', default='group')
    date_start = fields.Date('Commissioning', related='asset_id.date_start')
    method_number = fields.Integer(related="asset_id.method_number")
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    # fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    depreciation1 = fields.Float(digits=(16, 2))
    depreciation2 = fields.Float(digits=(16, 2))
    depreciation3 = fields.Float(digits=(16, 2))
    depreciation4 = fields.Float(digits=(16, 2))
    depreciation5 = fields.Float(digits=(16, 2))
    depreciation6 = fields.Float(digits=(16, 2))
    depreciation7 = fields.Float(digits=(16, 2))
    depreciation8 = fields.Float(digits=(16, 2))
    depreciation9 = fields.Float(digits=(16, 2))
    depreciation10 = fields.Float(digits=(16, 2))
    depreciation11 = fields.Float(digits=(16, 2))
    depreciation12 = fields.Float(digits=(16, 2))

    @api.multi
    def _compute_account_asset_group(self):
        for record in self:
            if record.report_id:
                if record.asset_id:
                    record.depreciation_report = record.report_id.asset_bg_group_ids.filtered(
                        lambda r: r.asset_id == record.asset_id)
                else:
                    record.depreciation_report = record.report_id.asset_bg_group_ids.filtered(
                        lambda r: not r.asset_id)


class ReportAccountAssetProfile(models.TransientModel):
    _name = 'report_account_asset_profile'
    _inherit = 'account_financial_report_abstract'

    # Filters fields, used for data computation
    report_id = fields.Many2one(
        comodel_name='report_account_asset',
        ondelete='cascade',
        index=True)
    child_ids = fields.One2many(
        comodel_name='report_account_asset_detail',
        inverse_name='report_category_id',
        string='Report Details'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    profile_id = fields.Many2one(
        comodel_name='account.asset.profile',
        string='Asset Profile',
    )
    state = fields.Selection([
        ('old', _('Before begin date')),
        ('draft', _('Draft')),
        ('sell', _('Wait for selling')),
        ('open', _('Running')),
        ('close', _('Close')),
        ('removed', _('Removed')),
        ('profile', _('Profile')),
    ], 'State', default='profile')
    date_start = fields.Date('Commissioning', compute="_compute_date_start")
    method_number = fields.Integer(related="profile_id.method_number")
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    depreciation1 = fields.Float(digits=(16, 2))
    depreciation2 = fields.Float(digits=(16, 2))
    depreciation3 = fields.Float(digits=(16, 2))
    depreciation4 = fields.Float(digits=(16, 2))
    depreciation5 = fields.Float(digits=(16, 2))
    depreciation6 = fields.Float(digits=(16, 2))
    depreciation7 = fields.Float(digits=(16, 2))
    depreciation8 = fields.Float(digits=(16, 2))
    depreciation9 = fields.Float(digits=(16, 2))
    depreciation10 = fields.Float(digits=(16, 2))
    depreciation11 = fields.Float(digits=(16, 2))
    depreciation12 = fields.Float(digits=(16, 2))

    @api.multi
    @api.depends('child_ids')
    def _compute_date_start(self):
        for record in self:
            if len(record.child_ids.ids) > 0:
                record.date_start = record.child_ids[0].date_start
            else:
                record.date_start = False


class ReportAccountAssetBG(models.TransientModel):
    _name = 'report_account_asset_bg_detail'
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
    parent_id = fields.Many2one(
        comodel_name='account.asset',
        string='Parent Asset',
        index=True,
    )
    report_group_id = fields.Many2one(
        comodel_name='report_account_asset_bg_group',
        string='Parent Asset Report',
        ondelete='cascade',
        index=True)
    report_category_id = fields.Many2one(
        comodel_name='report_account_asset_bg_profile',
        string='Parent Asset Report',
        ondelete='cascade',
        index=True)
    report_detail_id = fields.Many2one(
        comodel_name='report_account_asset_detail',
        string='Detail Asset Report',
        ondelete='cascade',
        index=True)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    depreciation_report = fields.One2many(
        comodel_name='report_account_asset_detail',
        compute='_compute_account_asset_detail',
        string='Depreciation report'
    )
    profile_id = fields.Many2one(
        comodel_name='account.bg.asset.profile',
        string='Asset Profile',
    )
    threshold = fields.Boolean(
        compute='_compute_account_asset_detail',
        store=True,
    )
    state = fields.Selection([
        ('old', _('Before begin date')),
        ('draft', _('Draft')),
        ('sell', _('Wait for selling')),
        ('open', _('Running')),
        ('close', _('Close')),
        ('removed', _('Removed')),
        ('asset', _('BG Depreciation')),
    ], 'State', default='asset')
    date_start = fields.Date('Commissioning', related='asset_id.date_start')
    fiscal_method_percentage = fields.Float(related="asset_id.fiscal_method_percentage")
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    depreciation1 = fields.Float(digits=(16, 2))
    depreciation2 = fields.Float(digits=(16, 2))
    depreciation3 = fields.Float(digits=(16, 2))
    depreciation4 = fields.Float(digits=(16, 2))
    depreciation5 = fields.Float(digits=(16, 2))
    depreciation6 = fields.Float(digits=(16, 2))
    depreciation7 = fields.Float(digits=(16, 2))
    depreciation8 = fields.Float(digits=(16, 2))
    depreciation9 = fields.Float(digits=(16, 2))
    depreciation10 = fields.Float(digits=(16, 2))
    depreciation11 = fields.Float(digits=(16, 2))
    depreciation12 = fields.Float(digits=(16, 2))
    quart1 = fields.Float(digits=(16, 2))
    quart2 = fields.Float(digits=(16, 2))
    quart3 = fields.Float(digits=(16, 2))
    quart4 = fields.Float(digits=(16, 2))
    year = fields.Float(digits=(16, 2))

    @api.multi
    def _compute_account_asset_detail(self):
        for record in self:
            if record.report_id:
                record.depreciation_report = record.report_id.asset_detail_ids.filtered(
                    lambda r: r.asset_id == record.asset_id)


class ReportAccountAssetBGGroup(models.TransientModel):
    _name = 'report_account_asset_bg_group'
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
        comodel_name='report_account_asset_bg_detail',
        inverse_name='report_group_id',
        string='Report Details'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    depreciation_report = fields.One2many(
        comodel_name='report_account_asset_group',
        compute='_compute_account_asset_bg_group',
        string='Depreciation report'
    )
    state = fields.Selection([
        ('old', _('Before begin date')),
        ('draft', _('Draft')),
        ('sell', _('Wait for selling')),
        ('open', _('Running')),
        ('close', _('Close')),
        ('removed', _('Removed')),
        ('profile', _('Profile')),
    ], 'State', default='profile')
    fiscal_method_percentage = fields.Float(related="asset_id.fiscal_method_percentage")
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    depreciation1 = fields.Float(digits=(16, 2))
    depreciation2 = fields.Float(digits=(16, 2))
    depreciation3 = fields.Float(digits=(16, 2))
    depreciation4 = fields.Float(digits=(16, 2))
    depreciation5 = fields.Float(digits=(16, 2))
    depreciation6 = fields.Float(digits=(16, 2))
    depreciation7 = fields.Float(digits=(16, 2))
    depreciation8 = fields.Float(digits=(16, 2))
    depreciation9 = fields.Float(digits=(16, 2))
    depreciation10 = fields.Float(digits=(16, 2))
    depreciation11 = fields.Float(digits=(16, 2))
    depreciation12 = fields.Float(digits=(16, 2))

    @api.multi
    def _compute_account_asset_bg_group(self):
        for record in self:
            if record.report_id:
                if record.asset_id:
                    record.depreciation_report = record.report_id.asset_group_ids.filtered(
                        lambda r: r.asset_id == record.asset_id)
                else:
                    record.depreciation_report = record.report_id.asset_group_ids.filtered(
                        lambda r: not r.asset_id)


class ReportAccountAssetBGProfile(models.TransientModel):
    _name = 'report_account_asset_bg_profile'
    _inherit = 'account_financial_report_abstract'

    # Filters fields, used for data computation
    report_id = fields.Many2one(
        comodel_name='report_account_asset',
        ondelete='cascade',
        index=True)
    child_ids = fields.One2many(
        comodel_name='report_account_asset_bg_detail',
        inverse_name='report_category_id',
        string='Report Details'
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company'
    )
    profile_id = fields.Many2one(
        comodel_name='account.bg.asset.profile',
        string='Asset Profile',
    )
    state = fields.Selection([
        ('old', _('Before begin date')),
        ('draft', _('Draft')),
        ('sell', _('Wait for selling')),
        ('open', _('Running')),
        ('close', _('Close')),
        ('removed', _('Removed')),
        ('profile', _('Profile')),
    ], 'State', default='profile')
    date_start = fields.Date('Commissioning', compute="_compute_date_start")
    method_number = fields.Float(related="profile_id.method_percentage")
    depreciation_base = fields.Float(digits=(16, 2))
    fy_depreciation_base = fields.Float(digits=(16, 2))
    depreciation_begin = fields.Float(digits=(16, 2))
    depreciation_period = fields.Float(digits=(16, 2))
    depreciation_end = fields.Float(digits=(16, 2))
    residual = fields.Float(digits=(16, 2))
    fy_period = fields.Integer(string='Fiscal period')
    fy_residual = fields.Float(digits=(16, 2))
    depreciation1 = fields.Float(digits=(16, 2))
    depreciation2 = fields.Float(digits=(16, 2))
    depreciation3 = fields.Float(digits=(16, 2))
    depreciation4 = fields.Float(digits=(16, 2))
    depreciation5 = fields.Float(digits=(16, 2))
    depreciation6 = fields.Float(digits=(16, 2))
    depreciation7 = fields.Float(digits=(16, 2))
    depreciation8 = fields.Float(digits=(16, 2))
    depreciation9 = fields.Float(digits=(16, 2))
    depreciation10 = fields.Float(digits=(16, 2))
    depreciation11 = fields.Float(digits=(16, 2))
    depreciation12 = fields.Float(digits=(16, 2))

    @api.multi
    @api.depends('child_ids')
    def _compute_date_start(self):
        for record in self:
            if len(record.child_ids.ids) > 0:
                record.date_start = record.child_ids[0].date_start
            else:
                record.date_start = False
