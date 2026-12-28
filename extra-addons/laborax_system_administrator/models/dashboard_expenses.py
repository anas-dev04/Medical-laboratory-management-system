from datetime import date
from odoo import api, fields, models


class LaboraxDashboardSummary(models.TransientModel):
    _inherit = 'laborax.dashboard.summary'

    today_expenses = fields.Float(compute='_compute_expense_summary')
    month_expenses = fields.Float(compute='_compute_expense_summary')
    year_expenses = fields.Float(compute='_compute_expense_summary')

    today_net = fields.Float(compute='_compute_expense_summary')
    month_net = fields.Float(compute='_compute_expense_summary')
    year_net = fields.Float(compute='_compute_expense_summary')

    @api.depends_context('uid')
    def _compute_expense_summary(self):
        today = date.today()
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)

        Expense = self.env['laborax.expense.entry'].sudo()
        exp_today = sum(
            Expense.search([
                ('state', '=', 'posted'),
                ('expense_date', '=', today),
            ]).mapped('amount')
        )
        exp_month = sum(
            Expense.search([
                ('state', '=', 'posted'),
                ('expense_date', '>=', month_start),
                ('expense_date', '<=', today),
            ]).mapped('amount')
        )
        exp_year = sum(
            Expense.search([
                ('state', '=', 'posted'),
                ('expense_date', '>=', year_start),
                ('expense_date', '<=', today),
            ]).mapped('amount')
        )

        for rec in self:
            inc_today = getattr(rec, 'daily_income', 0.0) or 0.0
            inc_month = getattr(rec, 'monthly_income', 0.0) or 0.0
            inc_year = getattr(rec, 'yearly_income', 0.0) or 0.0

            rec.today_expenses = exp_today
            rec.month_expenses = exp_month
            rec.year_expenses = exp_year

            rec.today_net = inc_today - exp_today
            rec.month_net = inc_month - exp_month
            rec.year_net = inc_year - exp_year