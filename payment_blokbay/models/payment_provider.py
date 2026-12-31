# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from datetime import datetime, timezone
from html import escape
from urllib.parse import urlencode, urlparse

import requests

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError

from odoo.addons.payment import utils as payment_utils
from odoo.addons.payment_blokbay import const

_logger = logging.getLogger(__name__)

PAYMENT_ID_RE = re.compile(r'^gp_[a-z0-9]{6,40}$')


class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    code = fields.Selection(selection_add=[('blokbay', "Blokbay")], ondelete={'blokbay': 'set default'})
    blokbay_public_key = fields.Char(
        string="Blokbay Public Key",
        help="pk_live_... from Blokbay > Payments from your site. Webhooks of other accounts are refused.",
        required_if_provider='blokbay',
    )
    blokbay_secret_key = fields.Char(
        string="Blokbay Secret Key", help="sk_live_... shown once in your Blokbay dashboard.",
        required_if_provider='blokbay', groups='base.group_system',
    )
    blokbay_webhook_secret = fields.Char(
        string="Blokbay Webhook Signing Secret", help="whsec_... from Blokbay > Payments from your site > Webhook.",
        required_if_provider='blokbay', groups='base.group_system',
    )
    blokbay_api_url = fields.Char(
        string="Blokbay API URL", default=const.DEFAULT_API_URL, groups='base.group_system',
        help="Leave the default value. Change it only for a local test server.",
    )
    blokbay_webhook_url = fields.Char(string="Webhook URL", compute='_compute_blokbay_webhook_url')
    # One-click connection ("Connect with Blokbay", wallet-only start, status panel).
    blokbay_connect_state = fields.Char(groups='base.group_system', copy=False)
    blokbay_connect_result = fields.Char(groups='base.group_system', copy=False)
    blokbay_connected_email = fields.Char(string="Blokbay account", groups='base.group_system', copy=False)
    blokbay_webhook_seen = fields.Datetime(groups='base.group_system', copy=False)
    blokbay_coins = fields.Char(groups='base.group_system', copy=False)
    blokbay_method_name_auto = fields.Char(groups='base.group_system', copy=False)
    blokbay_express_wallet = fields.Char(string="Wallet address (EVM: Ethereum, Polygon, BNB Chain, Base, Arbitrum)", groups='base.group_system', copy=False)
    blokbay_express_email = fields.Char(string="Email", groups='base.group_system', copy=False)
    blokbay_connect_html = fields.Html(compute='_compute_blokbay_connect_html', sanitize=False, groups='base.group_system')
    blokbay_connect_on = fields.Boolean(compute='_compute_blokbay_connect_html')
    blokbay_express_on = fields.Boolean(compute='_compute_blokbay_connect_html')
    blokbay_has_key = fields.Boolean(compute='_compute_blokbay_connect_html')
    blokbay_currency_warning = fields.Char(string="Blokbay Currency Notice", compute='_compute_blokbay_currency_warning')

    @api.depends('code', 'company_id.currency_id')
    def _compute_blokbay_currency_warning(self):
        for provider in self:
            cur = provider.company_id.currency_id.name if provider.company_id else False
            provider.blokbay_currency_warning = _(
                "Blokbay accepts prices in %(accepted)s. The currency of this company is %(currency)s: the crypto payment "
                "method stays hidden for payments in that currency.",
                accepted=', '.join(const.SUPPORTED_CURRENCIES), currency=cur,
            ) if provider.code == 'blokbay' and cur and cur not in const.SUPPORTED_CURRENCIES else False

    @api.depends('code')
    def _compute_blokbay_webhook_url(self):
        for provider in self:
            provider.blokbay_webhook_url = (
                provider.get_base_url().rstrip('/') + '/payment/blokbay/webhook' if provider.code == 'blokbay' else False
            )

    @api.constrains('blokbay_api_url')
    def _check_blokbay_api_url(self):
        for provider in self.sudo():
            url = (provider.blokbay_api_url or '').strip()
            if url and not re.match(r'^https?://[^\s/]+', url):
                raise ValidationError(_("The Blokbay API URL must start with https://"))

    # === BUSINESS METHODS === #

    @api.model
    def _get_compatible_providers(self, *args, is_validation=False, report=None, **kwargs):
        """ Blokbay cannot be used to save a payment method (validation operations). """
        providers = super()._get_compatible_providers(*args, is_validation=is_validation, report=report, **kwargs)
        if is_validation:
            unfiltered = providers
            providers = providers.filtered(lambda p: p.code != 'blokbay')
            if hasattr(payment_utils, 'add_to_report'):  # Odoo 18+ only; on Odoo 17 the call raised and broke /my
                payment_utils.add_to_report(report, unfiltered - providers, available=False, reason=_("Validation is not supported."))
        return providers

    def _get_supported_currencies(self):
        supported = super()._get_supported_currencies()
        if self.code == 'blokbay':
            supported = supported.filtered(lambda c: c.name in const.SUPPORTED_CURRENCIES)
        return supported

    def _get_default_payment_method_codes(self):
        default_codes = super()._get_default_payment_method_codes()
        if self.code != 'blokbay':
            return default_codes
        return const.DEFAULT_PAYMENT_METHOD_CODES

    def _blokbay_request(self, method, path, payload=None, idempotency_key=None):
        """ Call the Blokbay gateway API from the server (never from the browser: the API refuses browser origins).

        :return: the JSON response
        :raise ValidationError: on network errors and non-2xx answers
        """
        self.ensure_one()
        base = (self.sudo().blokbay_api_url or const.DEFAULT_API_URL).rstrip('/')
        headers = {
            'Authorization': f'Bearer {(self.sudo().blokbay_secret_key or "").strip()}',
            'Accept': 'application/json',
            'User-Agent': 'Blokbay-Odoo/1.0',
        }
        if idempotency_key:
            headers['Idempotency-Key'] = str(idempotency_key)[:100]
        try:
            response = requests.request(method, base + path, json=payload, headers=headers, timeout=20, allow_redirects=False)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            _logger.exception("Blokbay: unable to reach %s", base + path)
            raise ValidationError("Blokbay: " + _("Could not establish the connection to the API."))
        try:
            data = response.json()
        except ValueError:
            data = {}
        if not 200 <= response.status_code < 300:
            _logger.warning("Blokbay: API error %s on %s %s: %s", response.status_code, method, path, data.get('error'))
            raise ValidationError("Blokbay: " + _(
                "The communication with the API failed. Blokbay gave us the following information: %s",
                data.get('message') or data.get('error') or response.status_code,
            ))
        return data

    def _blokbay_get_payment(self, payment_id):
        self.ensure_one()
        if not PAYMENT_ID_RE.match(payment_id or ''):
            raise ValidationError("Blokbay: " + _("Invalid payment id."))
        return self._blokbay_request('GET', f'/api/v1/payments/{payment_id}')

    def _blokbay_verify_signature(self, raw_body, header, now=None):
        """ Blokbay-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>" with the signing secret>. """
        self.ensure_one()
        secret = (self.sudo().blokbay_webhook_secret or '').strip()
        if not secret or not header:
            return False
        parts = {}
        for item in str(header).split(','):
            key, sep, value = item.strip().partition('=')
            if sep:
                parts[key] = value
        ts, sig = parts.get('t', ''), parts.get('v1', '')
        if not ts.isdigit() or not sig:
            return False
        if abs((now or time.time()) - int(ts)) > const.SIGNATURE_TOLERANCE:
            return False
        if isinstance(raw_body, str):
            raw_body = raw_body.encode()
        expected = hmac.new(secret.encode(), ts.encode() + b'.' + raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, sig)

    # === ONE-CLICK CONNECTION === #
    # Same flow as the other Blokbay plugins (plugins/php-shared/BlokbayConnect.php.tpl): flow A opens
    # <api>/connect?site&return&webhook&platform&state&code_challenge (PKCE, SHA-256 of the verifier), Blokbay comes back to
    # /payment/blokbay/connect/return with code and state, the code is exchanged for the keys; flow B (wallet only) creates a
    # new Blokbay account for an email and a wallet.

    def _blokbay_base(self):
        url = (self.sudo().blokbay_api_url or '').strip().rstrip('/')
        parts = urlparse(url) if url else None
        if not parts or not parts.hostname:
            return const.DEFAULT_API_URL
        local = parts.hostname in ('localhost', '127.0.0.1')
        if parts.scheme != 'https' and not (parts.scheme == 'http' and local):
            return const.DEFAULT_API_URL
        return url

    def _blokbay_site(self):
        return self.get_base_url().rstrip('/')

    def _blokbay_lang2(self):
        return (self.env.lang or 'en_US')[:2]

    def _blokbay_call(self, method, path, payload=None, secret_key=None):
        """ Request to the connection API; '_code' is the HTTP status (0 when Blokbay cannot be reached). """
        headers = {'Accept': 'application/json', 'User-Agent': 'Blokbay-Odoo/1.0'}
        if secret_key:
            headers['Authorization'] = f'Bearer {secret_key}'
        try:
            response = requests.request(method, self._blokbay_base() + path, json=payload, headers=headers, timeout=20, allow_redirects=False)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            return {'error': 'unreachable', '_code': 0}
        try:
            data = response.json()
        except ValueError:
            data = None
        if not isinstance(data, dict):
            data = {'error': 'bad_response'}
        data['_code'] = response.status_code
        return data

    @staticmethod
    def _blokbay_keys(res):
        sk, pk, wh = res.get('secret_key'), res.get('public_key'), res.get('webhook_secret')
        if not (isinstance(sk, str) and re.match(r'^sk_live_[0-9a-f]{48}$', sk) and isinstance(pk, str) and re.match(r'^pk_live_[0-9a-f]{8,64}$', pk)
                and isinstance(wh, str) and re.match(r'^whsec_[0-9a-f]{16,128}$', wh)):
            return None
        email = (res.get('account') or {}).get('email') if isinstance(res.get('account'), dict) else None
        return {'secret_key': sk, 'public_key': pk, 'webhook_secret': wh, 'email': email if isinstance(email, str) else ''}

    @staticmethod
    def _blokbay_only_my_coins(text, coins):
        """ Replace the default list of coins ("USDT, USDC, ETH, BTC or SOL", also translated) with the coins of the account. """
        coins = [c for c in ('USDT', 'USDC', 'ETH', 'BTC', 'SOL') if c in (coins or [])]
        if not coins or len(coins) == 5:
            return text
        return re.sub(r'USDT, USDC, ETH, BTC(?:, | \S{1,8} )SOL', ', '.join(coins), text or '', count=1)

    def _blokbay_server_status(self):
        res = self._blokbay_call('GET', '/api/v1/connect/status')
        return bool(res.get('connect')), bool(res.get('express'))

    def _blokbay_save_keys(self, keys, via):
        self.sudo().write({
            'blokbay_secret_key': keys['secret_key'], 'blokbay_public_key': keys['public_key'],
            'blokbay_webhook_secret': keys['webhook_secret'], 'blokbay_connected_email': keys['email'] or False,
            'blokbay_webhook_seen': False, 'blokbay_express_wallet': False,
        })

    def _blokbay_check_admin(self):
        """ Only Settings administrators can start or change the Blokbay connection (never portal or internal users). """
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_("Only administrators can connect Blokbay."))

    def action_blokbay_connect(self):
        """ "Connect with Blokbay": state and PKCE verifier kept on the provider, then the Blokbay connect page. """
        self.ensure_one()
        self._blokbay_check_admin()
        state, verifier = secrets.token_hex(20), secrets.token_hex(32)
        site = self._blokbay_site()
        self.sudo().blokbay_connect_state = json.dumps({'state': state, 'verifier': verifier, 'time': int(time.time()), 'uid': self.env.uid})
        query = urlencode({
            'site': site, 'return': site + '/payment/blokbay/connect/return', 'webhook': site + '/payment/blokbay/webhook',
            'platform': 'odoo', 'state': state, 'code_challenge': hashlib.sha256(verifier.encode()).hexdigest(),
            'lang': self._blokbay_lang2(),
        })
        return {'type': 'ir.actions.act_url', 'url': self._blokbay_base() + '/connect?' + query, 'target': 'self'}

    def _blokbay_connect_finish(self, state, code, error):
        """ Return of flow A: result code connected, state, cancelled or failed. """
        self.ensure_one()
        try:
            saved = json.loads(self.sudo().blokbay_connect_state or 'null')
        except ValueError:
            saved = None
        self.sudo().blokbay_connect_state = False
        if (not isinstance(saved, dict) or not saved.get('state') or not saved.get('verifier') or not state
                or not hmac.compare_digest(str(saved['state']), str(state)) or int(saved.get('time') or 0) < time.time() - 1800
                or saved.get('uid') != self.env.uid):
            return 'state'
        if error:
            return 'cancelled'
        if not re.match(r'^[0-9a-f]{64}$', code or ''):
            return 'failed'
        keys = self._blokbay_keys(self._blokbay_call('POST', '/api/v1/connect/token', {'code': code, 'code_verifier': saved['verifier']}))
        if not keys:
            return 'failed'
        self._blokbay_save_keys(keys, 'connect')
        return 'connected'

    def action_blokbay_express(self):
        """ Wallet-only start: a new Blokbay account for the email and the wallet (never an existing account). """
        self.ensure_one()
        self._blokbay_check_admin()
        provider = self.sudo()
        wallet, email = (provider.blokbay_express_wallet or '').strip(), (provider.blokbay_express_email or '').strip()
        if not re.match(r'^0x[0-9a-fA-F]{40}$', wallet):
            result = 'wallet'
        elif not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email) or len(email) > 254:
            result = 'email'
        else:
            site = self._blokbay_site()
            res = self._blokbay_call('POST', '/api/v1/connect/express', {
                'site': site, 'email': email, 'wallet': wallet, 'platform': 'odoo', 'webhook': site + '/payment/blokbay/webhook',
                'lang': self._blokbay_lang2(),
            })
            keys = self._blokbay_keys(res)
            if keys:
                self._blokbay_save_keys(keys, 'express')
                result = 'activated'
            else:
                error = res.get('error') if isinstance(res.get('error'), str) else ''
                result = error if error in ('account_exists', 'rate_limited', 'wallet', 'email', 'site') else 'failed'
        provider.blokbay_connect_result = result
        return True

    def _blokbay_message(self, result):
        messages = {
            'connected': ('success', _("Your site is connected to Blokbay: the keys and the payment notifications are set up.")),
            'activated': ('success', _("Crypto payments are active and go straight to your wallet. We created your Blokbay account: check your inbox to open your dashboard.")),
            'cancelled': ('warning', _("The connection was cancelled. Nothing was changed.")),
            'state': ('danger', _("The connection could not be verified (it expired or was started in another browser). Click the button again.")),
            'failed': ('danger', _("Blokbay could not complete the connection. Try again in a minute, or paste your API keys in the advanced settings.")),
            'account_exists': ('warning', _('This email already has a Blokbay account. Use "Connect with Blokbay" to connect this site to it.')),
            'rate_limited': ('warning', _('Too many activations from here right now. Use "Connect with Blokbay" instead, or try again later.')),
            'wallet': ('danger', _("The wallet address is not valid: paste an EVM address (0x followed by 40 characters).")),
            'email': ('danger', _("Enter a valid email address.")),
            'site': ('danger', _("One-click activation needs a public https address for this site. Paste your API keys in the advanced settings instead.")),
        }
        return messages.get(result)

    def _blokbay_row(self, key, ok, text, label='', url=''):
        link = f' <a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>' if label and url else ''
        color = '#00a32a' if ok else '#d63638'
        return (f'<li id="blokbay-status-{key}" data-ok="{1 if ok else 0}" style="display:flex;gap:10px;align-items:flex-start;padding:8px 0;'
                f'border-top:1px solid #f0f0f1;list-style:none"><span style="flex:none;width:12px;height:12px;border-radius:50%;margin-top:4px;'
                f'background:{color}"></span><span>{escape(text)}{link}</span></li>')

    def _blokbay_status_panel(self, acc):
        base = self._blokbay_base()
        code = acc.get('_code') or 0
        rows = []
        if code != 200 or not acc.get('public_key'):
            if code == 401:
                rows.append(self._blokbay_row('keys', False, _("Blokbay does not accept the saved secret key (it was replaced or mistyped): payments cannot be created.")))
            else:
                rows.append(self._blokbay_row('keys', False, _("Blokbay could not be reached right now, so the status cannot be shown. Reload this page in a minute.")))
            return self._blokbay_panel(rows, False)
        rows.append(self._blokbay_row('keys', True, _("Connected: the API keys are valid.")))
        coins = [c for c in (acc.get('coins') or []) if c in ('USDT', 'USDC', 'ETH', 'BTC', 'SOL')]
        if acc.get('can_receive') and coins:
            rows.append(self._blokbay_row('wallet', True, _("Wallet set: your customers can pay with %s.", ', '.join(coins))))
        else:
            rows.append(self._blokbay_row('wallet', False, _("No wallet address yet: customers cannot pay until you add the address where you want to be paid."), _("Add your wallet"), base + '/dashboard/settings'))
        webhook = acc.get('webhook') if isinstance(acc.get('webhook'), dict) else {}
        here = urlparse(self._blokbay_site()).netloc.lower()
        wh_host = webhook.get('host') if isinstance(webhook.get('host'), str) else ''
        seen = self.sudo().blokbay_webhook_seen
        if not webhook.get('set'):
            rows.append(self._blokbay_row('webhook', False, _("Payment notifications are not set up: Blokbay does not know the address of this site, so payments are confirmed only when the customer comes back.")))
        elif wh_host and wh_host.lower() != here:
            rows.append(self._blokbay_row('webhook', False, _("Payment notifications go to another site (%s), not to this site.", wh_host)))
        elif seen:
            rows.append(self._blokbay_row('webhook', True, _("Payment notifications work: last event received on %s.", seen.strftime('%Y-%m-%d %H:%M') + ' UTC')))
        else:
            rows.append(self._blokbay_row('webhook', False, _("No payment notification has reached this site yet. Send a test event from your Blokbay dashboard and reload this page."), _("Send a test event"), base + '/dashboard/gateway#webhook'))
        last = acc.get('last_paid_payment') if isinstance(acc.get('last_paid_payment'), dict) else {}
        amount, currency, paid_at = str(last.get('amount') or ''), str(last.get('currency') or ''), last.get('paid_at')
        when = None
        if isinstance(paid_at, str):
            try:
                when = datetime.fromisoformat(paid_at.replace('Z', '+00:00')).astimezone(timezone.utc)
            except ValueError:
                when = None
        if re.match(r'^\d{1,12}(\.\d{1,8})?$', amount) and re.match(r'^[A-Z]{3,5}$', currency) and when:
            rows.append(self._blokbay_row('payment', True, _("Last payment received: %(amount)s %(currency)s on %(date)s.", amount=amount, currency=currency, date=when.strftime('%Y-%m-%d %H:%M') + ' UTC')))
        else:
            rows.append(self._blokbay_row('payment', False, _("No payment received yet. Make a real test payment of 1 USD and watch it arrive in your wallet.")))
        return self._blokbay_panel(rows, True)

    def _blokbay_panel(self, rows, button):
        out = (f'<div id="blokbay-status" style="border:1px solid #c3c4c7;padding:14px 20px;margin:0 0 14px"><h3 style="margin:0 0 8px">'
               f'{escape(_("Status"))}</h3><ul style="margin:0;padding:0">{"".join(rows)}</ul>')
        if button:
            out += (f'<p style="margin:12px 0 0"><a class="btn btn-secondary" id="blokbay-test-payment" href="{escape(self._blokbay_base())}/dashboard/gateway#first-pay"'
                    f' target="_blank" rel="noopener noreferrer">{escape(_("Make a 1 USD test payment"))}</a></p>')
        return out + '</div>'

    def _blokbay_sync_method_name(self, coins):
        """ Name of the payment method at checkout with only the coins of the account (not when the merchant renamed it). """
        method = self.env.ref('payment_blokbay.payment_method_blokbay_crypto', raise_if_not_found=False)
        if not method:
            return
        default = 'Crypto (USDT, USDC, ETH, BTC, SOL)'
        try:
            auto = json.loads(self.sudo().blokbay_method_name_auto or '{}')
        except ValueError:
            auto = {}
        for code, _name in self.env['res.lang'].get_installed():
            current = method.with_context(lang=code).name or ''
            if current == default or current == auto.get(code):
                wanted = self._blokbay_only_my_coins(default, coins)
                if wanted != current:
                    method.sudo().with_context(lang=code).name = wanted
                auto[code] = wanted
        self.sudo().blokbay_method_name_auto = json.dumps(auto)

    @api.depends('code', 'blokbay_secret_key', 'blokbay_connect_result', 'blokbay_api_url')
    def _compute_blokbay_connect_html(self):
        for provider in self:
            provider.blokbay_connect_html = False
            provider.blokbay_connect_on = provider.blokbay_express_on = provider.blokbay_has_key = False
            if provider.code != 'blokbay' or not provider.id:
                continue
            on, express = provider._blokbay_server_status()
            provider.blokbay_connect_on = on
            sk = (provider.sudo().blokbay_secret_key or '').strip()
            provider.blokbay_has_key = bool(sk)
            provider.blokbay_express_on = on and express and not sk
            html = ''
            notice = provider._blokbay_message(provider.sudo().blokbay_connect_result or '')
            if notice:
                html += (f'<div id="blokbay-connect-result" data-result="{escape(provider.sudo().blokbay_connect_result)}" class="alert alert-{notice[0]}"'
                         f' role="status">{escape(notice[1])}</div>')
            if sk:
                acc = provider._blokbay_call('GET', '/api/v1/account', secret_key=sk)
                if acc.get('_code') == 200:
                    coins = [c for c in (acc.get('coins') or []) if c in ('USDT', 'USDC', 'ETH', 'BTC', 'SOL')]
                    if json.dumps(coins) != (provider.sudo().blokbay_coins or ''):
                        provider.sudo().blokbay_coins = json.dumps(coins)
                        provider._blokbay_sync_method_name(coins)
                html += provider._blokbay_status_panel(acc)
                if provider.sudo().blokbay_connected_email:
                    html += f'<p id="blokbay-connect-account">{escape(_("Blokbay account: %s", provider.sudo().blokbay_connected_email))}</p>'
            if on and not sk:
                html += (f'<h3>{escape(_("Connect with Blokbay in one click"))}</h3><p>{escape(_("Sign in to Blokbay (or create your account), confirm the wallet where you want to be paid and come back here: the keys and the payment notifications are set up for you. Nothing to copy."))}</p>')
            if not sk:
                html += (f'<p class="text-muted" id="blokbay-no-wallet"><strong>{escape(_("No wallet yet? Create one in 2 minutes."))}</strong> '
                         f'{escape(_("Do not use the deposit address of an exchange: use a wallet whose keys you hold."))} '
                         f'<a href="https://blokbay.com/guides/which-wallet-receive-crypto-payments-seller" target="_blank" rel="noopener noreferrer">{escape(_("Which wallet to choose"))}</a></p>')
            provider.blokbay_connect_html = html or False
