from odoo import models, fields, api
from odoo.exceptions import UserError


class LaboraxTestResult(models.Model):
    _name = 'laborax.test.result'
    _description = 'Laboratory Test Execution & Result Forwarding'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Result Reference', compute='_compute_name', store=True)
    request_id = fields.Many2one('laborax.request', string='Sample Request', required=True, tracking=True)
    patient_id = fields.Many2one(related='request_id.patient_id', string='Patient', store=True, readonly=True)
    sample_id = fields.Many2one(
        'laborax.sample',
        string='Sample',
        domain="[('state', '=', 'sent_to_lab'), ('request_id', '=', request_id)]",
        required=True,
        tracking=True,
    )
    test_id = fields.Many2one('laborax.test.catalog', string='Test to Perform', required=True, tracking=True)
    unit = fields.Char(related='test_id.unit', string='Unit', readonly=True)
    reference_range = fields.Char(related='test_id.reference_range', string='Reference Range', readonly=True)

    result_ready = fields.Boolean(string='Result Produced / Ready', default=False, tracking=True)
    result_value = fields.Char(string='Preliminary Result Value', tracking=True)
    return_reason = fields.Text(string='Correction Note from Validation', readonly=True)
    technician_id = fields.Many2one('res.users', string='Technician', default=lambda self: self.env.user, tracking=True)

    state = fields.Selection([
        ('draft', 'Pending Test'),
        ('to_review', 'Sent to Medical Validation'),
        ('returned', 'Returned for Correction'),
        ('validated', 'Validated'),
    ], string='Status', default='draft', tracking=True)

    @api.depends('request_id.name', 'test_id.code', 'test_id.name')
    def _compute_name(self):
        for rec in self:
            req_part = rec.request_id.name or 'REQ'
            test_part = rec.test_id.code or rec.test_id.name or 'TEST'
            rec.name = f"{req_part} - {test_part}"

    def action_submit_for_review(self):
        for rec in self:
            if rec.state not in ('draft', 'returned'):
                raise UserError("Only pending or returned results can be sent to Medical Validation.")
            if not rec.result_ready:
                raise UserError("Please mark 'Result Produced / Ready' before sending to Medical Validation.")
            rec.write({
                'state': 'to_review',
                'return_reason': False,
            })
            if rec.request_id and rec.request_id.state != 'validated':
                rec.request_id.state = 'review'

    def write(self, vals):
        for rec in self:
            if rec.state == 'validated' and any(
                k in vals for k in ['result_ready', 'result_value', 'test_id', 'sample_id', 'request_id']
            ):
                raise UserError("Cannot modify a result that has already been medically validated.")
        return super().write(vals)
