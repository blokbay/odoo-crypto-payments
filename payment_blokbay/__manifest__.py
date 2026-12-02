# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    'name': "Crypto Payment Gateway",
    'version': '17.0.1.3.2',
    'category': 'Accounting/Payment Providers',
    'sequence': 350,
    'summary': "Blokbay crypto payment gateway: accept USDT, USDC, Bitcoin, ETH and SOL in Odoo eCommerce and on customer invoices. Funds go straight to your wallet. 1% fee.",
    'description': " ",  # Non-empty string to avoid loading the README file; the Apps Store page is static/description/index.html.
    'author': "Blokbay",
    'website': "https://blokbay.com",
    'support': "mail@blokbay.com",
    'depends': ['payment', 'account'],
    'data': [
        'views/payment_blokbay_templates.xml',
        'views/payment_provider_views.xml',
        'views/payment_transaction_views.xml',
        'views/account_move_views.xml',
        'views/report_invoice.xml',
        'data/payment_method_data.xml',
        'data/payment_method_currencies.xml',
        'data/payment_provider_data.xml',
    ],
    'images': ['static/description/banner.png'],
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
