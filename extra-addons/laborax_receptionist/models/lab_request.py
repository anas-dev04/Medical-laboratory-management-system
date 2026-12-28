from odoo import models, fields, api
from odoo.exceptions import UserError


class LaboraxRequest(models.Model):
    _name = 'laborax.request'
    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True, copy=False)
    _description = 'Laboratory Test Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'request_date desc, id desc'

    name = fields.Char(string='Request Number', readonly=True, copy=False, default='New')
    patient_id = fields.Many2one('laborax.patient', string='Patient', required=True, tracking=True)
    patient_cin = fields.Char(related='patient_id.national_id', string='CIN', readonly=True)
    patient_gender = fields.Selection(related='patient_id.gender', string='Gender', readonly=True)
    patient_phone = fields.Char(related='patient_id.phone', string='Phone', readonly=True)

    request_date = fields.Datetime(string='Request Date', default=fields.Datetime.now, required=True, tracking=True)
    selected_test_ids = fields.Many2many(
        'laborax.test.catalog',
        string='Tests Selection (Multi-Select)',
        help='Select one or more tests for this patient request.',
    )
    line_ids = fields.One2many('laborax.request.line', 'request_id', string='Requested Tests', copy=True)

    total_amount = fields.Float(string='Total Amount', compute='_compute_amounts', store=True)
    amount_paid = fields.Float(string='Amount Paid', default=0.0, tracking=True)
    remaining_balance = fields.Float(string='Remaining Balance', compute='_compute_amounts', store=True)

    reception_notes = fields.Text(string='Reception / Handover Notes')
    report_received_from_lab = fields.Boolean(string='Report Received from Validation', default=False, tracking=True)
    is_archived = fields.Boolean(string='Archived (Completed)', default=False, tracking=True)

    current_stage_label = fields.Char(
        string='Workflow Stage',
        compute='_compute_stage_label',
        store=True,
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Sent to Sample Collection'),
        ('sampling', 'Sample Collection'),
        ('sample_issue_reception', 'Returned to Reception (Sample Issue)'),
        ('testing', 'Laboratory Testing'),
        ('review', 'Medical Validation'),
        ('validated', 'Report Ready'),
        ('completed', 'Completed (History)'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    @api.depends('state', 'is_archived')
    def _compute_stage_label(self):
        labels = dict(self._fields['state'].selection)
        for rec in self:
            base = labels.get(rec.state, rec.state)
            rec.current_stage_label = f"{base} (Archived)" if rec.is_archived else base

    @api.onchange('selected_test_ids')
    def _onchange_selected_test_ids(self):
        for rec in self:
            existing_by_test = {line.test_id.id: line for line in rec.line_ids if line.test_id}
            new_lines = []
            for test in rec.selected_test_ids:
                if test.id in existing_by_test:
                    new_lines.append((1, existing_by_test[test.id].id, {'price': test.price}))
                else:
                    new_lines.append((0, 0, {
                        'test_id': test.id,
                        'price': test.price,
                    }))
            for test_id, line in existing_by_test.items():
                if test_id not in rec.selected_test_ids.ids:
                    new_lines.append((2, line.id, 0))
            rec.line_ids = new_lines

    @api.depends('line_ids.price', 'amount_paid')
    def _compute_amounts(self):
        for rec in self:
            total = sum(rec.line_ids.mapped('price'))
            paid = max(rec.amount_paid or 0.0, 0.0)
            rec.total_amount = total
            rec.remaining_balance = max(total - paid, 0.0)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('laborax.request') or 'REQ-00001'
        return super().create(vals_list)

    def action_confirm(self):
        for rec in self:
            if not rec.patient_id:
                raise UserError("Please select a patient first.")
            if not rec.line_ids and rec.selected_test_ids:
                rec.line_ids = [(0, 0, {'test_id': t.id, 'price': t.price}) for t in rec.selected_test_ids]
            if not rec.line_ids:
                raise UserError("Please select at least one test before confirming the request.")
            rec.write({
                'state': 'confirmed',
                'is_archived': False,
            })

    def action_print_receipt(self):
        self.ensure_one()
        return self.env.ref('laborax_receptionist.action_report_laborax_receipt').report_action(self)

    def action_complete_and_archive(self):
        for rec in self:
            if rec.remaining_balance > 0:
                raise UserError(
                    f"Patient still has a remaining balance of {rec.remaining_balance:.2f}. "
                    "Please collect the remaining payment before completing and archiving the request."
                )
            rec.write({
                'state': 'completed',
                'is_archived': True,
            })

    def action_cancel(self):
        for rec in self:
            if rec.state in ('validated', 'completed'):
                raise UserError("Cannot cancel a completed or validated request.")
            rec.state = 'cancelled'



    requested_test_ids = fields.Many2many(
        'laborax.test.catalog',
        relation='laborax_request_requested_test_rel',
        column1='request_id',
        column2='test_id',
        string='Requested Tests',
        compute='_compute_requested_tests_and_samples',
        store=True,
    )
    sample_type_summary = fields.Char(
        string='Sample Type',
        compute='_compute_requested_tests_and_samples',
        store=True,
    )

    @api.depends('line_ids.test_id', 'line_ids.sample_type', 'selected_test_ids')
    def _compute_requested_tests_and_samples(self):
        for rec in self:
            tests = rec.line_ids.mapped('test_id') | rec.selected_test_ids
            rec.requested_test_ids = [(6, 0, tests.ids)]
            labels = []
            for s in rec.line_ids.mapped('sample_type'):
                if s:
                    lbl = s.replace('_', ' ').title()
                    if lbl not in labels:
                        labels.append(lbl)
            rec.sample_type_summary = ', '.join(labels) if labels else ''


class LaboraxRequestLine(models.Model):
    _name = 'laborax.request.line'
    _description = 'Requested Test Line'

    request_id = fields.Many2one('laborax.request', string='Lab Request', required=True, ondelete='cascade')
    test_id = fields.Many2one('laborax.test.catalog', string='Test', required=True)
    sample_type = fields.Selection(related='test_id.sample_type', string='Sample Type', store=True, readonly=True)
    required_samples_count = fields.Integer(
        related='test_id.required_samples_count',
        string='Required Samples',
        store=True,
        readonly=True,
    )
    price = fields.Float(string='Price', compute='_compute_price', store=True, readonly=False)

    @api.depends('test_id')
    def _compute_price(self):
        for line in self:
            line.price = line.test_id.price if line.test_id else 0.0
