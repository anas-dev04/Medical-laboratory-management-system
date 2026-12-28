from odoo import fields, models


class LaboraxInvoiceQueueHelper(models.Model):
    _inherit = 'laborax.invoice'

    archived_to_history = fields.Boolean(
        string='Archived in History',
        default=False,
        copy=False,
        index=True,
    )

    def action_archive_to_history(self):
        self.write({'archived_to_history': True})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accountant History',
            'res_model': 'laborax.expense.entry',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_print_invoice(self):
        report = self.env.ref('laborax_accountant.action_report_patient_invoice', raise_if_not_found=False)
        if report:
            return report.report_action(self)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Print Invoice',
                'message': 'Report XML action_report_patient_invoice not found yet.',
                'type': 'warning',
            },
        }