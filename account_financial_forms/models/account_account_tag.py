#  -*- coding: utf-8 -*-
#  Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class AccountAccountTag(models.Model):
    _inherit = 'account.account.tag'

    form_id = fields.Many2one('tax.forms', 'Account form', index=True)
    applicability = fields.Selection(selection_add=[
        ('information', _('Information')),
        ('sum', _('Sum tags')),
    ], ondelete={'information': 'set default', 'sum': 'set default'})
    display_name = fields.Char(compute='_compute_display_name')
    sum_tag_ids = fields.Many2many('account.account.tag',
                                   'sum_account_tag_rel',
                                   'tag_parent_id',
                                   'tag_sum_id',
                                   'Tags to sum')

    @api.depends('form_id', 'name', 'code')
    def _compute_display_name(self):
        for record in self:
            company_name = ""
            code = record.name
            if record.name:
                code = ''.join(filter(str.isdigit, record.name))
            if record.code:
                code = ''.join(filter(str.isdigit, record.code))
            if record.form_id:
                company_name = f" in {record.form_id.company_id.name}"
            record.display_name = (f"[{record.tax_negate and '-' or ''}{code}]"
                                   f" {company_name}-{record.country_id.code}")

    def name_get(self):
        res = []
        for record in self:
            code = record.name
            if record.name:
                code = ''.join(filter(str.isdigit, record.name))
            if record.code:
                code = ''.join(filter(str.isdigit, record.code))
            res.append((record.id, f"{record.tax_negate and '-' or ''}{code}"))
        return res

    @api.onchange('name')
    @api.depends('form_id')
    def _onchange_name(self):
        for record in self:
            record.code = f"tag_{record.form_id.prefix}_{''.join(filter(str.isdigit, record.name))}"
