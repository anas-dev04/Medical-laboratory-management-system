from odoo import api, fields, models
from odoo.exceptions import UserError


class LaboraxStockMovementAccountant(models.Model):
    _inherit = 'laborax.stock.movement'

    actual_paid_amount = fields.Float(
        string='Actual Paid Amount',
        help='Final amount confirmed by accountant when order arrives.',
    )
    payment_method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('bank', 'Bank Transfer'),
            ('check', 'Check'),
            ('budget', 'Annual Budget'),
        ],
        string='Payment Method',
        default='bank',
    )
    payment_ref = fields.Char(string='Payment Reference')
    payment_date = fields.Date(string='Payment Date')
    settlement_notes = fields.Text(string='Settlement / Delivery Notes')
    expense_entry_id = fields.Many2one(
        'laborax.expense.entry',
        string='Expense Ledger Entry',
        readonly=True,
        copy=False,
    )
    sent_to_history = fields.Boolean(
        string='Sent to History',
        default=False,
        copy=False,
        index=True,
    )

    def _get_settlement_amount(self):
        self.ensure_one()
        if self.actual_paid_amount and self.actual_paid_amount > 0:
            return self.actual_paid_amount
        return getattr(self, 'estimated_cost', 0.0) or 0.0

    def action_confirm_final_payment(self):
        today = fields.Date.context_today(self)
        Expense = self.env['laborax.expense.entry']
        for order in self:
            amount = order._get_settlement_amount()
            if amount <= 0:
                raise UserError(
                    f"Please enter an Actual Paid Amount > 0 for {order.display_name} before confirming final payment."
                )
            est = getattr(order, 'estimated_cost', 0.0) or 0.0
            pay_date = order.payment_date or today
            vals = {
                'actual_paid_amount': amount,
                'payment_date': pay_date,
            }
            if 'accountant_status' in order._fields:
                vals['accountant_status'] = 'paid_ordered'
            order.write(vals)

            entry = Expense.record_expense(
                name=f"Stock Order - {order.display_name}",
                source_type='stock',
                amount=amount,
                expense_date=pay_date,
                source_record=order,
                estimated_amount=est,
                payment_method=order.payment_method or 'bank',
                payment_ref=order.payment_ref,
                notes=order.settlement_notes,
            )
            if entry:
                order.expense_entry_id = entry.id

        return self.env.ref('laborax_accountant.action_report_stock_settlement').report_action(self)

    def action_confirm_stock_to_history(self):
        today = fields.Date.context_today(self)
        Expense = self.env['laborax.expense.entry']
        for order in self:
            amount = order._get_settlement_amount()
            if amount <= 0:
                raise UserError(
                    f"No valid amount found for {order.display_name}."
                )
            est = getattr(order, 'estimated_cost', 0.0) or 0.0
            pay_date = order.payment_date or today
            vals = {
                'actual_paid_amount': amount,
                'payment_date': pay_date,
                'sent_to_history': True,
            }
            if 'accountant_status' in order._fields:
                vals['accountant_status'] = 'paid_ordered'
            order.write(vals)

            entry = Expense.record_expense(
                name=f"Stock Order - {order.display_name}",
                source_type='stock',
                amount=amount,
                expense_date=pay_date,
                source_record=order,
                estimated_amount=est,
                payment_method=order.payment_method or 'bank',
                payment_ref=order.payment_ref,
                notes=order.settlement_notes or 'Confirmed after stock manager verification.',
            )
            if entry:
                order.expense_entry_id = entry.id

        return {
            'type': 'ir.actions.act_window',
            'name': 'Accountant History',
            'res_model': 'laborax.expense.entry',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_print_stock_receipt(self):
        return self.env.ref('laborax_accountant.action_report_stock_settlement').report_action(self)


class LaboraxMaintenanceLogAccountant(models.Model):
    _inherit = 'laborax.maintenance.log'

    actual_paid_amount = fields.Float(
        string='Confirmed Payment Amount',
        help='Final amount verified by accountant after maintenance.',
    )
    payment_method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('bank', 'Bank Transfer'),
            ('check', 'Check'),
            ('budget', 'Annual Budget'),
        ],
        string='Payment Method',
        default='budget',
    )
    payment_ref = fields.Char(string='Payment / Receipt Reference')
    payment_date = fields.Date(string='Settlement Date')
    settlement_notes = fields.Text(string='Accountant / Technician Notes')
    expense_entry_id = fields.Many2one(
        'laborax.expense.entry',
        string='Expense Ledger Entry',
        readonly=True,
        copy=False,
    )
    sent_to_history = fields.Boolean(
        string='Sent to History',
        default=False,
        copy=False,
        index=True,
    )

    def _get_maintenance_amount(self):
        self.ensure_one()
        if self.actual_paid_amount and self.actual_paid_amount > 0:
            return self.actual_paid_amount
        return getattr(self, 'cost', 0.0) or 0.0

    def action_pay_maintenance_cost(self):
        today = fields.Date.context_today(self)
        Expense = self.env['laborax.expense.entry']
        for rec in self:
            amount = rec._get_maintenance_amount()
            if amount <= 0:
                raise UserError(
                    f"Please set a valid cost > 0 for maintenance #{rec.id} before paying."
                )
            est = getattr(rec, 'cost', 0.0) or 0.0
            pay_date = rec.payment_date or today
            vals = {
                'actual_paid_amount': amount,
                'payment_date': pay_date,
            }
            if 'payment_status' in rec._fields:
                vals['payment_status'] = 'paid'
            rec.write(vals)

            eq_name = rec.equipment_id.display_name if getattr(rec, 'equipment_id', False) else f"Log #{rec.id}"
            entry = Expense.record_expense(
                name=f"Maintenance - {eq_name} (#{rec.id})",
                source_type='maintenance',
                amount=amount,
                expense_date=pay_date,
                source_record=rec,
                estimated_amount=est,
                payment_method=rec.payment_method or 'budget',
                payment_ref=rec.payment_ref,
                notes=rec.settlement_notes,
            )
            if entry:
                rec.expense_entry_id = entry.id

        return True

    def action_confirm_maintenance_to_history(self):
        today = fields.Date.context_today(self)
        Expense = self.env['laborax.expense.entry']
        for rec in self:
            amount = rec._get_maintenance_amount()
            if amount <= 0:
                raise UserError(
                    f"Please set a valid cost > 0 for maintenance #{rec.id}."
                )
            est = getattr(rec, 'cost', 0.0) or 0.0
            pay_date = rec.payment_date or today
            vals = {
                'actual_paid_amount': amount,
                'payment_date': pay_date,
                'sent_to_history': True,
            }
            if 'payment_status' in rec._fields:
                vals['payment_status'] = 'paid'
            rec.write(vals)

            eq_name = rec.equipment_id.display_name if getattr(rec, 'equipment_id', False) else f"Log #{rec.id}"
            entry = Expense.record_expense(
                name=f"Maintenance - {eq_name} (#{rec.id})",
                source_type='maintenance',
                amount=amount,
                expense_date=pay_date,
                source_record=rec,
                estimated_amount=est,
                payment_method=rec.payment_method or 'budget',
                payment_ref=rec.payment_ref,
                notes=rec.settlement_notes or 'Maintenance paid and confirmed to history.',
            )
            if entry:
                rec.expense_entry_id = entry.id

        return {
            'type': 'ir.actions.act_window',
            'name': 'Accountant History',
            'res_model': 'laborax.expense.entry',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_print_maintenance_receipt(self):
        return self.env.ref('laborax_accountant.action_report_maintenance_receipt').report_action(self)