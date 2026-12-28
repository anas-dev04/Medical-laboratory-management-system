{
    'name': 'LaboraX - Medical Validation & Reports',
    'version': '19.0.6.0.0',
    'category': 'Healthcare/Laboratory',
    'summary': 'Review/correct test results, print final report PDF, and send final report to Reception',
    'depends': ['laborax_laboratory_technician'],
    'data': [
        'security/ir.model.access.csv',
        'views/director_views.xml',
        'report/lab_final_report.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
