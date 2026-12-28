{
    'name': 'LaboraX - Laboratory Testing',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'View sample requests & assigned tests, confirm result output, and forward to Medical Validation',
    'depends': ['laborax_sample_collection'],
    'data': [
        'security/ir.model.access.csv',
        'views/technician_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
