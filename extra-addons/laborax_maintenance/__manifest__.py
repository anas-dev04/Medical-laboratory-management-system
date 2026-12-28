{
    'name': 'LaboraX - Equipment Maintenance',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'Laboratory equipment registry, readiness status, breakdowns, and preventive maintenance',
    'depends': ['base', 'mail', 'laborax_receptionist'],
    'data': [
        'security/ir.model.access.csv',
        'views/maintenance_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
