from datetime import date
from odoo import models, fields, api
from odoo.exceptions import UserError


class LaboraxLabBudget(models.Model):
    _name = 'laborax.lab.budget'
    _description = 'Annual Laboratory Budget & Expenses'
    _order = 'fiscal_year desc, id desc'

    name = fields.Char(string='Budget Title', required=True, default='Annual Laboratory Budget')
    fiscal_year = fields.Integer(string='Year', required=True, default=lambda self: date.today().year)
    annual_budget = fields.Float(string='Annual Budget', required=True, default=100000.0)

    daily_revenue = fields.Float(string='Today Revenue', compute='_compute_financial_summary')
    monthly_revenue = fields.Float(string='This Month Revenue', compute='_compute_financial_summary')
    yearly_revenue = fields.Float(string='This Year Revenue', compute='_compute_financial_summary')

    daily_tests_count = fields.Integer(string='Tests Today', compute='_compute_financial_summary')
    monthly_tests_count = fields.Integer(string='Tests This Month', compute='_compute_financial_summary')
    yearly_tests_count = fields.Integer(string='Tests This Year', compute='_compute_financial_summary')

    stock_spent = fields.Float(string='Stock Orders Paid', compute='_compute_financial_summary')
    maintenance_spent = fields.Float(string='Maintenance Paid', compute='_compute_financial_summary')
    total_spent = fields.Float(string='Total Spent (Stock + Maintenance)', compute='_compute_financial_summary')
    remaining_annual_budget = fields.Float(string='Remaining Annual Budget', compute='_compute_financial_summary')

    @api.depends('fiscal_year', 'annual_budget')
    def _compute_financial_summary(self):
        today = date.today()
        requests = self.env['laborax.request'].search([('state', '!=', 'cancelled')])

        day_rev = 0.0
        month_rev = 0.0
        year_rev = 0.0
        day_tests = 0
        month_tests = 0
        year_tests = 0

        for req in requests:
            r_date = fields.Datetime.context_timestamp(self, req.request_date).date() if req.request_date else today
            line_count = len(req.line_ids) or len(req.selected_test_ids)
            paid_or_total = req.amount_paid if req.amount_paid > 0 else req.total_amount

            if r_date.year == today.year:
                year_rev += paid_or_total
                year_tests += line_count
                if r_date.month == today.month:
                    month_rev += paid_or_total
                    month_tests += line_count
                    if r_date == today:
                        day_rev += paid_or_total
                        day_tests += line_count

        stock_orders = self.env['laborax.stock.movement'].search([
            ('movement_type', '=', 'in'),
            ('accountant_status', 'in', ['reserved_by_accountant', 'paid_by_accountant']),
        ])
        stock_cost = sum(stock_orders.mapped('estimated_total_cost'))

        maint_bills = self.env['laborax.maintenance.log'].search([])
        maint_cost = sum(maint_bills.mapped('cost'))

        for rec in self:
            rec.daily_revenue = day_rev
            rec.monthly_revenue = month_rev
            rec.yearly_revenue = year_rev
            rec.daily_tests_count = day_tests
            rec.monthly_tests_count = month_tests
            rec.yearly_tests_count = year_tests
            rec.stock_spent = stock_cost
            rec.maintenance_spent = maint_cost
            rec.total_spent = stock_cost + maint_cost
            rec.remaining_annual_budget = (rec.annual_budget or 0.0) - rec.total_spent


class LaboraxInvoice(models.Model):
    _name = 'laborax.invoice'
    _description = 'Laboratory Patient Invoice'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'invoice_date desc, id desc'

    name = fields.Char(string='Invoice Number', readonly=True, copy=False, default='New')
    request_id = fields.Many2one('laborax.request', string='Lab Request', required=True, tracking=True)
    patient_id = fields.Many2one(related='request_id.patient_id', string='Patient', store=True, readonly=True)
    tests_count = fields.Integer(string='Number of Tests', compute='_compute_tests_count', store=True)
    invoice_date = fields.Date(string='Invoice Date', default=fields.Date.context_today, required=True, tracking=True)
    amount_total = fields.Float(related='request_id.total_amount', string='Total Amount', store=True, readonly=True)
    payment_ids = fields.One2many('laborax.payment', 'invoice_id', string='Payments')
    amount_paid = fields.Float(string='Paid by Patient', compute='_compute_amounts', store=True)
    amount_residual = fields.Float(string='Remaining Balance', compute='_compute_amounts', store=True)
    payment_state = fields.Selection([
        ('unpaid', 'Unpaid'),
        ('partial', 'Partially Paid'),
        ('paid', 'Paid'),
    ], string='Payment Status', compute='_compute_amounts', store=True, tracking=True)

    @api.depends('request_id.line_ids', 'request_id.selected_test_ids')
    def _compute_tests_count(self):
        for rec in self:
            rec.tests_count = len(rec.request_id.line_ids) or len(rec.request_id.selected_test_ids)

    @api.depends('amount_total', 'payment_ids.amount')
    def _compute_amounts(self):
        for rec in self:
            paid = sum(rec.payment_ids.mapped('amount'))
            rec.amount_paid = paid
            rec.amount_residual = max(rec.amount_total - paid, 0.0)
            if paid <= 0:
                rec.payment_state = 'unpaid'
            elif paid < rec.amount_total:
                rec.payment_state = 'partial'
            else:
                rec.payment_state = 'paid'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('laborax.invoice') or 'INV-00001'
        return super().create(vals_list)


class LaboraxPayment(models.Model):
    _name = 'laborax.payment'
    _description = 'Invoice Payment'
    _order = 'payment_date desc, id desc'

    invoice_id = fields.Many2one('laborax.invoice', string='Invoice', required=True, ondelete='cascade')
    payment_date = fields.Datetime(string='Payment Date', default=fields.Datetime.now, required=True)
    amount = fields.Float(string='Amount Paid', required=True)
    payment_method = fields.Selection([
        ('cash', 'Cash'),
        ('card', 'Bank Card'),
        ('transfer', 'Bank Transfer'),
        ('check', 'Check'),
    ], string='Payment Method', default='cash', required=True)
    reference = fields.Char(string='Payment Reference')

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if rec.amount <= 0:
                raise UserError("Payment amount must be greater than zero.")


class LaboraxStockMovementAccountant(models.Model):
    _inherit = 'laborax.stock.movement'

    def action_reserve_stock_order(self):
        for rec in self:
            if rec.movement_type != 'in':
                continue
            rec.write({
                'accountant_status': 'reserved_by_accountant',
                'state': 'awaiting_receipt',
            })

    def action_pay_and_approve_stock_order(self):
        for rec in self:
            if rec.movement_type != 'in':
                continue
            rec.write({
                'accountant_status': 'paid_by_accountant',
                'state': 'awaiting_receipt',
            })


class LaboraxMaintenanceLogAccountant(models.Model):
    _inherit = 'laborax.maintenance.log'

    payment_status = fields.Selection([
        ('pending', 'Pending Payment'),
        ('paid', 'Paid from Annual Budget'),
    ], string='Accountant Payment Status', default='pending', tracking=True)
    paid_date = fields.Date(string='Payment Date', readonly=True)

    def action_pay_maintenance_cost(self):
        for rec in self:
            if rec.cost <= 0:
                raise UserError("Please enter the maintenance cost amount before paying.")
            rec.write({
                'payment_status': 'paid',
                'paid_date': date.today(),
            })
        self.env['laborax.expense.entry'].record_expense(
            name=f"Maintenance - {rec.equipment_id.display_name} (#{rec.id})",
            source_type='maintenance',
            amount=rec.cost,
            expense_date=getattr(rec, 'payment_date', False) or rec.intervention_date,
            source_record=rec,
        )

