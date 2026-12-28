{
    'name': 'LaboraX - System Administration',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'User creation with role, contact, specialization duration & section, user history archive, and read-only dashboard',
    'depends': [
        'laborax_laboratory_director',
        'laborax_accountant',
        'laborax_stock_manager',
        'laborax_maintenance',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/admin_dashboard.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
