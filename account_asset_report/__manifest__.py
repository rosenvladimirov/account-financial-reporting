# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Account Asset Report',
    'summary': """
        Account asset reports""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/account-financial-reporting',
    'depends': [
        'account_financial_report',
        'account_asset_management',
        'l10n_bg_extend',
    ],
    'data': [
        'report/template/account_asset_report_template.xml',
        'report/template/account_acc_asset_report_template.xml',
        'report/reports.xml',
        'views/account_asset.xml',
        'views/report_account_asset.xml',
        'views/report_template.xml',
        'wizard/account_asset_wizard_view.xml',
        'views/menuitems.xml',
    ],
    'demo': [
    ],
}
