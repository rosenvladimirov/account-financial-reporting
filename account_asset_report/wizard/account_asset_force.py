# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.tools import float_compare


class AccountAssetForceRemove(models.TransientModel):
    _inherit = "account.asset.force.remove"

    @api.multi
    def add_force(self):
        for record in self:
            for asset_id in record.asset_ids:
                report_ids = self.env['report_account_acc_asset_detail'].search([('asset_id', '=', asset_id.id)])
                if report_ids:
                    report_ids.unlink()
                report_ids = self.env['report_account_asset_bg_detail'].search([('asset_id', '=', asset_id.id)])
                if report_ids:
                    report_ids.unlink()

        super(AccountAssetForceRemove, self).add_force()
