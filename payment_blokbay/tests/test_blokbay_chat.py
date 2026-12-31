# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, new_test_user, tagged

from odoo.addons.payment_blokbay import blokbay_chat


@tagged('post_install', '-at_install')
class TestBlokbayChat(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.provider = cls.env['payment.provider'].search([('code', '=', 'blokbay')], limit=1)
        cls.provider.write({'blokbay_chat_enabled': False, 'blokbay_chat_nickname': False, 'blokbay_chat_label': False})

    def test_nickname_rules(self):
        for value in ('Hillside_Ceramics', '@hillside_ceramics', ' https://chat.blokbay.com/@hillside_ceramics?x=1 ', 'chat.blokbay.com/%40hillside_ceramics/'):
            self.assertEqual(blokbay_chat.parse_nickname(value), 'hillside_ceramics')
        self.assertFalse(blokbay_chat.nickname_error('hillside_ceramics'))
        for value in ('', 'abc', 'a' * 33, '1hillside', 'hill__side', 'hillside_', 'hill side', 'https://evil.example/@hillside', '"><script>', 'hillside\n'):
            self.assertTrue(blokbay_chat.nickname_error(value), value)

    def test_wrong_nickname_is_refused(self):
        self.provider.blokbay_chat_nickname = '@Hillside_Ceramics'
        self.assertEqual(self.provider.blokbay_chat_nickname, 'hillside_ceramics')
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.provider.write({'blokbay_chat_nickname': 'hill side'})
        self.provider.invalidate_recordset()
        self.assertEqual(self.provider.blokbay_chat_nickname, 'hillside_ceramics')

    def test_button_on_pages(self):
        new_test_user(self.env, login='blokbay_chat_user', password='blokbay_chat_user', groups='base.group_portal')
        self.authenticate('blokbay_chat_user', 'blokbay_chat_user')
        page = '/my'
        self.assertNotIn('blokbay-chat-button', self.url_open(page).text)
        self.provider.blokbay_chat_nickname = 'hillside_ceramics'
        self.assertNotIn('blokbay-chat-button', self.url_open(page).text)
        self.provider.write({'blokbay_chat_enabled': True, 'blokbay_chat_label': 'Ask <b>us</b> & more'})
        text = self.url_open(page).text
        self.assertEqual(text.count('href="https://chat.blokbay.com/@hillside_ceramics"'), 1)
        self.assertIn('Ask us &amp; more', text)
        self.assertNotIn('blokbay-chat-button', self.url_open('/payment/status').text)
        self.provider.blokbay_chat_enabled = False
        self.assertNotIn('blokbay-chat-button', self.url_open(page).text)
