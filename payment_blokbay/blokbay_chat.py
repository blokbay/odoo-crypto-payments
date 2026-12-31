# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
"""Optional button that opens a private chat with the shop owner on Blokbay Chat. Off by default.

It is a plain link to https://chat.blokbay.com/@nickname: no script, no iframe, nothing loaded from another server, no request
sent from the shop or from the settings, no cookie. It does not touch payments or orders.
Written by scripts/chat-shared-sync.py from plugins/php-shared/blokbay_chat.py.tpl: do not edit here.
"""
import re
from html import escape

HOST = 'chat.blokbay.com'
LABEL_MAX = 40
LINK_RE = re.compile(r'^(?:https?://)?chat\.blokbay\.com/(?:@|%40)([^/?#]*)/?(?:[?#].*)?$', re.I)

# English is the key: the texts of the button in every language, those of the settings in the languages of this module.
I18N = {
    "it_IT": {
        "Message us privately": "Scrivici in privato",
        "The nickname is too short: at least 5 characters.": "Il nickname è troppo corto: almeno 5 caratteri.",
        "The nickname is too long: at most 32 characters.": "Il nickname è troppo lungo: al massimo 32 caratteri.",
        "The nickname must start with a letter.": "Il nickname deve iniziare con una lettera.",
        "The nickname cannot contain a double underscore or end with an underscore.": "Il nickname non può contenere due trattini bassi di seguito né finire con un trattino basso.",
        "Use only letters a-z, numbers and underscore, or paste your personal link: https://chat.blokbay.com/@yourname": "Usa solo lettere a-z, numeri e trattino basso, oppure incolla il tuo link personale: https://chat.blokbay.com/@yourname",
        "Private chat": "Chat privata",
        "You sign in with a crypto wallet": "Si entra con un wallet crypto",
        "(opens Blokbay Chat in a new tab)": "(apre Blokbay Chat in una nuova scheda)",
        "Our site has a button that opens a private chat with us on Blokbay Chat (chat.blokbay.com), a separate service with its own terms. The button is a plain link: it sets no cookies and sends nothing to Blokbay Chat until you follow it.": "Il nostro sito ha un pulsante che apre una chat privata con noi su Blokbay Chat (chat.blokbay.com), un servizio separato con le sue condizioni. Il pulsante è un semplice link: non imposta cookie e non invia nulla a Blokbay Chat finché non lo segui.",
        "Give your customers a private way to write to you. The button opens an end-to-end encrypted chat with you on Blokbay Chat: only you and your customer can read the messages.": "Offri ai clienti un modo riservato per scriverti. Il pulsante apre una chat con te su Blokbay Chat, cifrata end-to-end: solo tu e il cliente potete leggere i messaggi.",
        "The button is not on your site: it appears after you turn it on and save your nickname.": "Il pulsante non è sul tuo sito: compare quando lo accendi e salvi il tuo nickname.",
        "Not on Blokbay Chat yet?": "Non sei ancora su Blokbay Chat?",
        "Open %s in the browser where you have a crypto wallet such as MetaMask.": "Apri %s nel browser in cui hai un wallet crypto come MetaMask.",
        "Connect the wallet and sign in. No password, no email, no phone number: your wallet is your account. Signing in sends no transaction and costs nothing.": "Collega il wallet ed entra. Niente password, email o numero di telefono: il wallet è il tuo account. L'accesso non invia transazioni e non costa nulla.",
        "Choose your @nickname with care: each wallet has one, and it cannot be changed later. People who know it can see your wallet address in the chat, so you may prefer a wallet used only for your shop.": "Scegli con cura il tuo @nickname: ogni wallet ne ha uno e non si può cambiare dopo. Chi lo conosce può vedere nella chat l'indirizzo del tuo wallet, quindi potresti preferire un wallet usato solo per il negozio.",
        "Come back here, turn the button on, write the nickname below and save.": "Torna qui, accendi il pulsante, scrivi il nickname qui sotto e salva.",
        "So you do not miss a customer": "Per non perdere un cliente",
        "Turn on notifications in your Blokbay Chat profile, on the device you use most.": "Attiva le notifiche nel tuo profilo di Blokbay Chat, sul dispositivo che usi di più.",
        "The first message of each new customer arrives as a request. Accept it in the chat: until you do, you cannot reply.": "Il primo messaggio di ogni nuovo cliente arriva come richiesta. Accettala nella chat: finché non lo fai, non puoi rispondere.",
        "The button opens %s. We cannot check that a nickname exists: open the link once and make sure it is yours.": "Il pulsante apre %s. Non possiamo controllare che un nickname esista: apri il link una volta e verifica che sia il tuo.",
        "Customers can also send you USDC or USDT in the chat, from their wallet to yours. The chat does not hold the funds. The fee is 1% and is paid by the person who receives: you get 99%. Messages are private; payments are transactions on a public blockchain.": "I clienti possono anche inviarti USDC o USDT nella chat, dal loro wallet al tuo. La chat non custodisce i fondi. La commissione è l'1% ed è a carico di chi riceve: tu ricevi il 99%. I messaggi sono privati; i pagamenti sono transazioni su una blockchain pubblica.",
        "What Blokbay Chat stores": "Che cosa conserva Blokbay Chat",
        "Terms of use of Blokbay Chat": "Condizioni d'uso di Blokbay Chat",
        "Text for your privacy policy": "Testo per la tua informativa sulla privacy",
        "Nickname not saved.": "Nickname non salvato."
    },
    "fr_FR": {
        "Message us privately": "Écrivez-nous en privé",
        "Private chat": "Discussion privée",
        "You sign in with a crypto wallet": "Connexion avec un wallet crypto",
        "(opens Blokbay Chat in a new tab)": "(ouvre Blokbay Chat dans un nouvel onglet)"
    },
    "de_DE": {
        "Message us privately": "Schreib uns privat",
        "Private chat": "Privater Chat",
        "You sign in with a crypto wallet": "Anmeldung mit einer Krypto-Wallet",
        "(opens Blokbay Chat in a new tab)": "(öffnet Blokbay Chat in einem neuen Tab)"
    },
    "es_ES": {
        "Message us privately": "Escríbenos en privado",
        "Private chat": "Chat privado",
        "You sign in with a crypto wallet": "Se entra con un wallet cripto",
        "(opens Blokbay Chat in a new tab)": "(abre Blokbay Chat en una pestaña nueva)"
    },
    "pt_BR": {
        "Message us privately": "Fale conosco em particular",
        "Private chat": "Chat privado",
        "You sign in with a crypto wallet": "O acesso é feito com uma carteira cripto",
        "(opens Blokbay Chat in a new tab)": "(abre o Blokbay Chat em uma nova aba)"
    },
    "ru_RU": {
        "Message us privately": "Напишите нам лично",
        "Private chat": "Личный чат",
        "You sign in with a crypto wallet": "Вход через криптокошелёк",
        "(opens Blokbay Chat in a new tab)": "(открывает Blokbay Chat в новой вкладке)"
    },
    "zh_CN": {
        "Message us privately": "私下给我们留言",
        "Private chat": "私密聊天",
        "You sign in with a crypto wallet": "使用加密钱包登录",
        "(opens Blokbay Chat in a new tab)": "（在新标签页中打开 Blokbay Chat）"
    },
    "ja": {
        "Message us privately": "非公開でメッセージを送る",
        "Private chat": "非公開チャット",
        "You sign in with a crypto wallet": "暗号資産ウォレットでログインします",
        "(opens Blokbay Chat in a new tab)": "(Blokbay Chat を新しいタブで開きます)"
    },
    "hi_IN": {
        "Message us privately": "हमें निजी संदेश भेजें",
        "Private chat": "निजी चैट",
        "You sign in with a crypto wallet": "क्रिप्टो वॉलेट से साइन इन होता है",
        "(opens Blokbay Chat in a new tab)": "(Blokbay Chat नए टैब में खुलता है)"
    },
    "ko_KR": {
        "Message us privately": "비공개로 메시지 보내기",
        "Private chat": "비공개 채팅",
        "You sign in with a crypto wallet": "암호화폐 지갑으로 로그인합니다",
        "(opens Blokbay Chat in a new tab)": "(새 탭에서 Blokbay Chat 열기)"
    },
    "tr_TR": {
        "Message us privately": "Bize özelden yazın",
        "Private chat": "Özel sohbet",
        "You sign in with a crypto wallet": "Kripto cüzdanla giriş yapılır",
        "(opens Blokbay Chat in a new tab)": "(Blokbay Chat'i yeni sekmede açar)"
    },
    "id_ID": {
        "Message us privately": "Kirim pesan pribadi kepada kami",
        "Private chat": "Chat pribadi",
        "You sign in with a crypto wallet": "Masuk dengan dompet kripto",
        "(opens Blokbay Chat in a new tab)": "(membuka Blokbay Chat di tab baru)"
    },
    "ar": {
        "Message us privately": "راسلنا على انفراد",
        "Private chat": "محادثة خاصة",
        "You sign in with a crypto wallet": "الدخول بمحفظة عملات رقمية",
        "(opens Blokbay Chat in a new tab)": "(يفتح Blokbay Chat في علامة تبويب جديدة)"
    },
    "vi": {
        "Message us privately": "Nhắn tin riêng cho chúng tôi",
        "Private chat": "Trò chuyện riêng",
        "You sign in with a crypto wallet": "Đăng nhập bằng ví tiền mã hóa",
        "(opens Blokbay Chat in a new tab)": "(mở Blokbay Chat trong tab mới)"
    },
    "pl_PL": {
        "Message us privately": "Napisz do nas prywatnie",
        "Private chat": "Prywatny czat",
        "You sign in with a crypto wallet": "Logowanie portfelem krypto",
        "(opens Blokbay Chat in a new tab)": "(otwiera Blokbay Chat w nowej karcie)"
    }
}

# The fonts are those of the theme: nothing is loaded from other servers.
CSS = '.blokbay-chat-button-float{position:fixed;z-index:990;bottom:calc(var(--blokbay-chat-button-bottom,20px) + env(safe-area-inset-bottom,0px));max-width:calc(100vw - 32px);margin:0;padding:0}.blokbay-chat-button-float--right{right:calc(16px + env(safe-area-inset-right,0px))}.blokbay-chat-button-float--left{left:calc(16px + env(safe-area-inset-left,0px))}.blokbay-chat-button-float a.blokbay-chat-button{box-shadow:0 6px 22px rgba(0,0,0,.24)}a.blokbay-chat-button,a.blokbay-chat-button:visited{display:inline-flex;align-items:center;gap:11px;box-sizing:border-box;max-width:100%;min-height:48px;padding:9px 20px 9px 16px;border:1px solid #c8a96e;border-radius:28px;font-size:16px;line-height:1.25;font-weight:500;letter-spacing:normal;text-align:start;text-transform:none;text-decoration:none}a.blokbay-chat-button--dark,a.blokbay-chat-button--dark:visited{background:#080807;color:#f1ece1}a.blokbay-chat-button--light,a.blokbay-chat-button--light:visited{background:#fffdf8;color:#17130a}a.blokbay-chat-button:hover,a.blokbay-chat-button:active{text-decoration:none}a.blokbay-chat-button--dark:hover,a.blokbay-chat-button--dark:active,a.blokbay-chat-button--dark:focus{background:#1c1b17;color:#fff}a.blokbay-chat-button--light:hover,a.blokbay-chat-button--light:active,a.blokbay-chat-button--light:focus{background:#f4ecda;color:#17130a}a.blokbay-chat-button:focus-visible{outline:3px solid #fff;outline-offset:0;box-shadow:0 0 0 6px #17130a}.blokbay-chat-button__icon{flex:none;width:22px;height:22px}.blokbay-chat-button--dark .blokbay-chat-button__icon{color:#c8a96e}.blokbay-chat-button--light .blokbay-chat-button__icon{color:#7a5c1e}.blokbay-chat-button__text{display:block;min-width:0}.blokbay-chat-button__label,.blokbay-chat-button__note{display:block;overflow-wrap:anywhere}.blokbay-chat-button__note{margin-top:1px;font-size:12.5px;font-weight:400}.blokbay-chat-button--dark .blokbay-chat-button__note{color:#cfc7b5}.blokbay-chat-button--light .blokbay-chat-button__note{color:#5b523f}.blokbay-chat-button__sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap;border:0}@media (forced-colors:active){a.blokbay-chat-button:focus-visible{outline-color:Highlight}}@media print{.blokbay-chat-button-float{display:none}}'


def t(text, lang):
    """ Translate a text; `lang` is a code like it_IT. """
    for key, texts in I18N.items():
        if key[:2] == (lang or 'en')[:2].lower():
            return texts.get(text, text)
    return text


def parse_nickname(value):
    """ Turn "Name", "@name" or a pasted personal link into a plain lowercase nickname (not yet validated). """
    value = re.sub(r'^[\s\u200b\ufeff]+|[\s\u200b\ufeff]+$', '', value or '')
    match = LINK_RE.match(value)
    if match:
        value = match.group(1)
    elif value.startswith('@'):
        value = value[1:]
    return value.lower()


def nickname_error(nick):
    """ Check the shape of a nickname, with the rules of Blokbay Chat. No request is sent to find out whether it exists.

    :return: the reason in English (a key of I18N), empty when valid
    """
    if not re.fullmatch(r'[a-z0-9_]*', nick or ''):
        return 'Use only letters a-z, numbers and underscore, or paste your personal link: https://chat.blokbay.com/@yourname'
    if len(nick or '') < 5:
        return 'The nickname is too short: at least 5 characters.'
    if len(nick) > 32:
        return 'The nickname is too long: at most 32 characters.'
    if not 'a' <= nick[0] <= 'z':
        return 'The nickname must start with a letter.'
    if '__' in nick or nick.endswith('_'):
        return 'The nickname cannot contain a double underscore or end with an underscore.'
    return ''


def clean_label(value):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', '', value or '')).strip()[:LABEL_MAX].strip()


def link(nick):
    return '' if nickname_error(nick) else f'https://{HOST}/@{nick}'


def floating(nick, label, position, color, lang):
    """ Button fixed to a corner of the page, with its style. Empty without a valid nickname. """
    url = link(nick)
    if not url:
        return ''
    position = 'left' if position == 'left' else 'right'
    color = 'light' if color == 'light' else 'dark'
    return (
        f'<style>{CSS}</style><aside class="blokbay-chat-button-float blokbay-chat-button-float--{position}" aria-label="{escape(t("Private chat", lang))}">'
        f'<a class="blokbay-chat-button blokbay-chat-button--{color}" href="{escape(url)}" target="_blank" rel="noopener" referrerpolicy="no-referrer">'
        '<svg class="blokbay-chat-button__icon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true" focusable="false"><path d="M20 4H4a1 1 0 0 0-1 1v11a1 1 0 0 0 1 1h3v4l5-4h8a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1z"/><path d="M9.2 10.2h5.6v3.6H9.2zM10.3 10.2V8.9a1.7 1.7 0 0 1 3.4 0v1.3"/></svg>'
        f'<span class="blokbay-chat-button__text"><span class="blokbay-chat-button__label">{escape(clean_label(label) or t("Message us privately", lang))}</span>'
        f'<span class="blokbay-chat-button__note">{escape(t("You sign in with a crypto wallet", lang))}</span></span>'
        f'<span class="blokbay-chat-button__sr">{escape(t("(opens Blokbay Chat in a new tab)", lang))}</span></a></aside>'
    )


def _a(url, text):
    return f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(text)}</a>'


def intro(on, lang):
    """ What Blokbay Chat is and how to get a nickname, for the settings page. """
    def e(text):
        return escape(t(text, lang))
    html = '<p>' + e('Give your customers a private way to write to you. The button opens an end-to-end encrypted chat with you on Blokbay Chat: only you and your customer can read the messages.') + '</p>'
    if not on:
        html += '<p id="blokbay-chat-off"><strong>' + e('The button is not on your site: it appears after you turn it on and save your nickname.') + '</strong></p>'
    steps = [e('Open %s in the browser where you have a crypto wallet such as MetaMask.').replace('%s', _a('https://chat.blokbay.com/', HOST))] + [e(x) for x in (
        'Connect the wallet and sign in. No password, no email, no phone number: your wallet is your account. Signing in sends no transaction and costs nothing.',
        'Choose your @nickname with care: each wallet has one, and it cannot be changed later. People who know it can see your wallet address in the chat, so you may prefer a wallet used only for your shop.',
        'Come back here, turn the button on, write the nickname below and save.',
    )]
    notes = [e(x) for x in (
        'Turn on notifications in your Blokbay Chat profile, on the device you use most.',
        'The first message of each new customer arrives as a request. Accept it in the chat: until you do, you cannot reply.',
    )]
    return (
        html + '<div style="margin:14px 0;padding:10px 20px;border:1px solid #d5d5d5;border-left:4px solid #c8a96e"><h4>' + e('Not on Blokbay Chat yet?') + '</h4><ol>'
        + ''.join(f'<li>{x}</li>' for x in steps) + '</ol><h4>' + e('So you do not miss a customer') + '</h4><ul>' + ''.join(f'<li>{x}</li>' for x in notes) + '</ul></div>'
    )


def outro(on, nick, lang):
    """ Saved link, payments in the chat, privacy text (once the button is on) and links, for the end of the settings page. """
    def e(text):
        return escape(t(text, lang))
    url = link(nick)
    html = ''
    if url:
        html += '<p>' + e('The button opens %s. We cannot check that a nickname exists: open the link once and make sure it is yours.').replace('%s', _a(url, url)) + '</p>'
    html += '<p>' + e('Customers can also send you USDC or USDT in the chat, from their wallet to yours. The chat does not hold the funds. The fee is 1% and is paid by the person who receives: you get 99%. Messages are private; payments are transactions on a public blockchain.') + '</p>'
    if on:
        html += '<p id="blokbay-chat-privacy"><strong>' + e('Text for your privacy policy') + '</strong><br/>' + e('Our site has a button that opens a private chat with us on Blokbay Chat (chat.blokbay.com), a separate service with its own terms. The button is a plain link: it sets no cookies and sends nothing to Blokbay Chat until you follow it.') + '</p>'
    return html + '<p>' + _a('https://chat.blokbay.com/what-we-store', t('What Blokbay Chat stores', lang)) + ' &#183; ' + _a('https://chat.blokbay.com/terms', t('Terms of use of Blokbay Chat', lang)) + '</p>'
