#  -*- coding: utf-8 -*-
#  Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class TAXForms(models.Model):
    _name = 'tax.forms'
    _description = 'Tax forms for declare'

    sequence = fields.Integer(help='Used to order Tax forms in the dashboard view', default=10)
    name = fields.Char('Form Name', translate=True, required=True)
    code = fields.Char('Form code', required=True, index=False)
    prefix = fields.Char('Form prefix', required=True)
    active = fields.Boolean(default=True, help="Set active to false to hide the Tax form without removing it.")
    company_id = fields.Many2one('res.company',
                                 string='Company',
                                 required=True,
                                 readonly=True,
                                 index=True,
                                 default=lambda self: self.env.company,
                                 help="Company related to this forms")
    country_id = fields.Many2one('res.country', related='company_id.country_id', store=True)

    account_forms = fields.Selection(selection=[
        ('vat_form', _('VAT Declaration')),
    ], string='Tax form type', required=True, default='vat_form')

    line_tag_ids = fields.One2many('account.account.tag', inverse_name='form_id', string='Account tags')

    # file name
    file_name = fields.Char('File name')
    file_ext = fields.Selection(selection=[
        ('txt', _('Text file (fixed width)')),
        ('csv', _('CSV file (Comma-separated values)')),
        ('xml', _('XML File (intra-stat)'))
    ], string='File extension fo export')

    _sql_constraints = [
        ('code_company_uniq', 'unique (company_id, code)', 'Journal codes must be unique per company.'),
    ]

    @api.onchange('prefix')
    @api.depends('line_tag_ids')
    def _onchange_prefix(self):
        for record in self:
            for line in record.line_tag_ids:
                line.code = f"tag_{record.prefix}_{''.join(filter(str.isdigit, line.name))}"
