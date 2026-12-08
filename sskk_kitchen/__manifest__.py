# Part of the SSK Kitchen online ordering app. See LICENSE file for full copyright and licensing details.
{
    'name': 'Online Food Ordering with UPI QR Payment & Live Tracking',
    'version': '18.0.1.0.0',
    'category': 'Website',
    'summary': 'Single-page food ordering website with minimum-quantity menu, GST, '
               'UPI QR payment, live order tracking and customer feedback',
    'author': 'Soujanya Regonda',
    'maintainer': ' Regonda Soujanya',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'security/sskk_security.xml',
        'security/ir.model.access.csv',
        'data/sskk_data.xml',
        'views/res_config_settings_views.xml',
        'views/sskk_backend_views.xml',
        'views/sskk_templates.xml',
    ],
    'demo': [
        'demo/sskk_demo.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'sskk_kitchen/static/src/css/sskk.css',
            'sskk_kitchen/static/src/js/sskk.js',
        ],
    },
    'images': ['static/description/banner.png'],
    'application': True,
    'installable': True,
    'auto_install': False,
}
