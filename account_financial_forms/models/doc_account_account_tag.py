#  -*- coding: utf-8 -*-
#  -*- coding: utf-8 -*-
#  Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class DocAccountAccountTag(models.Model):
    _name = 'doc.account.account.tag'
    _inherits = {'account.account.tag': 'form_id'}
    _description = 'Document base on tax administration forms'

    def _selection_field_name(self):
        return [
            ('res_company__vat', _('Company VAT')),
            ('account_move__company_id', _('Company name')),
            ('res_company__address', _('Company address')),
            ('res_company__l10n_bg_tax_contact_id', _('Company person represent')),
            ('account_move__date_range_fm_id', _('Fiscal period')),
            ('res_partner__vat', _('Partner VAT')),
            ('account_move_line__partner_id', _('Partner name')),
        ]

    field_name = fields.Selection(selection=lambda self: self._selection_field_name(), string='Field name')
    sum_tag_ids = fields.Many2many('account.account.tag', 'rel_sum_tag_ids', string='Tags to sum')
