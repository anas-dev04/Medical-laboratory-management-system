from datetime import date
from odoo import models, fields, api


class ResUsersLaborax(models.Model):
    _inherit = 'res.users'

    laborax_role = fields.Selection([
        ('receptionist', 'Receptionist'),
        ('sampler', 'Sample Collector'),
        ('technician', 'Laboratory Technician'),
        ('director', 'Laboratory Director / Section Manager'),
        ('accountant', 'Accountant'),
        ('stock_manager', 'Stock Manager'),
        ('maintenance', 'Maintenance Technician'),
        ('sysadmin', 'System Administrator'),
    ], string='Role', tracking=True)

    laborax_phone = fields.Char(string='Phone Number', tracking=True)
    laborax_specialization_duration = fields.Char(
        string='Specialization / Lab Tenure Duration',
        help='Example: 3 years in Hematology, 18 months specialization',
        tracking=True,
    )
    laborax_post_section = fields.Char(
        string='Assigned Section',
        help='Example: Reception, Hematology, Biochemistry, Sample Room',
        tracking=True,
    )
    laborax_employee_code = fields.Char(string='Staff ID / Badge', tracking=True)
    laborax_work_notes = fields.Text(string='Assignment & Work Notes')
    laborax_archived = fields.Boolean(string='Removed / Archived to Admin History', default=False, tracking=True)
    laborax_removal_reason = fields.Text(string='Removal / Modification Reason', tracking=True)

    @api.onchange('laborax_role')
    def _onchange_laborax_role(self):
        role_group_xmlids = {
            'receptionist': 'laborax_receptionist.group_laborax_receptionist',
            'sampler': 'laborax_receptionist.group_laborax_sampler',
            'technician': 'laborax_receptionist.group_laborax_technician',
            'director': 'laborax_receptionist.group_laborax_director',
            'accountant': 'laborax_receptionist.group_laborax_accountant',
            'stock_manager': 'laborax_receptionist.group_laborax_stock',
            'maintenance': 'laborax_receptionist.group_laborax_maintenance',
            'sysadmin': 'laborax_receptionist.group_laborax_sysadmin',
        }
        all_xmlids = list(role_group_xmlids.values())
        all_groups = self.env['res.groups']
        for xid in all_xmlids:
            grp = self.env.ref(xid, raise_if_not_found=False)
            if grp:
                all_groups |= grp

        for user in self:
            if all_groups:
                user.group_ids = [(3, g.id) for g in all_groups]
            if user.laborax_role and user.laborax_role in role_group_xmlids:
                target = self.env.ref(role_group_xmlids[user.laborax_role], raise_if_not_found=False)
                if target:
                    user.group_ids = [(4, target.id)]

    def action_archive_to_admin_history(self):
        for user in self:
            user.write({
                'laborax_archived': True,
                'active': False,
            })
            self.env['laborax.audit.log'].create({
                'name': f"User moved to Admin History: {user.name}",
                'category': 'security',
                'details': f"Role: {user.laborax_role or '-'}, Section: {user.laborax_post_section or '-'}, Reason: {user.laborax_removal_reason or '-'}",
            })


class LaboraxAdminConfig(models.Model):
    _name = 'laborax.admin.config'
    _description = 'LaboraX System Configuration'

    name = fields.Char(string='Configuration Profile', required=True, default='Default Laboratory Settings')
    laboratory_name = fields.Char(string='Laboratory Name', required=True, default='LaboraX Medical Laboratory')
    audit_log_enabled = fields.Boolean(string='Enable Sensitive Audit Log', default=True)
    require_pre_validation_check = fields.Boolean(string='Enforce Pre-Validation Completeness Check', default=True)
    active = fields.Boolean(default=True)


class LaboraxAuditLog(models.Model):
    _name = 'laborax.audit.log'
    _description = 'Sensitive Administrative & System Audit Log'
    _order = 'event_date desc, id desc'

    name = fields.Char(string='Event Summary', required=True)
    event_date = fields.Datetime(string='Event Date', default=fields.Datetime.now, required=True)
    user_id = fields.Many2one('res.users', string='User', default=lambda self: self.env.user, required=True)
    category = fields.Selection([
        ('security', 'Roles & Permissions'),
        ('billing', 'Invoices & Billing'),
        ('validation', 'Validated Results'),
        ('config', 'System Configuration'),
    ], string='Category', required=True, default='config')
    details = fields.Text(string='Details')


class LaboraxDashboardSummary(models.TransientModel):
    _name = 'laborax.dashboard.summary'
    _description = 'LaboraX Read-Only Admin Dashboard'

    name = fields.Char(string='Admin Overview (Read-Only)', default='LaboraX Read-Only Overview', readonly=True)
    daily_income = fields.Float(string='Today Income', compute='_compute_metrics')
    monthly_income = fields.Float(string='This Month Income', compute='_compute_metrics')
    yearly_income = fields.Float(string='This Year Income', compute='_compute_metrics')

    patient_count = fields.Integer(string='Total Patients', compute='_compute_metrics')
    request_count = fields.Integer(string='Total Lab Requests', compute='_compute_metrics')
    sample_count = fields.Integer(string='Total Samples', compute='_compute_metrics')
    result_pending_count = fields.Integer(string='Results Pending Review', compute='_compute_metrics')
    result_validated_count = fields.Integer(string='Validated Results', compute='_compute_metrics')
    reagent_alert_count = fields.Integer(string='Low / Expired Stock Items', compute='_compute_metrics')
    equipment_unavailable_count = fields.Integer(string='Unavailable Equipment', compute='_compute_metrics')

    @api.depends('name')
    def _compute_metrics(self):
        today = date.today()
        requests = self.env['laborax.request'].search([('state', '!=', 'cancelled')])

        day_inc = 0.0
        month_inc = 0.0
        year_inc = 0.0
        for req in requests:
            r_date = fields.Datetime.context_timestamp(self, req.request_date).date() if req.request_date else today
            val = req.amount_paid if req.amount_paid > 0 else req.total_amount
            if r_date.year == today.year:
                year_inc += val
                if r_date.month == today.month:
                    month_inc += val
                    if r_date == today:
                        day_inc += val

        all_items = self.env['laborax.reagent'].search([])
        alerts = 0
        for it in all_items:
            if it.current_qty <= it.min_qty or it.is_expired_by_user or (it.expiry_date and it.expiry_date < today):
                alerts += 1

        for rec in self:
            rec.daily_income = day_inc
            rec.monthly_income = month_inc
            rec.yearly_income = year_inc
            rec.patient_count = self.env['laborax.patient'].search_count([])
            rec.request_count = self.env['laborax.request'].search_count([])
            rec.sample_count = self.env['laborax.sample'].search_count([])
            rec.result_pending_count = self.env['laborax.test.result'].search_count([('state', '=', 'to_review')])
            rec.result_validated_count = self.env['laborax.test.result'].search_count([('state', '=', 'validated')])
            rec.reagent_alert_count = alerts
            rec.equipment_unavailable_count = self.env['laborax.equipment'].search_count([('state', '!=', 'operational')])
