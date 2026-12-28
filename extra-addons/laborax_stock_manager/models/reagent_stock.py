from datetime import date
from odoo import models, fields, api
from odoo.exceptions import UserError


class LaboraxReagent(models.Model):
    _name = 'laborax.reagent'
    product_id = fields.Many2one('product.product', string='Inventory Product', ondelete='set null')
    _description = 'Stock Item (Reagent or Consumable)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name, code'

    name = fields.Char(string='Item Name', required=True, tracking=True)
    code = fields.Char(string='Item Code', required=True, tracking=True)
    item_type = fields.Selection([
        ('reagent', 'Reagent'),
        ('consumable', 'Consumable'),
    ], string='Type', default='reagent', required=True, tracking=True)
    expiry_date = fields.Date(string='Expiry Date', tracking=True)
    is_expired_by_user = fields.Boolean(
        string='Marked Expired by User',
        default=False,
        tracking=True,
        help='For reagents, expiry is flagged only when the user marks it as no longer usable.',
    )
    min_qty = fields.Float(string='Minimum Stock', default=10.0, required=True, tracking=True)
    current_qty = fields.Float(string='Available Quantity', compute='_compute_qty', store=True)

    stock_status = fields.Selection(
        [
            ("ok", "Available"),
            ("warning", "Low Stock"),
            ("critical", "Critical"),
        ],
        string="Status",
        compute="_compute_stock_status",
        store=False,
    )

    @api.depends("current_qty", "min_qty")
    def _compute_stock_status(self):
        for rec in self:
            min_val = rec.min_qty or 0.0
            cur_val = rec.current_qty or 0.0
            if cur_val <= min_val:
                rec.stock_status = "critical"
            elif cur_val < min_val * 1.5:
                rec.stock_status = "warning"
            else:
                rec.stock_status = "ok"

    line_ids = fields.One2many('laborax.stock.movement.line', 'item_id', string='Movement Lines')

    @api.onchange('item_type')
    def _onchange_item_type(self):
        for rec in self:
            if rec.item_type == 'reagent':
                rec.expiry_date = False
                rec.is_expired_by_user = False

    @api.depends(
        'line_ids.qty_requested',
        'line_ids.qty_received',
        'line_ids.movement_id.movement_type',
        'line_ids.movement_id.state',
        'line_ids.movement_id.reception_verified',
    )
    def _compute_qty(self):
        for rec in self:
            total = 0.0
            for line in rec.line_ids:
                mov = line.movement_id
                if not mov or mov.state == 'draft':
                    continue
                if mov.movement_type == 'out' and mov.state == 'done':
                    total -= line.qty_requested
                elif mov.movement_type == 'in' and mov.reception_verified:
                    qty_in = line.qty_received if line.qty_received > 0 else line.qty_requested
                    total += qty_in
            rec.current_qty = total


class LaboraxStockMovement(models.Model):
    _name = 'laborax.stock.movement'
    _description = 'Stock In / Stock Out Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'movement_date desc, id desc'

    name = fields.Char(string='Reference', readonly=True, copy=False, default='New')
    movement_date = fields.Datetime(string='Date', default=fields.Datetime.now, required=True, tracking=True)

    movement_type = fields.Selection([
        ('in', 'Stock In (Order for Lab)'),
        ('out', 'Stock Out (Issued to Lab)'),
    ], string='Stock In or Out', required=True, default='in', tracking=True)

    # Stock Out fields (shown only when movement_type == 'out')
    responsible_person = fields.Char(string='Responsible Person Who Requested', tracking=True)
    responsible_role = fields.Selection([
        ('sampler', 'Sample Collector'),
        ('technician', 'Laboratory Technician'),
        ('director', 'Laboratory Director'),
        ('maintenance', 'Maintenance Technician'),
        ('other', 'Other Staff'),
    ], string='Responsible Role', tracking=True)
    out_reason = fields.Text(string='Reason / Purpose (Why Needed)', tracking=True)

    # Stock In selection & lines
    in_item_ids = fields.Many2many(
        'laborax.reagent',
        string='Items Needed (Stock In)',
        help='Select which items are needed for the laboratory.',
    )
    out_item_ids = fields.Many2many(
        'laborax.reagent',
        relation='laborax_stock_mov_out_item_rel',
        column1='movement_id',
        column2='item_id',
        string='Items to Issue (Stock Out)',
        help='Select which items are going out to the laboratory.',
    )

    line_ids = fields.One2many('laborax.stock.movement.line', 'movement_id', string='Items & Quantities', copy=True)

    # Accountant & receipt verification fields
    estimated_total_cost = fields.Float(string='Estimated Cost', compute='_compute_totals', store=True)
    accountant_status = fields.Selection([
        ('not_applicable', 'Not Applicable (Stock Out)'),
        ('sent_to_accountant', 'Sent to Accountant'),
        ('reserved_by_accountant', 'Reserved by Accountant'),
        ('paid_by_accountant', 'Paid / Ordered by Accountant'),
        ('shortage_pending', 'Shortage Sent Back to Accountant'),
    ], string='Accountant Status', default='not_applicable', tracking=True)
    accountant_notes = fields.Text(string='Accountant Notes')

    verification_mode = fields.Boolean(string='Inspecting / Verifying Receipt', default=False)
    items_match_order = fields.Boolean(string='Items Match Order Exactly', default=True)
    reception_verified = fields.Boolean(string='Final Receipt Confirmed', default=False, tracking=True)
    is_archived = fields.Boolean(string='Archived in History', default=False, tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent_accountant', 'Sent to Accountant'),
        ('awaiting_receipt', 'Awaiting Delivery / Verification'),
        ('partial_shortage', 'Incomplete / Shortage Reported'),
        ('done', 'Completed & Archived'),
    ], string='Status', default='draft', tracking=True)

    @api.onchange('movement_type', 'in_item_ids', 'out_item_ids')
    def _onchange_selected_items(self):
        for rec in self:
            if rec.state == 'draft':
                rec.accountant_status = 'sent_to_accountant' if rec.movement_type == 'in' else 'not_applicable' 
            chosen_items = rec.in_item_ids if rec.movement_type == 'in' else rec.out_item_ids
            existing_by_item = {l.item_id.id: l for l in rec.line_ids if l.item_id}
            cmds = []
            for item in chosen_items:
                if item.id not in existing_by_item:
                    cmds.append((0, 0, {
                        'item_id': item.id,
                        'qty_requested': 1.0,
                        'qty_received': 0.0,
                    }))
            for item_id, line in existing_by_item.items():
                if item_id not in chosen_items.ids:
                    cmds.append((2, line.id, 0))
            rec.line_ids = cmds

    @api.depends('line_ids.qty_requested', 'line_ids.unit_price')
    def _compute_totals(self):
        for rec in self:
            rec.estimated_total_cost = sum(
                (l.qty_requested or 0.0) * (l.unit_price or 0.0) for l in rec.line_ids
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                prefix = 'IN-' if vals.get('movement_type', 'in') == 'in' else 'OUT-'
                vals['name'] = self.env['ir.sequence'].next_by_code('laborax.stock.movement') or f"{prefix}00001"
        return super().create(vals_list)

    def action_confirm_stock_in_to_accountant(self):
        for rec in self:
            if rec.movement_type != 'in':
                raise UserError("This action is only for Stock In orders.")
            if not rec.line_ids:
                raise UserError("Please select at least one item and specify its quantity.")
            for line in rec.line_ids:
                if line.qty_requested <= 0:
                    raise UserError(f"Please set a positive quantity for {line.item_id.name}.")
            rec.write({
                'state': 'sent_accountant',
                'accountant_status': 'sent_to_accountant',
                'verification_mode': False,
                'is_archived': False,
            })

    def action_confirm_stock_out(self):
        for rec in self:
            if rec.movement_type != 'out':
                raise UserError("This action is only for Stock Out movements.")
            if not rec.responsible_person or not str(rec.responsible_person).strip():
                raise UserError("Please enter the name of the responsible person who requested the items.")
            if not rec.out_reason or not str(rec.out_reason).strip():
                raise UserError("Please enter the reason why these items are needed.")
            if not rec.line_ids:
                raise UserError("Please select at least one item and specify its quantity.")
            for line in rec.line_ids:
                if line.qty_requested <= 0:
                    raise UserError(f"Please set a positive quantity for {line.item_id.name}.")
                if line.item_id.current_qty < line.qty_requested:
                    raise UserError(
                        f"Insufficient stock for {line.item_id.name}: available {line.item_id.current_qty}, requested {line.qty_requested}."
                    )
            rec.write({
                'state': 'done',
                'is_archived': True,
            })

    def action_start_receipt_verification(self):
        for rec in self:
            if rec.movement_type != 'in':
                continue
            for line in rec.line_ids:
                if line.qty_received <= 0 and not line.qty_missing:
                    line.qty_received = line.qty_requested
            rec.write({
                'verification_mode': True,
            })

    def action_verify_and_finalize_receipt(self):
        for rec in self:
            if rec.movement_type != 'in':
                continue
            if not rec.line_ids:
                raise UserError("No items found on this order.")

            all_exact_match = True
            for line in rec.line_ids:
                if line.qty_received < 0:
                    raise UserError("Received quantity cannot be negative.")
                shortage = max(line.qty_requested - line.qty_received, 0.0)
                line.qty_missing = shortage
                if shortage > 0 or line.qty_received != line.qty_requested:
                    all_exact_match = False

            if rec.items_match_order and all_exact_match:
                rec.write({
                    'reception_verified': True,
                    'verification_mode': False,
                    'state': 'done',
                    'is_archived': True,
                    'accountant_status': 'paid_by_accountant',
                })
            else:
                rec.write({
                    'reception_verified': False,
                    'verification_mode': False,
                    'state': 'partial_shortage',
                    'is_archived': False,
                    'accountant_status': 'shortage_pending',
                })


class LaboraxStockMovementLine(models.Model):
    _name = 'laborax.stock.movement.line'
    _description = 'Stock Movement Line'

    movement_id = fields.Many2one('laborax.stock.movement', string='Stock Movement', required=True, ondelete='cascade')
    item_id = fields.Many2one('laborax.reagent', string='Item', required=True)
    item_type = fields.Selection(related='item_id.item_type', string='Type', readonly=True)
    qty_requested = fields.Float(string='Quantity Needed', required=True, default=1.0)
    qty_received = fields.Float(string='Quantity Received', default=0.0)
    qty_missing = fields.Float(string='Missing / Remaining for Accountant', compute='_compute_missing', store=True)
    unit_price = fields.Float(string='Estimated Unit Price', default=0.0)
    line_total = fields.Float(string='Subtotal', compute='_compute_line_total', store=True)

    @api.depends('qty_requested', 'qty_received')
    def _compute_missing(self):
        for line in self:
            line.qty_missing = max((line.qty_requested or 0.0) - (line.qty_received or 0.0), 0.0)

    @api.depends('qty_requested', 'unit_price')
    def _compute_line_total(self):
        for line in self:
            line.line_total = (line.qty_requested or 0.0) * (line.unit_price or 0.0)
