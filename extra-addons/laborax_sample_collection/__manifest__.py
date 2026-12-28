{
    'name': 'LaboraX - Sample Collection & Suitability Check',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'Receive requests from reception, collect sample, verify sample validity, send to testing or return to reception',
    'depends': ['laborax_receptionist'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/sample_views.xml',
        'report/sample_label_report.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
