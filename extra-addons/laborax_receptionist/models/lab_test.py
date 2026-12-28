from odoo import models, fields, api
from odoo.exceptions import ValidationError


class LaboraxTestCatalog(models.Model):
    _name = 'laborax.test.catalog'
    _description = 'Laboratory Test Catalog'
    _order = 'code, name'

    name = fields.Char(string='Test Name', required=True)
    code = fields.Char(string='Test Code', required=True)
    sample_type = fields.Selection([
        ('blood', 'Blood'),
        ('urine', 'Urine'),
        ('stool', 'Stool'),
        ('swab', 'Swab'),
        ('tissue', 'Tissue'),
        ('other', 'Other'),
    ], string='Required Sample Type', required=True, default='blood')
    required_samples_count = fields.Integer(string='Required Samples Count', default=1, required=True)
    price = fields.Float(string='Price', required=True, default=0.0)
    unit = fields.Char(string='Measurement Unit')
    reference_range = fields.Char(string='Reference Range')
    admin_comment = fields.Text(string='Admin Comment / Notes')
    active = fields.Boolean(default=True)

    @api.constrains('price')
    def _check_price(self):
        for rec in self:
            if rec.price < 0:
                raise ValidationError("Test price cannot be negative.")

    @api.constrains('required_samples_count')
    def _check_sample_count(self):
        for rec in self:
            if rec.required_samples_count < 1:
                raise ValidationError("Required samples count must be at least 1.")
