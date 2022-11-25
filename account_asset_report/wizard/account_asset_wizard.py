# Copyright  2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models, _
from odoo.tools.safe_eval import safe_eval
from odoo.tools import pycompat
from odoo.exceptions import ValidationError


class AccountAssetReportWizard(models.TransientModel):
    _name = "account.asset.report.wizard"

    company_id = fields.Many2one(
        comodel_name='res.company',
        default=lambda self: self.env.user.company_id,
        required=False,
        string='Company'
    )
    date_range_id = fields.Many2one(
        comodel_name='date.range',
        string='Date range'
    )
    date_range_name = fields.Char("Date range name")
    date_from = fields.Date('Start Date', required=True)
    date_to = fields.Date('End Date', required=True)
    type_source = fields.Selection([
        ('asset', 'Asset files'),
        ('account', 'Account movies'),
        ('close', 'Leaves/Close by asset files'),
        ('leave', 'Leaves by account moves'),
        ],
        string='Source',
        default='asset',
    )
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
    use_year = fields.Boolean(
        string='Use fiscal year',
        default=True,
    )
    compare = fields.Boolean(
        string='Compare depreciation board'
    )
    threshold = fields.Boolean(
        string='Show only on up the threshold',
        default=True,
    )
    include_old = fields.Boolean(
        string='Include fully depreciated ones',
        default=True,
    )
    clear_movement = fields.Boolean(
        string='Without account move'
    )
    group_periods = fields.Boolean(
        string='Group periods',
    )
    group_assets = fields.Boolean(
        string='Group Asset by view',
        default=True,
    )

    @api.onchange('company_id')
    def onchange_company_id(self):
        if self.company_id and self.date_range_id.company_id and \
                self.date_range_id.company_id != self.company_id:
            self.date_range_id = False
        res = {'domain': {'date_range_id': [],
                          }
               }
        if not self.company_id:
            return res
        else:
            res['domain']['date_range_id'] += [
                '|', ('company_id', '=', self.company_id.id),
                ('company_id', '=', False)]
        return res

    @api.onchange('date_range_id')
    def onchange_date_range_id(self):
        """Handle date range change."""
        self.date_from = self.date_range_id.date_start
        self.date_to = self.date_range_id.date_end
        self.date_range_name = self.date_range_id.name

    @api.onchange('base_type')
    def onchange_base_type(self):
        if self.base_type == 'profile':
            self.type_report = 'none'
            self.type_group = 'depreciation'
        elif self.base_type == 'asset':
            self.type_report = 'depreciation'
            self.type_group = 'none'

    @api.multi
    @api.constrains('company_id', 'date_range_id')
    def _check_company_id_date_range_id(self):
        for rec in self.sudo():
            if rec.company_id and rec.date_range_id.company_id and\
                    rec.company_id != rec.date_range_id.company_id:
                raise ValidationError(
                    _('The Company in the Vat Report Wizard and in '
                      'Date Range must be the same.'))

    @api.multi
    def button_export_html(self):
        self.ensure_one()
        vals = {}
        if self.type_source == 'asset':
            action = self.env.ref(
                'account_financial_report.action_report_account_asset')
            curr_context = self._context
            vals = action.read()[0]
            context1 = vals.get('context', {})
            if curr_context.get('add_context', False):
                context1.update(curr_context.get('add_context'))
            if isinstance(context1, pycompat.string_types):
                context1 = safe_eval(context1)
            model = self.env['report_account_asset']
            report = model.create(self._prepare_account_asset_report())
            report.compute_data_for_report()
            context1['active_id'] = report.id
            context1['active_ids'] = report.ids
            vals['context'] = context1
        elif self.type_source == 'account':
            action = self.env.ref(
                'account_financial_report.action_report_account_acc_asset')
            curr_context = self._context
            vals = action.read()[0]
            context1 = vals.get('context', {})
            if curr_context.get('add_context', False):
                context1.update(curr_context.get('add_context'))
            if isinstance(context1, pycompat.string_types):
                context1 = safe_eval(context1)
            model = self.env['report_account_acc_asset']
            report = model.create(self._prepare_account_acc_asset_report())
            report.compute_data_for_report()
            context1['active_id'] = report.id
            context1['active_ids'] = report.ids
            vals['context'] = context1
        return vals

    @api.multi
    def button_export_pdf(self):
        self.ensure_one()
        report_type = 'qweb-pdf'
        return self._export(report_type)

    @api.multi
    def button_export_xlsx(self):
        self.ensure_one()
        report_type = 'xlsx'
        return self._export(report_type)

    def _prepare_account_asset_report(self):
        self.ensure_one()
        return {
            'name': 'Depreciation Report for %s' % self.date_range_name,
            'company_id': self.company_id.id,
            'date_range_id': self.date_range_id.id,
            'date_range_name': self.date_range_name,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'type_report': self.type_report,
            'type_group': self.type_group,
            'compare': self.compare,
            'threshold': self.threshold,
            'include_old': self.include_old,
            'base_type': self.base_type,
            'group_periods': self.group_periods,
            'group_assets': self.group_assets,
        }

    def _prepare_account_acc_asset_report(self):
        self.ensure_one()
        return {
            'name': 'Depreciation Report for %s' % self.date_range_name,
            'company_id': self.company_id.id,
            'date_range_id': self.date_range_id.id,
            'date_range_name': self.date_range_name,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'threshold': self.threshold,
            'include_old': self.include_old,
            'clear_movement': self.clear_movement,
            'base_type': self.base_type,
            'group_periods': self.group_periods,
            'group_assets': self.group_assets,
        }

    def _export(self, report_type):
        """Default export is PDF."""
        if self.type_source == 'asset':
            model = self.env['report_account_asset']
            report = model.create(self._prepare_account_asset_report())
            report.compute_data_for_report()
        elif self.type_source == 'account':
            model = self.env['report_account_acc_asset']
            report = model.create(self._prepare_account_acc_asset_report())
            report.compute_data_for_report()
        else:
            return False
        return report.print_report(report_type)
