from odoo import api, fields, models


class LaboraxExpenseEntry(models.Model):
    _name = 'laborax.expense.entry'
    _description = 'Laboratory Expense Entry'
    _order = 'expense_date desc, id desc'

    name = fields.Char(required=True, index=True)
    source_type = fields.Selection(
        [
            ('maintenance', 'Equipment Maintenance'),
            ('stock', 'Stock Order'),
            ('other', 'Other Expense'),
        ],
        required=True,
        default='other',
        index=True,
    )
    res_model = fields.Char(index=True)
    res_id = fields.Integer(index=True)

    estimated_amount = fields.Float(default=0.0)
    amount = fields.Float(string='Actual Amount', required=True, default=0.0)
    variance_amount = fields.Float(
        string='Variance (Actual - Est.)',
        compute='_compute_variance',
        store=True,
    )

    payment_method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('bank', 'Bank Transfer'),
            ('check', 'Check'),
            ('budget', 'Annual Budget'),
        ],
        default='bank',
    )
    payment_ref = fields.Char(string='Payment Reference')
    expense_date = fields.Date(
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('posted', 'Posted'),
            ('cancelled', 'Cancelled'),
        ],
        default='posted',
        required=True,
        index=True,
    )
    notes = fields.Text()

    _sql_constraints = [
        (
            'source_unique',
            'unique(res_model, res_id)',
            'Expense already recorded for this document.',
        ),
    ]

    @api.depends('amount', 'estimated_amount')
    def _compute_variance(self):
        for rec in self:
            rec.variance_amount = (rec.amount or 0.0) - (rec.estimated_amount or 0.0)

    def action_cancel_expense(self):
        for rec in self:
            rec.state = 'cancelled'

    @api.model
    def record_expense(
        self,
        name,
        source_type,
        amount,
        expense_date=None,
        source_record=None,
        estimated_amount=0.0,
        payment_method='bank',
        payment_ref=False,
        notes=False,
    ):
        if amount is None or amount <= 0:
            return False
        exp_date = expense_date or fields.Date.context_today(self)
        res_model = source_record._name if source_record else False
        res_id = source_record.id if source_record else 0

        existing = False
        if res_model and res_id:
            existing = self.sudo().search(
                [('res_model', '=', res_model), ('res_id', '=', res_id)],
                limit=1,
            )

        vals = {
            'name': name,
            'source_type': source_type,
            'res_model': res_model,
            'res_id': res_id,
            'estimated_amount': estimated_amount or 0.0,
            'amount': amount,
            'payment_method': payment_method or 'bank',
            'payment_ref': payment_ref or False,
            'expense_date': exp_date,
            'state': 'posted',
            'notes': notes or False,
        }
        if existing:
            existing.write(vals)
            return existing
        return self.sudo().create(vals)