from odoo import models, fields, api
from odoo.exceptions import UserError


class LaboraxSample(models.Model):
    _name = 'laborax.sample'
    _description = 'Laboratory Sample & Suitability Check'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'collection_date desc, id desc'

    name = fields.Char(string='Sample ID', readonly=True, copy=False, default='New')
    request_id = fields.Many2one(
        'laborax.request',
        string='Lab Request from Reception',
        required=True,
        domain=[('state', 'in', ['confirmed', 'sampling', 'sample_issue_reception'])],
        tracking=True,
    )
    patient_id = fields.Many2one(related='request_id.patient_id', string='Patient', store=True, readonly=True)
    patient_cin = fields.Char(related='request_id.patient_cin', string='CIN', readonly=True)
    requested_test_ids = fields.Many2many(
        'laborax.test.catalog',
        relation='laborax_sample_requested_test_rel',
        column1='sample_id',
        column2='test_id',
        string='Requested Tests',
        compute='_compute_requested_test_ids',
        readonly=True,
    )

    @api.depends('request_id.requested_test_ids', 'request_id.selected_test_ids', 'request_id.line_ids.test_id')
    def _compute_requested_test_ids(self):
        for rec in self:
            req = rec.request_id
            tests = (req.requested_test_ids | req.selected_test_ids | req.line_ids.mapped('test_id')) if req else self.env['laborax.test.catalog']
            rec.requested_test_ids = [(6, 0, tests.ids)]

    sample_type = fields.Selection([
        ('blood', 'Blood'),
        ('urine', 'Urine'),
        ('stool', 'Stool'),
        ('swab', 'Swab'),
        ('tissue', 'Tissue'),
        ('other', 'Other'),
    ], string='Sample Type', required=True, default='blood', tracking=True)

    collection_date = fields.Datetime(string='Collection Date & Time', default=fields.Datetime.now, required=True, tracking=True)
    collected_by_id = fields.Many2one('res.users', string='Sample Collector', default=lambda self: self.env.user, readonly=True)

    suitability_check_result = fields.Selection([
        ('pending', 'Pending Suitability Check'),
        ('valid', 'Valid / Suitable for Lab Testing'),
        ('invalid', 'Not Suitable / Return to Reception'),
    ], string='Sample Suitability Result', default='pending', tracking=True)
    suitability_notes = fields.Text(string='Suitability / Return Notes', tracking=True)

    state = fields.Selection([
        ('collected', 'Sample Collected'),
        ('checked', 'Suitability Checked'),
        ('sent_to_lab', 'Sent to Lab Testing'),
        ('returned_reception', 'Returned to Reception'),
    ], string='Sample Status', default='collected', tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('laborax.sample') or 'SMP-00001'
        records = super().create(vals_list)
        for rec in records:
            if rec.request_id and rec.request_id.state in ('confirmed', 'sample_issue_reception'):
                rec.request_id.state = 'sampling'
        return records

    def action_record_suitability(self):
        for rec in self:
            if rec.suitability_check_result == 'pending':
                raise UserError("Please choose whether the sample is Valid or Not Suitable.")
            rec.state = 'checked'

    def action_send_to_lab_testing(self):
        for rec in self:
            if rec.suitability_check_result != 'valid':
                raise UserError("Sample must be marked as 'Valid / Suitable for Lab Testing' before sending to Lab Testing.")
            rec.state = 'sent_to_lab'
            if rec.request_id:
                rec.request_id.state = 'testing'

    def action_return_to_reception(self):
        for rec in self:
            if not rec.suitability_notes or not str(rec.suitability_notes).strip():
                raise UserError("Please write why the sample is not suitable so Reception can call the patient back.")
            rec.write({
                'suitability_check_result': 'invalid',
                'state': 'returned_reception',
            })
            if rec.request_id:
                rec.request_id.write({
                    'state': 'sample_issue_reception',
                    'reception_notes': (
                        f"Sample {rec.name} not suitable: {rec.suitability_notes}"
                        + (f" | {rec.request_id.reception_notes}" if rec.request_id.reception_notes else "")
                    ),
                })

    def action_print_label(self):
        self.ensure_one()
        return self.env.ref('laborax_sample_collection.action_report_sample_label').report_action(self)
