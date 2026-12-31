# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import re

from markupsafe import Markup

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.http import request

from odoo.addons.payment_blokbay import blokbay_chat

# Never on the cart and checkout pages, nor where an order or an invoice is paid, nor on the login page of the back office.
CHAT_EXCLUDED_RE = re.compile(r'/shop/(cart|checkout|address|payment|confirm|extra_info|express)|/payment(/|$)|/web(/|$)|/my/(orders|invoices)/\d')
CHAT_FIELDS = ('blokbay_chat_enabled', 'blokbay_chat_nickname', 'blokbay_chat_label', 'blokbay_chat_position', 'blokbay_chat_color')


class PaymentProvider(models.Model):
    """ Optional chat button of the website (Blokbay Chat): off by default, apart from the payments. """
    _inherit = 'payment.provider'

    blokbay_chat_enabled = fields.Boolean(string="Show the chat button on my site", copy=False)
    blokbay_chat_nickname = fields.Char(string="Your nickname", copy=False)
    blokbay_chat_label = fields.Char(string="Button text", copy=False)
    blokbay_chat_position = fields.Selection([('right', "Bottom right corner"), ('left', "Bottom left corner")], string="Position", default='right')
    blokbay_chat_color = fields.Selection([('dark', "Dark"), ('light', "Light")], string="Blokbay Chat Color", default='dark')
    blokbay_chat_intro = fields.Html(compute='_compute_blokbay_chat_html', sanitize=False)
    blokbay_chat_outro = fields.Html(compute='_compute_blokbay_chat_html', sanitize=False)

    @api.depends('blokbay_chat_enabled', 'blokbay_chat_nickname')
    @api.depends_context('lang')
    def _compute_blokbay_chat_html(self):
        for provider in self:
            nick = blokbay_chat.parse_nickname(provider.blokbay_chat_nickname)
            on = provider.blokbay_chat_enabled and not blokbay_chat.nickname_error(nick)
            provider.blokbay_chat_intro = Markup(blokbay_chat.intro(on, self.env.lang))
            provider.blokbay_chat_outro = Markup(blokbay_chat.outro(on, nick, self.env.lang))

    def _blokbay_chat_clean(self, vals):
        """ A wrong nickname is refused with its reason, so the previous one stays. """
        if vals.get('blokbay_chat_nickname'):
            nick = blokbay_chat.parse_nickname(vals['blokbay_chat_nickname'])
            error = blokbay_chat.nickname_error(nick) if nick else ''
            if error:
                raise ValidationError(blokbay_chat.t('Nickname not saved.', self.env.lang) + ' ' + blokbay_chat.t(error, self.env.lang))
            vals = dict(vals, blokbay_chat_nickname=nick)
        if vals.get('blokbay_chat_label'):
            vals = dict(vals, blokbay_chat_label=blokbay_chat.clean_label(vals['blokbay_chat_label']))
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([self._blokbay_chat_clean(vals) for vals in vals_list])

    def write(self, vals):
        res = super().write(self._blokbay_chat_clean(vals))
        if any(name in vals for name in CHAT_FIELDS):
            self.env.registry.clear_cache()  # the website keeps whole pages in this cache
        return res

    @api.model
    def _blokbay_chat_button(self):
        """ HTML of the button for the current page, empty when it is off. """
        if not request or CHAT_EXCLUDED_RE.search(request.httprequest.path):
            return ''
        website = getattr(request, 'website', None)
        company = website.sudo().company_id if website else self.env.company
        provider = self.sudo().search([
            ('code', '=', 'blokbay'), ('blokbay_chat_enabled', '=', True), ('blokbay_chat_nickname', '!=', False), ('company_id', '=', company.id),
        ], limit=1)
        return Markup(blokbay_chat.floating(
            provider.blokbay_chat_nickname, provider.blokbay_chat_label, provider.blokbay_chat_position, provider.blokbay_chat_color, self.env.lang,
        )) if provider else ''
