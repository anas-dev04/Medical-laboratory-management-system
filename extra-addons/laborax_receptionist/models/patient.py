from odoo import models, fields, api


class LaboraxPatient(models.Model):
    _name = 'laborax.patient'

    partner_id = fields.Many2one('res.partner', string='Contact (Partner)', ondelete='set null', tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('partner_id') and vals.get('name'):
                partner_vals = {'name': vals['name']}
                if vals.get('phone'):
                    partner_vals['phone'] = vals['phone']
                if vals.get('email'):
                    partner_vals['email'] = vals['email']
                partner = self.env['res.partner'].sudo().create(partner_vals)
                vals['partner_id'] = partner.id
        return super().create(vals_list)

    _description = 'Laboratory Patient'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Full Name', required=True, tracking=True)
    national_id = fields.Char(string='CIN / National ID', required=True, tracking=True)
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
    ], string='Gender', required=True, tracking=True)
    phone = fields.Char(string='Phone Number', required=True, tracking=True)

    request_ids = fields.One2many('laborax.request', 'patient_id', string='Lab Requests')
    request_count = fields.Integer(string='Requests Count', compute='_compute_request_count')

    @api.depends('request_ids')
    def _compute_request_count(self):
        for rec in self:
            rec.request_count = len(rec.request_ids)
