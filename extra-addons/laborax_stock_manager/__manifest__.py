{
    'name': 'LaboraX - Stock & Reagents Manager',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'Reagents & consumables items, Stock In/Out requests, accountant purchase sync, receipt verification & history',
    'depends': ['laborax_laboratory_technician'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/stock_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
