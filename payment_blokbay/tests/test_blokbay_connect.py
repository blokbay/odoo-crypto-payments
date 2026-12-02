# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import hashlib
import json
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from odoo.tests import tagged

from odoo.addons.payment.tests.common import PaymentCommon

KEYS = {'secret_key': 'sk_live_' + 'a' * 48, 'public_key': 'pk_live_' + 'b' * 24, 'webhook_secret': 'whsec_' + 'c' * 40,
        'account': {'email': 'shop@example.com'}}


@tagged('post_install', '-at_install', 'blokbay')
class TestBlokbayConnect(PaymentCommon):
    """ One-click connection: PKCE request, return with state, wallet-only start, coins at checkout. """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.provider = cls._prepare_provider('blokbay', update_values={
            'blokbay_public_key': 'pk_live_old', 'blokbay_secret_key': 'sk_live_old', 'blokbay_webhook_secret': 'whsec_old',
        })
        cls.provider.write({'state': 'disabled', 'blokbay_public_key': False, 'blokbay_secret_key': False,
                            'blokbay_webhook_secret': False, 'blokbay_api_url': 'https://blokbay.com'})

    def test_connect_flow(self):
        action = self.provider.action_blokbay_connect()
        url = urlparse(action['url'])
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.assertEqual(url.path, '/connect')
        self.assertEqual(q['platform'], 'odoo')
        self.assertTrue(q['return'].endswith('/payment/blokbay/connect/return'))
        saved = json.loads(self.provider.sudo().blokbay_connect_state)
        self.assertEqual(q['code_challenge'], hashlib.sha256(saved['verifier'].encode()).hexdigest())
        with patch.object(type(self.provider), '_blokbay_call', return_value=dict(KEYS, _code=200)) as call:
            self.assertEqual(self.provider._blokbay_connect_finish('x' * 40, 'd' * 64, ''), 'state')
            call.assert_not_called()
        self.provider.action_blokbay_connect()
        state = json.loads(self.provider.sudo().blokbay_connect_state)['state']
        with patch.object(type(self.provider), '_blokbay_call', return_value=dict(KEYS, _code=200)) as call:
            self.assertEqual(self.provider._blokbay_connect_finish(state, 'd' * 64, ''), 'connected')
            self.assertEqual(call.call_args[0][1], '/api/v1/connect/token')
        self.assertEqual(self.provider.sudo().blokbay_secret_key, KEYS['secret_key'])
        self.assertEqual(self.provider.sudo().blokbay_connected_email, 'shop@example.com')
        self.assertFalse(self.provider.sudo().blokbay_connect_state)
        self.assertEqual(self.provider._blokbay_connect_finish(state, 'd' * 64, ''), 'state')

    def test_express(self):
        self.provider.sudo().write({'blokbay_express_wallet': '0x123', 'blokbay_express_email': 'new@example.com'})
        self.provider.action_blokbay_express()
        self.assertEqual(self.provider.sudo().blokbay_connect_result, 'wallet')
        self.provider.sudo().blokbay_express_wallet = '0x' + 'a' * 40
        with patch.object(type(self.provider), '_blokbay_call', return_value={'error': 'account_exists', '_code': 409}):
            self.provider.action_blokbay_express()
        self.assertEqual(self.provider.sudo().blokbay_connect_result, 'account_exists')
        with patch.object(type(self.provider), '_blokbay_call', return_value=dict(KEYS, _code=200)):
            self.provider.action_blokbay_express()
        self.assertEqual(self.provider.sudo().blokbay_connect_result, 'activated')
        self.assertEqual(self.provider.sudo().blokbay_secret_key, KEYS['secret_key'])

    def test_only_my_coins(self):
        f = self.provider._blokbay_only_my_coins
        self.assertEqual(f('Crypto (USDT, USDC, ETH, BTC, SOL)', ['USDT', 'USDC', 'ETH']), 'Crypto (USDT, USDC, ETH)')
        self.assertEqual(f('Paga con USDT, USDC, ETH, BTC o SOL.', ['USDT', 'ETH']), 'Paga con USDT, ETH.')
        self.assertEqual(f('My own name', ['USDT']), 'My own name')
        self.assertEqual(f('Crypto (USDT, USDC, ETH, BTC, SOL)', []), 'Crypto (USDT, USDC, ETH, BTC, SOL)')
