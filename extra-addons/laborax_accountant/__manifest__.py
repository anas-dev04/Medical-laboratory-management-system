{
    'name': 'LaboraX - Accounting & Billing',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'Daily/monthly/yearly revenue & test stats, patient payments, stock orders, and maintenance budget deduction',
    'depends': ['laborax_receptionist', 'laborax_stock_manager', 'laborax_maintenance'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/accountant_views.xml',
        'views/workflow_extensions.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
