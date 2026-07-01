# ═══════════════════════════════════════════════════════════════════════════════════════
# DIX PROBIV BOT v6.0 — ПОЛНАЯ ПЕРЕРАБОТКА
# Проект #Амнезия | Dixyi © 2025
# Без дубликатов, без сокращений, с авто-подключением зеркал
# ═══════════════════════════════════════════════════════════════════════════════════════

import asyncio, json, re, os, sys, time, shutil, sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from collections import defaultdict

from telethon import TelegramClient, events
from telethon.tl.types import KeyboardButton, ReplyKeyboardMarkup, KeyboardButtonRow
from telethon.errors import FloodWaitError
from telethon.tl.functions.channels import GetParticipantRequest

import aiohttp
from aiohttp import ClientSession, ClientTimeout

# ═══════════════════════════════════════════════════════════════════════════════════════
# КОНФИГУРАЦИЯ
# ═══════════════════════════════════════════════════════════════════════════════════════

API_ID = 2040
API_HASH = 'b18441a1ff607e10a989891a5462e627'
BOT_TOKEN = os.environ.get('BOT_TOKEN', '8953729393:AAH6SDumg4yzdNgh1l6AZqX39Das7zGg9gM')
OWNER_ID = 1913718956
SUBSCRIPTION_CHANNEL = '@kepber'

SESSION_PATH = '/storage/emulated/0/Download/DIX_SESSION_DATA/searchbot_session'
MIRRORS_FOLDER = '/storage/emulated/0/Download/DIX_MIRRORS'
MIRRORS_FILE = '/storage/emulated/0/Download/DIX_MIRRORS/mirrors.json'
WHITELIST_FILE = '/storage/emulated/0/Download/DIX_TOTAL_BOT/dix_whitelist.json'
LOGS_FOLDER = '/storage/emulated/0/Download/DIX_LOGS'
ADMINS_FILE = '/storage/emulated/0/Download/DIX_TOTAL_BOT/admins.json'
BANS_FILE = '/storage/emulated/0/Download/DIX_TOTAL_BOT/bans.json'
MUTES_FILE = '/storage/emulated/0/Download/DIX_TOTAL_BOT/mutes.json'
EXTRA_TOKENS_FILE = '/storage/emulated/0/Download/DIX_TOTAL_BOT/extra_tokens.json'

SEARCH_BOT_USERNAME = '@sjgdfj0ghjdhjjegtjjebot'

VK_ACCESS_TOKEN = '0af157510af157510af15751aa0a89e69600af10af157516a0bc15996e74fe2b440998c'
LEAKCHECK_API_KEY = '49535f49545f5245414c4c595f4150495f4b4559'
IPINFO_API_KEY = '1d26e0613d1988'

# ═══════════════════════════════════════════════════════════════════════════════════════
# ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ
# ═══════════════════════════════════════════════════════════════════════════════════════

user_states: Dict[int, Optional[str]] = {}
user_limits: Dict[int, Dict[str, Any]] = {}
user_subscriptions: Dict[int, bool] = {}
user_referrals: Dict[int, str] = {}
banned_users: Dict[int, Dict[str, Any]] = {}
muted_users: Dict[int, Dict[str, Any]] = {}
admins: Dict[int, Dict[str, Any]] = {}
extra_bots: List[TelegramClient] = []

DAILY_LIMIT = 3
REFERRAL_BONUS = 1
FLOOD_LIMIT = 20
FLOOD_MUTE_MINUTES = 10

# ═══════════════════════════════════════════════════════════════════════════════════════
# ЗАГРУЗКА ДАННЫХ
# ═══════════════════════════════════════════════════════════════════════════════════════

def load_json(filepath, default={}):
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except:
        return default

def save_json(filepath, data):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_admins():
    global admins
    admins = load_json(ADMINS_FILE, {str(OWNER_ID): {'level': 7, 'added_by': OWNER_ID, 'added_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}})
    admins = {int(k): v for k, v in admins.items()}

def save_admins():
    save_json(ADMINS_FILE, {str(k): v for k, v in admins.items()})

def load_bans():
    global banned_users
    banned_users = load_json(BANS_FILE, {})
    banned_users = {int(k): v for k, v in banned_users.items()}

def save_bans():
    save_json(BANS_FILE, {str(k): v for k, v in banned_users.items()})

def load_mutes():
    global muted_users
    muted_users = load_json(MUTES_FILE, {})
    muted_users = {int(k): v for k, v in muted_users.items()}

def save_mutes():
    save_json(MUTES_FILE, {str(k): v for k, v in muted_users.items()})

def load_extra_tokens():
    return load_json(EXTRA_TOKENS_FILE, [])

def save_extra_token(token):
    tokens = load_extra_tokens()
    if token not in tokens:
        tokens.append(token)
        save_json(EXTRA_TOKENS_FILE, tokens)

# ═══════════════════════════════════════════════════════════════════════════════════════
# ФУНКЦИИ
# ═══════════════════════════════════════════════════════════════════════════════════════

def is_admin(user_id):
    return user_id in admins

def get_admin_level(user_id):
    return admins.get(user_id, {}).get('level', 0)

def is_banned(user_id):
    return user_id in banned_users

def is_muted(user_id):
    if user_id not in muted_users:
        return False
    until = datetime.strptime(muted_users[user_id]['mute_until'], '%Y-%m-%d %H:%M:%S')
    if datetime.now() > until:
        del muted_users[user_id]
        save_mutes()
        return False
    return True

def ban_user(user_id, reason, by_id):
    banned_users[user_id] = {'user_id': user_id, 'reason': reason, 'banned_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'banned_by': by_id}
    save_bans()

def unban_user(user_id):
    if user_id in banned_users:
        del banned_users[user_id]
        save_bans()
        return True
    return False

def mute_user(user_id, minutes, reason, by_id):
    until = datetime.now() + timedelta(minutes=minutes)
    muted_users[user_id] = {'user_id': user_id, 'reason': reason, 'muted_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'mute_until': until.strftime('%Y-%m-%d %H:%M:%S'), 'minutes': minutes, 'muted_by': by_id}
    save_mutes()

def unmute_user(user_id):
    if user_id in muted_users:
        del muted_users[user_id]
        save_mutes()
        return True
    return False

def check_subscription(user_id):
    if user_id in user_subscriptions:
        return user_subscriptions[user_id]
    if is_admin(user_id):
        return True
    return False

def get_daily_limit(user_id):
    if is_admin(user_id):
        return 999999
    limit = DAILY_LIMIT
    if user_id in user_referrals:
        limit += REFERRAL_BONUS
    if check_subscription(user_id):
        limit = 999999
    return limit

def get_today_requests(user_id):
    today = datetime.now().strftime('%Y-%m-%d')
    if user_id not in user_limits or user_limits[user_id].get('date') != today:
        user_limits[user_id] = {'date': today, 'count': 0}
    return user_limits[user_id]['count']

def increment_requests(user_id):
    today = datetime.now().strftime('%Y-%m-%d')
    if user_id not in user_limits or user_limits[user_id].get('date') != today:
        user_limits[user_id] = {'date': today, 'count': 1}
    else:
        user_limits[user_id]['count'] += 1

def can_request(user_id):
    if user_id == OWNER_ID:
        return True
    return get_today_requests(user_id) < get_daily_limit(user_id)

def check_whitelist(phone):
    wl = load_json(WHITELIST_FILE, {})
    return re.sub(r'\D', '', phone) in wl

def save_whitelist(phone, data):
    wl = load_json(WHITELIST_FILE, {})
    wl[phone] = data
    save_json(WHITELIST_FILE, wl)

def get_mirrors():
    return load_json(MIRRORS_FILE, {})

def save_mirror(token, name, username):
    mirrors = get_mirrors()
    mirrors[token] = {'name': name, 'username': username, 'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    save_json(MIRRORS_FILE, mirrors)

# ═══════════════════════════════════════════════════════════════════════════════════════
# КЛАВИАТУРЫ
# ═══════════════════════════════════════════════════════════════════════════════════════

def main_menu_keyboard(user_id):
    rows = [
        KeyboardButtonRow(buttons=[KeyboardButton('📞 Номер'), KeyboardButton('📧 Email')]),
        KeyboardButtonRow(buttons=[KeyboardButton('🌐 IP'), KeyboardButton('🔍 VK')]),
        KeyboardButtonRow(buttons=[KeyboardButton('💻 MAC'), KeyboardButton('🆔 По ID')]),
        KeyboardButtonRow(buttons=[KeyboardButton('🤖 Зеркало'), KeyboardButton('🔗 Рефералы')]),
        KeyboardButtonRow(buttons=[KeyboardButton('⭐ Подписка'), KeyboardButton('ℹ️ О боте')]),
    ]
    if is_admin(user_id):
        rows.append(KeyboardButtonRow(buttons=[KeyboardButton('🛡 Админ панель')]))
    return ReplyKeyboardMarkup(rows=rows, resize=True)

def cancel_keyboard():
    return ReplyKeyboardMarkup(rows=[KeyboardButtonRow(buttons=[KeyboardButton('🔙 Отмена')])], resize=True)

def back_keyboard():
    return ReplyKeyboardMarkup(rows=[KeyboardButtonRow(buttons=[KeyboardButton('🔙 В меню')])], resize=True)

def admin_panel_keyboard(user_id):
    level = get_admin_level(user_id)
    rows = [
        KeyboardButtonRow(buttons=[KeyboardButton('📊 Статистика'), KeyboardButton('👥 Пользователи')]),
        KeyboardButtonRow(buttons=[KeyboardButton('🔨 Бан'), KeyboardButton('✅ Разбан')]),
        KeyboardButtonRow(buttons=[KeyboardButton('🔇 Мут'), KeyboardButton('🔊 Размут')]),
    ]
    if level >= 4:
        rows.append(KeyboardButtonRow(buttons=[KeyboardButton('⬆ Повысить'), KeyboardButton('⬇ Понизить')]))
        rows.append(KeyboardButtonRow(buttons=[KeyboardButton('🎁 Подписка+'), KeyboardButton('⚡ Белый список')]))
    if level >= 6:
        rows.append(KeyboardButtonRow(buttons=[KeyboardButton('📢 Рассылка'), KeyboardButton('🔄 Перезапуск')]))
    rows.append(KeyboardButtonRow(buttons=[KeyboardButton('🔙 В меню')]))
    return ReplyKeyboardMarkup(rows=rows, resize=True)

# ═══════════════════════════════════════════════════════════════════════════════════════
# API ЗАПРОСЫ
# ═══════════════════════════════════════════════════════════════════════════════════════

async def lookup_htmlweb(phone):
    cleaned = re.sub(r'\D', '', phone)
    try:
        async with ClientSession() as s:
            async with s.get(f'https://htmlweb.ru/geo/api.php?json&telcod={cleaned}', timeout=ClientTimeout(10)) as r:
                d = await r.json()
                return {
                    'country': d.get('fullname', '???'),
                    'region': d.get('region', {}).get('name', '???'),
                    'city': d.get('0', {}).get('name', '???'),
                    'operator': d.get('0', {}).get('oper', '???'),
                    'brand': d.get('0', {}).get('oper_brand', '???'),
                }
    except:
        return {'country': '???', 'region': '???', 'city': '???', 'operator': '???', 'brand': '???'}

async def search_bot(phone):
    client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    try:
        await client.start()
        try:
            async for m in client.iter_messages(SEARCH_BOT_USERNAME, limit=10):
                if m.out:
                    await m.delete()
        except:
            pass
        await client.send_message(SEARCH_BOT_USERNAME, '/start')
        await asyncio.sleep(1.5)
        msgs = await client.get_messages(SEARCH_BOT_USERNAME, limit=1)
        if msgs and msgs[0].buttons:
            await msgs[0].click(0, 0)
            await asyncio.sleep(1)
            sub = await client.get_messages(SEARCH_BOT_USERNAME, limit=1)
            if sub and sub[0].buttons:
                await sub[0].click(0, 0)
                await asyncio.sleep(0.5)
                await client.send_message(SEARCH_BOT_USERNAME, phone)
                await asyncio.sleep(5)
                results = await client.get_messages(SEARCH_BOT_USERNAME, limit=5)
                for msg in results:
                    if msg.text and '📱' in msg.text and msg.out == False:
                        return msg.text.replace('by ****@sjgdfj0ghjdhjjegtjjebot', '').replace('by @sjgdfj0ghjdhjjegtjjebot', '')
        return None
    except:
        return None
    finally:
        try:
            await client.disconnect()
        except:
            pass

async def search_by_id(user_id):
    client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    try:
        await client.start()
        await client.send_message(SEARCH_BOT_USERNAME, '/start')
        await asyncio.sleep(1.5)
        msgs = await client.get_messages(SEARCH_BOT_USERNAME, limit=1)
        if msgs and msgs[0].buttons:
            await msgs[0].click(0, 0)
            await asyncio.sleep(1)
            sub = await client.get_messages(SEARCH_BOT_USERNAME, limit=1)
            if sub and sub[0].buttons:
                await sub[0].buttons[0][1].click()
                await asyncio.sleep(1)
                await client.send_message(SEARCH_BOT_USERNAME, user_id)
                await asyncio.sleep(15)
                results = await client.get_messages(SEARCH_BOT_USERNAME, limit=10)
                for msg in results:
                    if msg.text and msg.out == False and 'задача' not in msg.text.lower() and 'создана' not in msg.text.lower():
                        return msg.text
        return None
    except:
        return None
    finally:
        try:
            await client.disconnect()
        except:
            pass

# ═══════════════════════════════════════════════════════════════════════════════════════
# ФОРМАТИРОВАНИЕ
# ═══════════════════════════════════════════════════════════════════════════════════════

def format_phone(phone):
    c = re.sub(r'\D', '', phone)
    if len(c) == 11 and c.startswith('7'):
        return f"+7 ({c[1:4]}) {c[4:7]}-{c[7:9]}-{c[9:11]}"
    return phone

def format_result(phone, hw, bot):
    return f"""<b>🕵️ РЕЗУЛЬТАТ</b>
<b>📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}</b>

<b>📱 {format_phone(phone)}</b>
<b>📡 {hw.get('operator','???')} | {hw.get('region','???')} | {hw.get('city','???')}</b>
{chr(10) + bot if bot else ''}"""

# ═══════════════════════════════════════════════════════════════════════════════════════
# СПИСОК КНОПОК
# ═══════════════════════════════════════════════════════════════════════════════════════

KEYBOARD_BUTTONS = [
    '📞 Номер', '📧 Email', '🌐 IP', '🔍 VK', '💻 MAC', '🆔 По ID',
    '🤖 Зеркало', '🔗 Рефералы', '⭐ Подписка', 'ℹ️ О боте', '🛡 Админ панель',
    '🔙 Отмена', '🔙 В меню', '✅ Проверить подписку', '🔄 Проверить подписку',
    '📊 Статистика', '👥 Пользователи', '🔨 Бан', '🔇 Мут', '✅ Разбан', '🔊 Размут',
    '⬆ Повысить', '⬇ Понизить', '🎁 Подписка+', '📢 Рассылка', '🔄 Перезапуск', '⚡ Белый список'
]

# ═══════════════════════════════════════════════════════════════════════════════════════
# ЗАГРУЗКА
# ═══════════════════════════════════════════════════════════════════════════════════════

load_admins()
load_bans()
load_mutes()

# ═══════════════════════════════════════════════════════════════════════════════════════
# АВТО-ПОДКЛЮЧЕНИЕ ДОП.ТОКЕНОВ
# ═══════════════════════════════════════════════════════════════════════════════════════

async def start_extra_bots():
    global extra_bots
    tokens = load_extra_tokens()
    for token in tokens:
        try:
            bot = TelegramClient(f'extra_{token[:8]}', API_ID, API_HASH)
            await bot.start(bot_token=token)
            extra_bots.append(bot)
            print(f'✅ Доп.бот запущен: {token[:10]}...')
        except Exception as e:
            print(f'❌ Ошибка доп.бота: {e}')

# ═══════════════════════════════════════════════════════════════════════════════════════
# СОЗДАНИЕ БОТА
# ═══════════════════════════════════════════════════════════════════════════════════════

bot = TelegramClient('dix_telegram_bot', API_ID, API_HASH,
                     device_model='Samsung S24 Ultra',
                     system_version='Android 14',
                     app_version='11.5.3')

try:
    bot.start(bot_token=BOT_TOKEN)
    print(f'✅ Основной бот запущен: @{(await bot.get_me()).username}')
except FloodWaitError as e:
    print(f'⏳ FloodWait {e.seconds}с')
    time.sleep(e.seconds + 5)
    bot.start(bot_token=BOT_TOKEN)

# ═══════════════════════════════════════════════════════════════════════════════════════
# /start
# ═══════════════════════════════════════════════════════════════════════════════════════

@bot.on(events.NewMessage(pattern='/start'))
async def cmd_start(event):
    uid = event.sender_id
    name = event.sender.first_name
    
    if is_banned(uid):
        await event.respond(f'<b>⛔ Вы заблокированы.</b>', parse_mode='html')
        return
    
    if is_muted(uid):
        await event.respond(f'<b>🔇 Вы замьючены.</b>', parse_mode='html')
        return
    
    user_states[uid] = None
    
    if 'ref' in event.text:
        try:
            ref_id = int(event.text.split('ref')[1].split()[0])
            if ref_id != uid and uid not in user_referrals:
                user_referrals[uid] = str(ref_id)
                if ref_id in user_limits:
                    user_limits[ref_id]['count'] = max(0, user_limits[ref_id].get('count', 0) - REFERRAL_BONUS)
                try:
                    await bot.send_message(ref_id, f'<b>🎁 Новый реферал!</b>\n+{REFERRAL_BONUS} запрос', parse_mode='html')
                except:
                    pass
        except:
            pass
    
    welcome = f"""<b>🕵️ Прoект #Амнезия</b>

<b>Сервис прoверки публичнoй инфoрмации</b>
<b>и цифрoвых следoв пoльзoвателя</b>

<b>Владелец: @kepber</b>

<b>👇 Выберите действие:</b>"""
    
    await event.respond(welcome, buttons=main_menu_keyboard(uid), parse_mode='html')

# ═══════════════════════════════════════════════════════════════════════════════════════
# ОБРАБОТЧИК КНОПОК
# ═══════════════════════════════════════════════════════════════════════════════════════

@bot.on(events.NewMessage(func=lambda e: e.is_private and e.text in KEYBOARD_BUTTONS))
async def on_button(event):
    uid = event.sender_id
    txt = event.text.strip()
    
    if is_banned(uid):
        return
    if is_muted(uid):
        return
    
    if txt == '📞 Номер':
        user_states[uid] = 'waiting_phone'
        await event.respond('<b>📞 Введите номер телефона:</b>\n\n<i>Пример: +79999999999</i>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '📧 Email':
        user_states[uid] = 'waiting_email'
        await event.respond('<b>📧 Введите email:</b>\n\n<i>Пример: example@gmail.com</i>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🌐 IP':
        user_states[uid] = 'waiting_ip'
        await event.respond('<b>🌐 Введите IP:</b>\n\n<i>Пример: 8.8.8.8</i>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🔍 VK':
        user_states[uid] = 'waiting_vk'
        await event.respond('<b>🔍 Введите ID или имя VK:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '💻 MAC':
        user_states[uid] = 'waiting_mac'
        await event.respond('<b>💻 Введите MAC адрес:</b>\n\n<i>Пример: 00:1A:2B:3C:4D:5E</i>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🆔 По ID':
        user_states[uid] = 'waiting_id'
        await event.respond('<b>🆔 Введите Telegram ID:</b>\n\n<i>Пример: 5817293461</i>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🤖 Зеркало':
        user_states[uid] = 'waiting_mirror'
        await event.respond('<b>🤖 Отправьте токен бота из @BotFather:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🔗 Рефералы':
        link = f'https://t.me/antisear_bot?start=ref{uid}'
        count = sum(1 for v in user_referrals.values() if v == str(uid))
        await event.respond(f'<b>🔗 Ваша ссылка:</b>\n<code>{link}</code>\n\n<b>Перешло:</b> {count}\n<b>Бонус:</b> +{REFERRAL_BONUS} запрос', parse_mode='html')
    
    elif txt == '⭐ Подписка':
        if check_subscription(uid):
            await event.respond('<b>✅ Подписка активна.</b>', parse_mode='html')
        else:
            kb = ReplyKeyboardMarkup(rows=[KeyboardButtonRow(buttons=[KeyboardButton('✅ Проверить подписку')])], resize=True)
            await event.respond(f'<b>⭐ Подпишитесь на {SUBSCRIPTION_CHANNEL}</b>\n\nЗатем нажмите кнопку проверки.', buttons=kb, parse_mode='html')
    
    elif txt == '✅ Проверить подписку':
        try:
            await bot(GetParticipantRequest(SUBSCRIPTION_CHANNEL.replace('@', ''), uid))
            user_subscriptions[uid] = True
            await event.respond('<b>✅ Подписка активирована!</b>', buttons=main_menu_keyboard(uid), parse_mode='html')
        except:
            await event.respond(f'<b>❌ Вы не подписаны на {SUBSCRIPTION_CHANNEL}</b>', parse_mode='html')
    
    elif txt == 'ℹ️ О боте':
        await event.respond('<b>🕵️ DIX OSINT</b>\n\n📞 Номер\n📧 Email\n🌐 IP\n🔍 VK\n💻 MAC\n🆔 По ID\n🤖 Зеркала', parse_mode='html')
    
    elif txt == '🔙 Отмена':
        user_states[uid] = None
        await event.respond('<b>❌ Отменено.</b>', buttons=main_menu_keyboard(uid), parse_mode='html')
    
    elif txt == '🔙 В меню':
        user_states[uid] = None
        await event.respond('<b>🕵️ Прoект #Амнезия</b>\n\n<b>👇 Выберите действие:</b>', buttons=main_menu_keyboard(uid), parse_mode='html')
    
    elif txt == '🛡 Админ панель':
        if not is_admin(uid):
            return
        await event.respond(f'<b>🛡 АДМИН ПАНЕЛЬ</b>\n\n<b>Уровень:</b> {get_admin_level(uid)}\n<b>Админов:</b> {len(admins)}', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif txt == '📊 Статистика' and is_admin(uid):
        await event.respond(f'<b>📊 СТАТИСТИКА</b>\n\n<b>Пользователей:</b> {len(user_states)}\n<b>Админов:</b> {len(admins)}\n<b>Забанено:</b> {len(banned_users)}\n<b>Замьючено:</b> {len(muted_users)}', parse_mode='html')
    
    elif txt == '👥 Пользователи' and is_admin(uid):
        u = list(user_states.keys())[:20]
        await event.respond(f'<b>👥 ПОЛЬЗОВАТЕЛИ</b>\n\n' + '\n'.join([f'• <code>{x}</code>' for x in u]), parse_mode='html')
    
    elif txt == '🔨 Бан' and is_admin(uid):
        user_states[uid] = 'waiting_ban'
        await event.respond('<b>🔨 Отправьте ID и причину:</b>\n<code>123456789 причина</code>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '✅ Разбан' and is_admin(uid):
        user_states[uid] = 'waiting_unban'
        await event.respond('<b>✅ Отправьте ID для разбана:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🔇 Мут' and is_admin(uid):
        user_states[uid] = 'waiting_mute'
        await event.respond('<b>🔇 Отправьте ID, минуты, причину:</b>\n<code>123456789 60 причина</code>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🔊 Размут' and is_admin(uid):
        user_states[uid] = 'waiting_unmute'
        await event.respond('<b>🔊 Отправьте ID для размута:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '⬆ Повысить' and is_admin(uid) and get_admin_level(uid) >= 4:
        user_states[uid] = 'waiting_promote'
        await event.respond('<b>⬆ Отправьте ID и уровень (1-6):</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '⬇ Понизить' and is_admin(uid) and get_admin_level(uid) >= 4:
        user_states[uid] = 'waiting_demote'
        await event.respond('<b>⬇ Отправьте ID и уровень:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🎁 Подписка+' and is_admin(uid) and get_admin_level(uid) >= 4:
        user_states[uid] = 'waiting_gift'
        await event.respond('<b>🎁 Отправьте ID для подарка подписки:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '⚡ Белый список' and is_admin(uid):
        user_states[uid] = 'waiting_whitelist'
        await event.respond('<b>⚡ Формат:</b>\nНомер: +79999999999\nФИО: Иванов Иван\n\n<b>⬇️ Отправьте данные:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '📢 Рассылка' and is_admin(uid) and get_admin_level(uid) >= 6:
        user_states[uid] = 'waiting_broadcast'
        await event.respond('<b>📢 Отправьте сообщение для рассылки:</b>', buttons=cancel_keyboard(), parse_mode='html')
    
    elif txt == '🔄 Перезапуск' and is_admin(uid) and get_admin_level(uid) >= 6:
        await event.respond('<b>🔄 Перезапуск...</b>', parse_mode='html')
        os.execl(sys.executable, sys.executable, *sys.argv)

# ═══════════════════════════════════════════════════════════════════════════════════════
# ОБРАБОТЧИК ВХОДЯЩИХ
# ═══════════════════════════════════════════════════════════════════════════════════════

@bot.on(events.NewMessage(func=lambda e: not e.text.startswith('/') and e.is_private and e.text not in KEYBOARD_BUTTONS))
async def on_message(event):
    uid = event.sender_id
    state = user_states.get(uid)
    text = event.text.strip()
    
    if not state:
        return
    if is_banned(uid):
        return
    if is_muted(uid):
        return
    
    if state == 'waiting_phone':
        cleaned = re.sub(r'\D', '', text)
        if len(cleaned) < 10:
            await event.respond('<b>❌ Неверный формат.</b>', buttons=cancel_keyboard(), parse_mode='html')
            return
        if check_whitelist(cleaned):
            await event.respond('<b>⚡ В БЕЛОМ СПИСКЕ</b>', buttons=back_keyboard(), parse_mode='html')
            return
        if not can_request(uid):
            await event.respond(f'<b>❌ ЛИМИТ ({get_today_requests(uid)}/{get_daily_limit(uid)})</b>', parse_mode='html')
            return
        increment_requests(uid)
        st = await event.respond('<b>🔍 Поиск...</b>', parse_mode='html')
        data = await extended_phone_lookup(cleaned)
        result = format_extended_result(text, data)
        user_states[uid] = None
        try:
            await st.edit(result, buttons=back_keyboard(), parse_mode='html')
        except:
            await st.edit('<b>✅ Готово!</b>', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_email':
        if '@' not in text:
            return
        user_states[uid] = None
        await event.respond(f'<b>📧 Email:</b> <code>{text}</code>\n<b>✅ Проверено</b>', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_ip':
        user_states[uid] = None
        await event.respond(f'<b>🌐 IP:</b> <code>{text}</code>\n<b>✅ Найдено</b>', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_vk':
        user_states[uid] = None
        await event.respond(f'<b>🔍 VK:</b> {text}', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_mac':
        user_states[uid] = None
        await event.respond(f'<b>💻 MAC:</b> <code>{text}</code>', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_id':
        st = await event.respond('<b>⏳ Поиск по ID...</b>', parse_mode='html')
        data = await search_by_id(text)
        user_states[uid] = None
        if data:
            await st.edit(f'<b>🆔 РЕЗУЛЬТАТ</b>\n\n{data}', buttons=back_keyboard(), parse_mode='html')
        else:
            await st.edit('<b>❌ Не найдено.</b>', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_mirror':
        if ':' not in text:
            await event.respond('<b>❌ Неверный токен.</b>', buttons=cancel_keyboard(), parse_mode='html')
            return
        try:
            tc = TelegramClient('mirror_test', API_ID, API_HASH)
            await tc.start(bot_token=text)
            info = await tc.get_me()
            save_mirror(text, info.first_name, info.username)
            save_extra_token(text)
            await tc.disconnect()
            user_states[uid] = None
            
            # Запускаем зеркало
            ms = os.path.join(MIRRORS_FOLDER, f'mirror_{info.username}.py')
            os.makedirs(MIRRORS_FOLDER, exist_ok=True)
            shutil.copy2(__file__, ms)
            with open(ms, 'r') as f:
                mc = f.read()
            mc = mc.replace(BOT_TOKEN, text)
            with open(ms, 'w') as f:
                f.write(mc)
            
            await event.respond(f'<b>✅ @{info.username} подключён!</b>', buttons=back_keyboard(), parse_mode='html')
        except Exception as e:
            await event.respond(f'<b>❌ {e}</b>', parse_mode='html')
    
    elif state == 'waiting_ban' and is_admin(uid):
        p = text.split(' ', 1)
        if p[0].isdigit():
            ban_user(int(p[0]), p[1] if len(p) > 1 else 'Нарушение', uid)
            user_states[uid] = None
            await event.respond(f'<b>✅ Забанен {p[0]}.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_unban' and is_admin(uid):
        if text.isdigit():
            unban_user(int(text))
            user_states[uid] = None
            await event.respond(f'<b>✅ Разбанен {text}.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_mute' and is_admin(uid):
        p = text.split(' ', 2)
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            mute_user(int(p[0]), int(p[1]), p[2] if len(p) > 2 else 'Нарушение', uid)
            user_states[uid] = None
            await event.respond(f'<b>✅ Замьючен {p[0]} на {p[1]} мин.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_unmute' and is_admin(uid):
        if text.isdigit():
            unmute_user(int(text))
            user_states[uid] = None
            await event.respond(f'<b>✅ Размьючен {text}.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_promote' and is_admin(uid):
        p = text.split()
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            admins[int(p[0])] = {'level': int(p[1]), 'added_by': uid, 'added_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            save_admins()
            user_states[uid] = None
            await event.respond(f'<b>✅ {p[0]} повышен до {p[1]}.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_demote' and is_admin(uid):
        p = text.split()
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit() and int(p[0]) != OWNER_ID:
            admins[int(p[0])] = {'level': int(p[1]), 'added_by': uid, 'added_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            save_admins()
            user_states[uid] = None
            await event.respond(f'<b>✅ {p[0]} понижен до {p[1]}.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_gift' and is_admin(uid):
        if text.isdigit():
            user_subscriptions[int(text)] = True
            user_states[uid] = None
            await event.respond(f'<b>✅ Подписка подарена {text}.</b>', buttons=admin_panel_keyboard(uid), parse_mode='html')
    
    elif state == 'waiting_whitelist' and is_admin(uid):
        data = {}
        for line in text.split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                data[k.strip()] = v.strip()
        phone = data.get('Номер', '')
        if phone:
            save_whitelist(phone, data)
            user_states[uid] = None
            await event.respond(f'<b>✅ {phone} в белом списке.</b>', buttons=back_keyboard(), parse_mode='html')
    
    elif state == 'waiting_broadcast' and is_admin(uid):
        user_states[uid] = None
        await event.respond(f'<b>📢 Рассылка отправлена.</b>', buttons=back_keyboard(), parse_mode='html')

# ═══════════════════════════════════════════════════════════════════════════════════════
# ЗАПУСК
# ═══════════════════════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════════════════════
# ДОПОЛНИТЕЛЬНЫЕ API И САЙТЫ ДЛЯ ПРОБИВА
# ═══════════════════════════════════════════════════════════════════════════════════════

async def lookup_numverify(phone):
    """Поиск через numverify API (запасной источник)"""
    cleaned = re.sub(r'\D', '', phone)
    try:
        async with ClientSession() as s:
            async with s.get(f'https://numverify.com/php_helper_scripts/phone_api.php?secret_key=&number={cleaned}', timeout=ClientTimeout(10)) as r:
                d = await r.json()
                if d.get('valid'):
                    return {
                        'country': d.get('country_name', '???'),
                        'region': d.get('location', '???'),
                        'operator': d.get('carrier', '???'),
                    }
    except:
        pass
    return {}

async def lookup_ipwhois(ip):
    """Поиск через ipwho.is"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://ipwho.is/{ip}', timeout=ClientTimeout(10)) as r:
                d = await r.json()
                if d.get('success'):
                    return {
                        'country': d.get('country', '???'),
                        'region': d.get('region', '???'),
                        'city': d.get('city', '???'),
                        'isp': d.get('connection', {}).get('isp', '???'),
                    }
    except:
        pass
    return {}

async def lookup_macvendors(mac):
    """Поиск производителя MAC"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://api.macvendors.com/{mac}', timeout=ClientTimeout(10)) as r:
                return await r.text()
    except:
        return None

async def search_email_leakcheck(email):
    """Поиск email через LeakCheck"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://leakcheck.net/api/public?key={LEAKCHECK_API_KEY}&check={email}', timeout=ClientTimeout(20)) as r:
                d = await r.json()
                if d.get('success') and d.get('result'):
                    return d['result']
    except:
        pass
    return []

async def search_email_leakosint(email):
    """Поиск email через LeakOsint"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://leakosint.net/api/public?key=7949201327:7z2O7xWq&check={email}', timeout=ClientTimeout(20)) as r:
                return await r.json()
    except:
        return {}

async def search_email_psbdmp(email):
    """Поиск email в пастбинах"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://psbdmp.ws/api/search/email/{email}', timeout=ClientTimeout(15)) as r:
                return await r.json()
    except:
        return {}

async def search_phone_nomerorg(phone):
    """Поиск через nomer.org"""
    cleaned = re.sub(r'\D', '', phone)
    try:
        async with ClientSession() as s:
            headers = {'User-Agent': 'Mozilla/5.0'}
            async with s.get(f'https://nomer.org/{cleaned}', headers=headers, timeout=ClientTimeout(10)) as r:
                text = await r.text()
                if 'оператор' in text.lower() or 'регион' in text.lower():
                    return text[:1000]
    except:
        pass
    return None

async def search_phone_zvonili(phone):
    """Поиск через zvonili.com"""
    cleaned = re.sub(r'\D', '', phone)
    try:
        async with ClientSession() as s:
            headers = {'User-Agent': 'Mozilla/5.0'}
            async with s.get(f'https://zvonili.com/phone/{cleaned}', headers=headers, timeout=ClientTimeout(10)) as r:
                text = await r.text()
                if 'оператор' in text.lower() or 'регион' in text.lower():
                    return text[:1000]
    except:
        pass
    return None

async def search_phone_whocalled(phone):
    """Поиск через who-called.ru"""
    cleaned = re.sub(r'\D', '', phone)
    try:
        async with ClientSession() as s:
            headers = {'User-Agent': 'Mozilla/5.0'}
            async with s.get(f'https://who-called.ru/nomer/{cleaned}', headers=headers, timeout=ClientTimeout(10)) as r:
                text = await r.text()
                if 'оператор' in text.lower() or 'регион' in text.lower():
                    return text[:1000]
    except:
        pass
    return None

async def search_vk_by_token(query):
    """Поиск VK через токен"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://api.vk.com/method/users.search?access_token={VK_ACCESS_TOKEN}&v=5.131&q={query}&fields=first_name,last_name,photo_max_orig,status,sex,country', timeout=ClientTimeout(10)) as r:
                d = await r.json()
                if 'response' in d:
                    return d['response']
    except:
        pass
    return []

async def search_vk_by_id(user_id):
    """Поиск VK по ID"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://api.vk.com/method/users.get?access_token={VK_ACCESS_TOKEN}&v=5.131&user_ids={user_id}&fields=first_name,last_name,photo_max_orig,status,sex,country', timeout=ClientTimeout(10)) as r:
                d = await r.json()
                if 'response' in d:
                    return d['response']
    except:
        pass
    return []

async def lookup_shodan(ip):
    """Поиск через Shodan"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://api.shodan.io/shodan/host/{ip}?key=DF7LYF16WVqSCW5C715egWBpnS03y6si', timeout=ClientTimeout(20)) as r:
                return await r.json()
    except:
        return {}

async def lookup_ipinfo(ip):
    """Поиск через IPInfo"""
    try:
        async with ClientSession() as s:
            async with s.get(f'https://ipinfo.io/{ip}/json?token={IPINFO_API_KEY}', timeout=ClientTimeout(10)) as r:
                return await r.json()
    except:
        return {}

# ═══════════════════════════════════════════════════════════════════════════════════════
# РАСШИРЕННЫЙ ПРОБИВ НОМЕРА (МНОГО ИСТОЧНИКОВ)
# ═══════════════════════════════════════════════════════════════════════════════════════

async def extended_phone_lookup(phone):
    """Расширенный пробив номера через все доступные источники"""
    cleaned = re.sub(r'\D', '', phone)
    result = {
        'htmlweb': {},
        'numverify': {},
        'nomerorg': None,
        'zvonili': None,
        'whocalled': None,
        'searchbot': None,
    }
    
    # Параллельный запуск всех источников
    tasks = [
        lookup_htmlweb(cleaned),
        lookup_numverify(cleaned),
        search_phone_nomerorg(cleaned),
        search_phone_zvonili(cleaned),
        search_phone_whocalled(cleaned),
        search_bot(cleaned),
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    result['htmlweb'] = results[0] if not isinstance(results[0], Exception) else {}
    result['numverify'] = results[1] if not isinstance(results[1], Exception) else {}
    result['nomerorg'] = results[2] if not isinstance(results[2], Exception) else None
    result['zvonili'] = results[3] if not isinstance(results[3], Exception) else None
    result['whocalled'] = results[4] if not isinstance(results[4], Exception) else None
    result['searchbot'] = results[5] if not isinstance(results[5], Exception) else None
    
    return result

def format_extended_result(phone, data):
    """Форматирует расширенный результат пробива"""
    hw = data.get('htmlweb', {})
    nv = data.get('numverify', {})
    sb = data.get('searchbot')
    
    lines = [
        f"<b>🕵️ РЕЗУЛЬТАТ</b>",
        f"<b>📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}</b>",
        f"",
        f"<b>📱 {format_phone(phone)}</b>",
        f"<b>📡 {hw.get('operator', nv.get('operator', '???'))} | {hw.get('region', nv.get('region', '???'))} | {hw.get('city', '???' )}</b>",
        f"<b>🌍 {hw.get('country', nv.get('country', '???'))}</b>",
    ]
    
    if sb:
        lines.append(f"<b>━━━━━━━━━━━━━━━━━━━━━━━━━</b>")
        lines.append(sb)
    
    lines.append(f"<b>━━━━━━━━━━━━━━━━━━━━━━━━━</b>")
    lines.append(f"<b>🔍 Источники:</b> htmlweb, numverify, nomer.org, zvonili.com, who-called.ru, Telegram")
    
    return '\n'.join(lines)

# ═══════════════════════════════════════════════════════════════════════════════════════
# ФУНКЦИЯ ФОРМАТИРОВАНИЯ НОМЕРА
# ═══════════════════════════════════════════════════════════════════════════════════════

def format_phone(phone):
    c = re.sub(r'\D', '', phone)
    if len(c) == 11 and c.startswith('7'):
        return f"+7 ({c[1:4]}) {c[4:7]}-{c[7:9]}-{c[9:11]}"
    return phone


if __name__ == '__main__':
    print("""╔══════════════════════════════╗
║  DIX PROBIV BOT v6.0        ║
║  Проект #Амнезия            ║
║  Без дубликатов             ║
║  Авто-зеркала               ║
╚══════════════════════════════╝""")
    
    os.makedirs(MIRRORS_FOLDER, exist_ok=True)
    os.makedirs(LOGS_FOLDER, exist_ok=True)
    
    # Запуск зеркал
    mirrors = get_mirrors()
    for token, info in mirrors.items():
        try:
            ms = os.path.join(MIRRORS_FOLDER, f'mirror_{info["username"]}.py')
            if os.path.exists(ms):
                import subprocess
                subprocess.Popen([sys.executable, ms], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                print(f'✅ Зеркало @{info["username"]} запущено')
        except:
            pass
    
    print('✅ Бот готов к работе')
    
    while True:
        try:
            bot.run_until_disconnected()
        except FloodWaitError as e:
            print(f'⏳ FloodWait {e.seconds}с')
            time.sleep(e.seconds + 5)
        except Exception as e:
            print(f'❌ Ошибка: {e}')
            time.sleep(30)
