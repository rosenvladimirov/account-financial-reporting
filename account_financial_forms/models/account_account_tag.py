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
            if record.form_id:
                company_name = f" in {record.form_id.company_id.name}"
            record.display_name = f"[{record.country_id.code}]{record.code}{company_name}"

    @api.onchange('name')
    @api.depends('form_id')
    def _onchange_name(self):
        for record in self:
            record.code = f"tag_{record.form_id.prefix}_{''.join(filter(str.isdigit, record.name))}"
