from odoo import models, fields
from odoo.exceptions import UserError


class LaboraxTestResultValidation(models.Model):
    _inherit = 'laborax.test.result'

    director_id = fields.Many2one('res.users', string='Section Manager / Validator', readonly=True, tracking=True)
    validation_date = fields.Datetime(string='Validation Date', readonly=True, tracking=True)
    manager_notes = fields.Text(string='Section Manager Notes', tracking=True)

    def action_medical_validate(self):
        for rec in self:
            if rec.state != 'to_review':
                raise UserError("Only results sent to Medical Validation can be validated.")
            if not rec.result_value or not str(rec.result_value).strip():
                raise UserError("Please verify/enter the result value before validating.")
            rec.write({
                'state': 'validated',
                'director_id': self.env.user.id,
                'validation_date': fields.Datetime.now(),
                'return_reason': False,
            })
            all_results = self.search([('request_id', '=', rec.request_id.id)])
            if all_results and all(r.state == 'validated' for r in all_results):
                rec.request_id.state = 'validated'

    def action_return_to_technician(self):
        for rec in self:
            if rec.state != 'to_review':
                raise UserError("Only results pending validation can be returned for correction.")
            if not rec.return_reason or not str(rec.return_reason).strip():
                raise UserError("Please specify what needs to be corrected before returning to the technician.")
            rec.state = 'returned'
            if rec.request_id and rec.request_id.state == 'review':
                rec.request_id.state = 'testing'


class LaboraxRequestFinalReport(models.Model):
    _inherit = 'laborax.request'

    result_ids = fields.One2many('laborax.test.result', 'request_id', string='Laboratory Results')
    final_report_issued = fields.Boolean(string='Final Report Printed', readonly=True, tracking=True)
    final_report_date = fields.Datetime(string='Final Report Print Date', readonly=True, tracking=True)

    def action_print_final_report(self):
        self.ensure_one()
        if not self.result_ids or any(r.state != 'validated' for r in self.result_ids):
            raise UserError("All test results for this request must be validated before printing the final report.")
        self.write({
            'final_report_issued': True,
            'final_report_date': fields.Datetime.now(),
            'state': 'validated',
        })
        return self.env.ref('laborax_laboratory_director.action_report_laborax_final').report_action(self)

    def action_send_report_to_reception(self):
        for rec in self:
            if not rec.final_report_issued:
                raise UserError("Please print the final report first before sending it to Reception.")
            rec.write({
                'report_received_from_lab': True,
                'state': 'validated',
            })
