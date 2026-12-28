from odoo import models, fields, api
from odoo.exceptions import UserError


class LaboraxEquipment(models.Model):
    _name = 'laborax.equipment'
    _description = 'Laboratory Equipment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Equipment Name', required=True, tracking=True)
    serial_number = fields.Char(string='Serial Number', required=True, tracking=True)
    manufacturer = fields.Char(string='Manufacturer')
    model_name = fields.Char(string='Model')
    next_maintenance_date = fields.Date(string='Next Preventive Maintenance Date', tracking=True)
    is_ready_for_use = fields.Boolean(string='Ready for Use', compute='_compute_readiness', store=True)
    state = fields.Selection([
        ('operational', 'Ready for Use'),
        ('under_maintenance', 'Under Maintenance'),
        ('out_of_service', 'Out of Service'),
    ], string='Equipment Status', default='operational', tracking=True)
    log_ids = fields.One2many(
        'laborax.maintenance.log',
        'equipment_id',
        string='Maintenance & Breakdown Logs',
        domain=[('state', '=', 'done')],
    )
    total_maintenance_cost = fields.Float(string='Total Maintenance Cost', compute='_compute_total_cost', store=True)

    @api.depends('state')
    def _compute_readiness(self):
        for rec in self:
            rec.is_ready_for_use = (rec.state == 'operational')

    @api.depends('log_ids.cost', 'log_ids.state')
    def _compute_total_cost(self):
        for rec in self:
            done_logs = rec.log_ids.filtered(lambda l: l.state == 'done')
            rec.total_maintenance_cost = sum(done_logs.mapped('cost'))


class LaboraxMaintenanceLog(models.Model):
    _name = 'laborax.maintenance.log'
    _description = 'Maintenance & Breakdown Intervention'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'intervention_date desc, id desc'

    DEFAULT_PREVENTIVE_DURATION = '2 hours'
    DEFAULT_PREVENTIVE_COST = 300.0

    equipment_id = fields.Many2one('laborax.equipment', string='Equipment', required=True, ondelete='cascade', tracking=True)
    serial_number = fields.Char(related='equipment_id.serial_number', string='Serial Number', store=True, readonly=True)
    manufacturer = fields.Char(related='equipment_id.manufacturer', string='Manufacturer', readonly=True)
    model_name = fields.Char(related='equipment_id.model_name', string='Model', readonly=True)

    intervention_date = fields.Date(string='Intervention Date', default=fields.Date.context_today, required=True, tracking=True)
    maintenance_type = fields.Selection([
        ('preventive', 'Preventive Maintenance'),
        ('corrective', 'Breakdown / Corrective Repair'),
    ], string='Intervention Type', required=True, default='preventive', tracking=True)
    estimated_duration = fields.Char(
        string='Estimated Duration',
        default=DEFAULT_PREVENTIVE_DURATION,
        help='Default duration applies to preventive maintenance; adjust as needed.',
    )
    cost = fields.Float(
        string='Intervention Cost',
        default=DEFAULT_PREVENTIVE_COST,
        tracking=True,
    )
    description = fields.Text(string='Problem / Intervention Details', required=True)
    state = fields.Selection([
        ('in_progress', 'In Progress'),
        ('done', 'Done / Logged'),
    ], string='Status', default='in_progress', tracking=True)

    @api.onchange('maintenance_type')
    def _onchange_maintenance_type(self):
        for rec in self:
            if rec.maintenance_type == 'preventive':
                if not rec.estimated_duration:
                    rec.estimated_duration = self.DEFAULT_PREVENTIVE_DURATION
                if not rec.cost:
                    rec.cost = self.DEFAULT_PREVENTIVE_COST
            elif rec.maintenance_type == 'corrective':
                if rec.cost == self.DEFAULT_PREVENTIVE_COST:
                    rec.cost = 0.0
                if rec.estimated_duration == self.DEFAULT_PREVENTIVE_DURATION:
                    rec.estimated_duration = ''

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            m_type = vals.get('maintenance_type', 'preventive')
            if m_type == 'preventive':
                vals.setdefault('estimated_duration', self.DEFAULT_PREVENTIVE_DURATION)
                vals.setdefault('cost', self.DEFAULT_PREVENTIVE_COST)
        records = super().create(vals_list)
        for rec in records:
            if rec.state == 'in_progress' and rec.equipment_id:
                rec.equipment_id.state = 'under_maintenance'
        return records

    @api.constrains('cost')
    def _check_cost(self):
        for rec in self:
            if rec.cost < 0:
                raise UserError("Maintenance cost cannot be negative.")

    def action_mark_done(self):
        for rec in self:
            rec.state = 'done'
            if rec.equipment_id:
                rec.equipment_id.state = 'operational'