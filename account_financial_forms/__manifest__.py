# Copyright 2023 Rosen Vladimirov
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    'name': 'Account Financial Forms',
    'summary': """
        Account financial report base on tax administration forms for audit.
        Added new applicable tag - information.
        The reports base on forms use tags for all data extracting.""",
    'version': '16.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov,Odoo Community Association (OCA)',
    'website': 'https://github.com/oca/account-financial-reporting',
    'depends': [
        'base',
        'account',
        'date_range_account',
        'account_account_tag_code',
        'account_usability',
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizards/tax_form_report_wizard_view.xml',
        'views/account_forms.xml',
        'views/account_account_tag_views.xml',
        'views/menu_items_account_forms.xml'
    ],
    'demo': [
    ],
}
