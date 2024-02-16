#  -*- coding: utf-8 -*-
#  Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

MODELS = {
    'account_move': 'am',
    'account_move_line': 'aml',
    'res_company': 'c',
    'res_partner': 'p',
    'account_account_tag_account_move_line_rel': 'aml_rel',
    'account_account_tag': 'aat',
}


class AccountFormBaseReport(models.Model):
    _name = 'account.form.base.report'
    _auto = False
    _rec_name = 'report_date'
    _order = 'report_date desc'

    # -----------------
    # Base group fields
    # -----------------
    account_move_company_id = fields.Many2one('res.company', readonly=True)
    res_company_vat = fields.Char('Company VAT', readonly=True)
    res_company_address = fields.Char('Company address', readonly=True)
    res_company_l10n_bg_tax_contact_id = fields.Many2one('res.partner', 'Tax administrator', readonly=True)
    account_move_date_range_fm_id = fields.Many2one('date.range', "Fiscal period", readonly=True)
    account_move_date = fields.Date('Date account move', readonly=True)
    date_from = fields.Date('Date from', readonly=True)
    date_to = fields.Date('Date to', readonly=True)
    report_date = fields.Date('Date of declaration', readonly=True)
    form_id = fields.Many2one('tax.forms', 'Report form', readonly=True)

    def _select_info(self, tags_info, mode=0, with_name=False, field_prefix=False):
        tags_info_complete = []
        for line in tags_info:
            model_name, field_name = line.field_name.split('__')
            if mode == 0:
                tags_info_complete.append(f"{MODELS[model_name]}.{field_name} AS {'%s_%s' % (model_name, field_name)}")
            elif mode == 1:
                field_info = self.env[model_name].fields_get(field_name)[field_name]
                if field_info['type'] in ('many2one', 'many2many'):
                    tags_info_complete.append(f"{field_name} integer")
                elif field_info['type'] in ('char', 'selection'):
                    tags_info_complete.append(f"{field_name} varchar")
                elif field_info['type'] == 'date':
                    tags_info_complete.append(f"{field_name} date")
                elif field_info['type'] == 'datetime':
                    tags_info_complete.append(f"{field_name} timestamp")
                elif field_info['type'] == 'flot':
                    tags_info_complete.append(f"{field_name} numeric")
            elif mode == '2' and with_name and field_prefix:
                as_field_name = ''.join(filter(str.isdigit, line.code)).zfill(2)
                tags_info_complete.append(f"{with_name}.{field_name} AS {'%s_%s' % (field_prefix, as_field_name)}")
            elif mode == '3' and with_name and field_prefix:
                as_field_name = ''.join(filter(str.isdigit, line.code)).zfill(2)
                tags_info_complete.append(f"{with_name}.{as_field_name} AS {'%s_%s' % (field_prefix, as_field_name)}")
        return ", ".join(["'%s'" % ''.join([x for x in tags_info_complete])])

    def _select(self, date_to, date_from=False, form_id=False, date_range_fm_id=False):
        date_now = fields.Date.today()
        company_id = self.env.user.company_id.id
        if not date_range_fm_id:
            date_range = ""
        else:
            date_range = "date_range_fm_id, "
            date_to = date_range_fm_id.start_date
            date_from = date_range_fm_id.date_end

        if not form_id:
            form_field = 0
        else:
            form_field = form_id.id
        tags = self.env['tax.forms'].browse(form_id.ids).mapped('line_tag_ids')
        tags_amount = tags.filtered(lambda r: r.applicability == 'taxes')
        tags_amount_fields = self._select_info(tags_amount, mode=3, with_name='purchase_tags', field_prefix='tag_03_')
        tags_info = tags.filtered(lambda r: r.applicability == 'information' and r.field_name != 'company_id')
        tags_info_fields = self._select_info(tags_info, mode=2, with_name='purchase_tags', field_prefix='tag_03_')
        query = f"""{date_now} AS report_date, {date_from} AS date_from, {date_to} AS date_to, date AS account_move_date, {company_id} as account_move_company_id, %s{form_field} as form_id """ % date_range
        query += f""", aml.move_id, {tags_info_fields}, {tags_amount_fields}"""
        return query

    def _select_domain_type(self, form_id):
        if form_id.account_forms == 'vat_form':
            domain_type = """ANY({'in_invoice', 'in_refund', 'in_receipt', 'out_invoice', 'out_refund', 'out_receipt'}::text[])"""
        else:
            domain_type = "'entry'"
        return domain_type

    def _where(self, date_to, date_from=False, form_id=False, date_range_fm_id=False):
        if not date_range_fm_id:
            date_range = f""" AND date <= {date_to})"""
        elif date_range_fm_id:
            date_to = date_range_fm_id.start_date
            date_from = date_range_fm_id.date_end
            date_range = f""" AND (date >= {date_from} AND date <= {date_to})"""
        elif date_from:
            date_range = f""" AND (date >= {date_from} AND date <= {date_to})"""
        else:
            date_range = f""" AND date <= {date_to})"""
        company_id = self.env.user.company_id.id
        query = f""" company_id = {company_id}%s """ % date_range
        return query

    def _group_by(self, date_to, date_from=False, form_id=False, date_range_fm_id=False):
        if not date_range_fm_id:
            date_range = ""
        else:
            date_range = ", date_range_fm_id "
        return f"""
        company_id, form_id{date_range}
        """

    def _from(self, form_id=False):
        return self._table

    def _with(self, form_id=False):
        return ' account_move_tags AS '

    def _with_select(self, date_to, date_from=False, form_id=False, date_range_fm_id=False):
        domain_type = self._select_domain_type(form_id=form_id)
        if date_range_fm_id:
            date_from = date_range_fm_id.date_start
            date_to = date_range_fm_id.date_end
        company_id = self.env.user.company_id.id
        tags = self.env['tax.forms'].browse(form_id.ids).mapped('line_tag_ids')
        tags_amount = tags.filtered(lambda r: r.applicability == 'taxes')
        tags_info = tags.filtered(lambda r: r.applicability == 'information' and r.field_name != 'company_id')
        values = ", ".join(["('%s')" % ''.join(filter(str.isdigit, x.code)) for x in tags_amount])
        name_fields = ", ".join(['"%s" float' % ''.join(filter(str.isdigit, x.code)) for x in tags_amount])
        query = f"""SELECT * FROM crosstab($$SELECT am.company_id, date AS account_move_date, aml.id, aml.move_id, {self._select_info(tags_info)}, ABS(SUM(balance))
    FROM account_move_line AS {MODELS['account_move_line']}
        LEFT JOIN account_move AS {MODELS['account_move']}
            ON {MODELS['account_move']}.id = {MODELS['account_move_line']}.move_id
        LEFT JOIN res_partner AS {MODELS['res_partner']}
            ON {MODELS['account_move_line']}.partner_id = {MODELS['res_partner']}.id
        FULL JOIN account_account_tag_account_move_line_rel as {MODELS['account_account_tag_account_move_line_rel']}
            ON {MODELS['account_move_line']}.id = {MODELS['account_account_tag_account_move_line_rel']}.account_move_line_id
        LEFT JOIN account_account_tag AS {MODELS['account_account_tag']}
            ON {MODELS['account_account_tag_account_move_line_rel']}.account_account_tag_id = {MODELS['account_account_tag']}.id
        WHERE company_id = {company_id}
            {'AND am.date >= ' + date_from + " " if date_from else ""}
            {'AND am.date <= ' + date_to + " " if date_to else ""}
            {MODELS['account_move']}.move_type = {domain_type}
        ORDER BY 1,2$$, $$VALUES {values}$$, company_id int, id int, move_id int, {self._select_info(tags_info, mode=1)}, {name_fields}) AS t"""
        return query

    def _query(self, date_to, date_from=False, form_id=False, date_range_fm_id=False):
        with_ = self._with(form_id)
        return f"""
            {"WITH" + with_ + "(" if with_ else ""}
            {self._with_select(date_to, date_from=date_from, form_id=form_id, date_range_fm_id=date_range_fm_id) if with_ else ""}
            {")" if with_ else ""}
            SELECT {self._select(date_to, date_from=date_from, form_id=form_id, date_range_fm_id=date_range_fm_id)}
            FROM {self._from(form_id=form_id)}
            WHERE {self._where(date_to, date_from=date_from, form_id=form_id, date_range_fm_id=date_range_fm_id)}
            GROUP BY {self._group_by(date_to, date_from=date_from, form_id=form_id, date_range_fm_id=date_range_fm_id)}
        """

    @property
    def _table_query(self):
        return self._query(fields.Date.today())
