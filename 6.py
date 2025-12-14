
import logging
import pandas as pd
import os
import re
import json
from io import BytesIO
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackQueryHandler
)

# Настройка логгирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.DEBUG
)
logger = logging.getLogger(__name__)

# Количество исключений на страницу
ITEMS_PER_PAGE = 5

# Файл для хранения статистики пользователей
USERS_FILE = "users_data.json"

# Новый файл для логов посещений
VISITS_LOG_FILE = "visits_log.json"

# Эмодзи для оформления
EMOJI = {
    'breakfast': '🍳',
    'breakfast2': '🥪',
    'lunch': '🍲',
    'afternoon': '🍎',
    'dinner': '🍽️',
    'supper': '🥛',
    'info': 'ℹ️',
    'nutrition': '📊',
    'salad': '🥗',
    'soup': '🍜',
    'main': '🍗',
    'garnish': '🍚',
    'drink': '🥤',
    'back': '🔙',
    'stats': '📈',
    'export': '📤',
    'feedback': '✉️',
    'exclusions': '📋',
    'main_dish': '🥣',
    'additional': '🥐',
    'drinks': '☕',
    'replacements': '🔄',
    'kbju_day': '📊',
    'sugar': '🍬',
    'bread': '🥖'
}

# Словарь для сопоставления названий дней
DAY_NAMES = {
    "ПН": "Понедельник",
    "ВТ": "Вторник",
    "СР": "Среда",
    "ЧТ": "Четверг",
    "ПТ": "Пятница",
    "СБ": "Суббота",
    "ВС": "Воскресенье"
}

# Обратное сопоставление для обработки текстовых запросов
DAY_ALIASES = {
    "понедельник": "ПН",
    "вторник": "ВТ",
    "среда": "СР",
    "четверг": "ЧТ",
    "пятница": "ПТ",
    "суббота": "СБ",
    "воскресенье": "ВС",
    "пн": "ПН",
    "вт": "ВТ",
    "ср": "СР",
    "чт": "ЧТ",
    "пт": "ПТ",
    "сб": "СБ",
    "вс": "ВС"
}

def add_static_garnirs(menu: dict) -> dict:
    """Добавляет гарниры к обеду на каждый день недели."""
    static_garnirs = {
        "ПН": {
            "название": "СПАГЕТТИ", 
            "кбжу": "К: 234 ккал Б: 7,5 г Ж: 1,2 г У: 47,4 г", 
            "состав": "Макаронные изделия спагетти, соль, масло растительное"
        },
        "ВТ": {
            "название": "КАРТОФЕЛЬНОЕ ПЮРЕ", 
            "кбжу": "К: 134,8 ккал Б: 3,0 г Ж: 3,0 г У: 23,9 г", 
            "состав": "Картофель, молоко, масло сливочное, соль"
        },
        "СР": {
            "название": "ОТВАРНОЙ КАРТОФЕЛЬ С ЗЕЛЕНЬЮ", 
            "кбжу": "К: 123,9 ккал Б: 3,0 г Ж: 0,5 г У: 26,9 г", 
            "состав": "Картофель, масло сливочное, петрушка, укроп, соль"
        },
        "ЧТ": {
            "название": "ГРЕЧА", 
            "кбжу": "К: 165 ккал Б: 5,1 г Ж: 2,0 г У: 29,7 г", 
            "состав": "Крупа гречневая, соль"
        },
        "ПТ": {
            "название": "РИС ОТВАРНОЙ С КУКУРУЗОЙ", 
            "кбжу": "К: 205 ккал Б: 3,7 г Ж: 6,5 г У: 33,7 г", 
            "состав": "Крупа рис длиннозерный, кукуруза, масло растительное, соль"
        },
        "СБ": {
            "название": "СПАГЕТТИ", 
            "кбжу": "К: 234 ккал Б: 7,5 г Ж: 1,2 г У: 47,4 г", 
            "состав": "Макаронные изделия спагетти, соль, масло растительное"
        },
        "ВС": {
            "название": "КАРТОФЕЛЬ ЗАПЕЧЕННЫЙ", 
            "кбжу": "К: 134,8 ккал Б: 3,0 г Ж: 3,0 г У: 23,9 г", 
            "состав": "Картофель, паприка, масло растительное, соль"
        }
    }

    for day, garnir in static_garnirs.items():
        if day in menu and "Обед" in menu[day]:
            if "Гарнир" not in menu[day]["Обед"]:
                menu[day]["Обед"]["Гарнир"] = []
            menu[day]["Обед"]["Гарнир"].append(garnir)

    return menu

def load_users_data():
    """Загружает данные пользователей из JSON файла."""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Ошибка при загрузке данных пользователей: {e}")
            return {}
    return {}

def save_users_data():
    """Сохраняет данные пользователей в JSON файл."""
    try:
        with open(USERS_FILE, 'w') as f:
            json.dump(users_data, f)
    except Exception as e:
        logger.error(f"Ошибка при сохранении данных пользователей: {e}")

def update_user_data(update: Update):
    """Обновляет данные пользователя в users_data."""
    user = update.effective_user
    user_id = user.id
    username = user.username or ""
    first_name = user.first_name or ""
    last_name = user.last_name or ""
    last_interaction = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    users_data[user_id] = {
        'User ID': user_id,
        'Username': username,
        'First Name': first_name,
        'Last Name': last_name,
        'Last Interaction': last_interaction
    }
    logger.debug(f"Обновлены данные пользователя: {user_id}")
    save_users_data()

def load_visits_log():
    """Загружает логи посещений из JSON файла."""
    if os.path.exists(VISITS_LOG_FILE):
        try:
            with open(VISITS_LOG_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Ошибка при загрузке логов посещений: {e}")
            return []
    return []

def save_visits_log(visits_log):
    """Сохраняет логи посещений в JSON файл."""
    try:
        with open(VISITS_LOG_FILE, 'w') as f:
            json.dump(visits_log, f, indent=2)
    except Exception as e:
        logger.error(f"Ошибка при сохранении логов посещений: {e}")

def log_interaction(update: Update, interaction_type: str):
    """Логирует взаимодействие пользователя."""
    user = update.effective_user
    user_id = user.id
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    visits_log = load_visits_log()
    visits_log.append({
        "user_id": user_id,
        "timestamp": timestamp,
        "interaction_type": interaction_type
    })
    save_visits_log(visits_log)
    logger.debug(f"Записано взаимодействие: user_id={user_id}, type={interaction_type}")

def load_menu_from_excel():
    """Загружает меню из Excel файла и преобразует его в словарь."""
    menu = {}
    days = ['ПН', 'ВТ', 'СР', 'ЧТ', 'ПТ', 'СБ', 'ВС']
    
    try:
        xl = pd.ExcelFile("C:/Users/123123/Desktop/3.xlsx", engine='openpyxl')
        df_main = xl.parse('Лист1')
        for i, day in enumerate(days):
            column = df_main.iloc[:, i]
            try:
                menu[day] = {
                    'Завтрак': parse_breakfast(column),
                    'Завтрак 2': parse_breakfast2(column),
                    'Обед': parse_lunch_dinner(column, 'ОБЕД', has_soup=True),
                    'Полдник': parse_afternoon(column),
                    'Ужин': parse_lunch_dinner(column, 'УЖИН', has_soup=False),
                    'Второй ужин': parse_supper(column)
                }
            except Exception as e:
                logger.error(f"Ошибка при парсинге меню для дня {day}: {e}")
                continue
        try:
            df_exclusions = xl.parse('исключения по меню')
            menu['exclusions'] = parse_exclusions(df_exclusions)
        except Exception as e:
            logger.error(f"Ошибка при загрузке листа 'исключения по меню': {e}")
            menu['exclusions'] = []
        
        menu = add_static_garnirs(menu)
        
    except Exception as e:
        logger.error(f"Ошибка при чтении Excel файла: {e}")
        return {}
    return menu

def clean_composition(sostav):
    """Очищает состав от ведущего 'Состав: ' и убирает лишние заглушки."""
    if pd.isna(sostav):
        return ''
    sostav_str = str(sostav).strip()
    sostav_str = re.sub(r'^\s*Состав:\s*', '', sostav_str, flags=re.MULTILINE)
    sostav_str = re.sub(r'меняются.*', '', sostav_str, flags=re.IGNORECASE)
    sostav_str = re.sub(r'аглютеновая диета.*', '', sostav_str, flags=re.IGNORECASE)
    sostav_str = sostav_str.strip()
    if re.search(r'^\s*компот\s*$', sostav_str, flags=re.IGNORECASE):
        return ''
    return sostav_str

def is_skip(value):
    """Определяет, нужно ли пропустить ячейку Excel при парсинге."""
    if pd.isna(value) or str(value).strip() == '':
        return True
    value_str = str(value).upper()
    if 'МЕНЯЮТСЯ' in value_str or 'ИЛИ' in value_str or 'ОПЦИЯ БЕЗ САХАРА' in value_str:
        return True
    return False

def parse_kbju(value):
    if pd.isna(value):
        return ""
    kbju_str = str(value).replace('\n', ' ').strip()
    return kbju_str

def parse_breakfast(column):
    """Парсит данные завтрака из колонки."""
    try:
        start_idx = column[column.str.contains('ЗАВТРАК', na=False)].index[0]
        idx = start_idx + 1
        replacements = []

        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        main_dish = str(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_osn = parse_kbju(column[idx]) if idx < len(column) else ''
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        sostav_osn = clean_composition(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1

        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        additional1 = str(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_add1 = parse_kbju(column[idx]) if idx < len(column) else ''
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        sostav_add1 = clean_composition(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1

        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        additional2 = 'Не указано'
        kbju_add2 = ''
        sostav_add2 = 'Не указано'
        if idx < len(column):
            temp_dish = str(column[idx])
            if 'БЕЗ САХАРА' in temp_dish.upper():
                replacements.append(f"{temp_dish} ({parse_kbju(column[idx + 1])})")
                idx += 3
            else:
                additional2 = temp_dish
                idx += 1
                while idx < len(column) and is_skip(column[idx]):
                    idx += 1
                kbju_add2 = parse_kbju(column[idx]) if idx < len(column) else ''
                idx += 1
                while idx < len(column) and is_skip(column[idx]):
                    idx += 1
                sostav_add2 = clean_composition(column[idx]) if idx < len(column) else 'Не указано'
                idx += 1

        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        bulochka = str(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_bul = parse_kbju(column[idx]) if idx < len(column) else ''
        idx += 1

        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        utr_pir = 'Не указано'
        kbju_utr = ''
        sostav_utr = 'Не указано'
        if idx < len(column):
            temp_dish = str(column[idx])
            if 'БЕЗ САХАРА' in temp_dish.upper():
                replacements.append(f"{temp_dish} ({parse_kbju(column[idx + 1])})")
                idx += 3
            else:
                utr_pir = temp_dish
                idx += 1
                while idx < len(column) and is_skip(column[idx]):
                    idx += 1
                kbju_utr = parse_kbju(column[idx]) if idx < len(column) else ''
                idx += 1
                while idx < len(column) and is_skip(column[idx]):
                    idx += 1
                sostav_utr = clean_composition(column[idx]) if idx < len(column) else 'Не указано'
                idx += 1

        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        yayco = str(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_yay = parse_kbju(column[idx]) if idx < len(column) else ''
        idx += 1

        if utr_pir != 'Не указано' and kbju_utr:
            replacements.append(f"{utr_pir} ({kbju_utr})")
        if yayco != 'Не указано' and kbju_yay:
            replacements.append(f"{yayco} ({kbju_yay})")

        breakfast_data = {
            'icon': EMOJI['breakfast'],
            'Основное блюдо': main_dish,
            'КБЖУ основного': kbju_osn,
            'Состав основного': sostav_osn,
            'Additional1': additional1,
            'КБЖУ additional1': kbju_add1,
            'Состав additional1': sostav_add1,
            'Additional2': additional2,
            'КБЖУ additional2': kbju_add2,
            'Состав additional2': sostav_add2,
            'Булочка пшеничная': bulochka,
            'КБЖУ булочки': kbju_bul,
            'Ветчина порционная': "ВЕТЧИНА ПОРЦИОННАЯ 30 ГР.",
            'КБЖУ ветчины': "К: 24,9 Б: 2,7 Ж: 0,9 У: 1,5",
            'Сыр порционный': "СЫР ПОРЦИОННЫЙ 25 ГР.",
            'КБЖУ сыра': "К: 76 Б: 5,23 Ж: 6,05 У: 0,25",
            'Сливочное масло': "СЛИВОЧНОЕ МАСЛО ПОРЦИОННОЕ",
            'КБЖУ масла': "К: 74 Б: 0,1 Ж: 8,2 У: 0,0",
            'Чай': "ЧАЙ 1 ШТ.",
            'КБЖУ чая': "(К: 4 без сахара, 24 с сахаром)",
            'Сахар': "САХАР ПОРЦИОННЫЙ",
            'КБЖУ сахара': "К: 20 Б: 0 Ж: 0 У: 5",
            'Лимон': "ЛИМОН 15 ГР.",
            'КБЖУ лимона': "К: 4 Б: 0,1 Ж: 0 У: 1,2",
            'Замены': replacements
        }
        return breakfast_data
    except Exception as e:
        logger.error(f"Ошибка при парсинге завтрака: {e}")
        return {'icon': EMOJI['breakfast'], 'Основное блюдо': "Ошибка данных"}

def parse_breakfast2(column):
    """Парсит данные второго завтрака из колонки, возвращая свежие фрукты и варианты с боулами."""
    try:
        start_idx = column[column.str.contains('ЗАВТРАК 2', na=False)].index[0] if not column[column.str.contains('ЗАВТРАК 2', na=False)].empty else -1
        if start_idx == -1:
            logger.warning("Не найден 'ЗАВТРАК 2'")
            return {
                'icon': EMOJI['breakfast2'],
                'Основное блюдо': 'ФРУКТЫ СВЕЖИЕ (АПЕЛЬСИНЫ / ЯБЛОКО РЕД ЧИФ / БАНАНЫ / ГРУША)',
                'КБЖУ': 'Яблоко 200-250г: К: 104–130 ккал Б: 0,5–0,7 г Ж: 0,3–0,4 г У: 27–34 г\n'
                        'Груша 200-250г: К: 110–138 ккал Б: 0,6–0,8 г Ж: 0,4–0,5 г У: 29–36 г\n'
                        'Банан 200-250г: К: 178–223 ккал Б: 2,2–2,8 г Ж: 0,6–0,8 г У: 46–58 г\n'
                        'Апельсин 200-250г: К: 86–108 ккал Б: 1,7–2,1 г Ж: 0,2–0,3 г У: 21–27 г',
                'Состав': 'Свежие фрукты (яблоко, груша, банан или апельсин)',
                'Варианты': [],
                'Для премиум меню и безлактозной диеты': [
                    'Боул с форелью К: 397,3 ккал Б: 27,2 г Ж: 11,5 г У: 43,9 г. Состав: Яйцо куриное отварное, форель с/с, киноа, филе апельсина, редис, листья мангольда, руккола.',
                    'Боул с овощами веган К: 271,1 ккал Б: 9,4 г Ж: 12,0 г У: 31,4 г. Состав: Киноа, бобы эдамаме, кукуруза консервированная, огурец, томат, соус терияки.'
                ]
            }

        idx = start_idx + 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1

        main_dish = str(column[idx]) if idx < len(column) and 'ФРУКТЫ' in str(column[idx]).upper() else 'ФРУКТЫ СВЕЖИЕ (АПЕЛЬСИНЫ / ЯБЛОКО РЕД ЧИФ / БАНАНЫ / ГРУША)'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_main = parse_kbju(column[idx]) if idx < len(column) else (
            'Яблоко 200-250г: К: 104–130 ккал Б: 0,5–0,7 г Ж: 0,3–0,4 г У: 27–34 г\n'
            'Груша 200-250г: К: 110–138 ккал Б: 0,6–0,8 г Ж: 0,4–0,5 г У: 29–36 г\n'
            'Банан 200-250г: К: 178–223 ккал Б: 2,2–2,8 г Ж: 0,6–0,8 г У: 46–58 г\n'
            'Апельсин 200-250г: К: 86–108 ккал Б: 1,7–2,1 г Ж: 0,2–0,3 г У: 21–27 г'
        )
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        sostav_main = clean_composition(column[idx]) if idx < len(column) else 'Свежие фрукты (яблоко, груша, банан или апельсин)'

        breakfast2_data = {
            'icon': EMOJI['breakfast2'],
            'Основное блюдо': main_dish,
            'КБЖУ': kbju_main,
            'Состав': sostav_main,
            'Варианты': [],
            'Для премиум меню и безлактозной диеты': [
                'Боул с форелью К: 397,3 ккал Б: 27,2 г Ж: 11,5 г У: 43,9 г. Состав: Яйцо куриное отварное, форель с/с, киноа, филе апельсина, редис, листья мангольда, руккола.',
                'Боул с овощами веган К: 271,1 ккал Б: 9,4 г Ж: 12,0 г У: 31,4 г. Состав: Киноа, бобы эдамаме, кукуруза консервированная, огурец, томат, соус терияки.'
            ]
        }
        return breakfast2_data
    except Exception as e:
        logger.error(f"Ошибка при парсинге второго завтрака: {e}")
        return {
            'icon': EMOJI['breakfast2'],
            'Основное блюдо': 'ФРУКТЫ СВЕЖИЕ (АПЕЛЬСИНЫ / ЯБЛОКО РЕД ЧИФ / БАНАНЫ / ГРУША)',
            'КБЖУ': 'Яблоко 200-250г: К: 104–130 ккал Б: 0,5–0,7 г Ж: 0,3–0,4 г У: 27–34 г\n'
                    'Груша 200-250г: К: 110–138 ккал Б: 0,6–0,8 г Ж: 0,4–0,5 г У: 29–36 г\n'
                    'Банан 200-250г: К: 178–223 ккал Б: 2,2–2,8 г Ж: 0,6–0,8 г У: 46–58 г\n'
                    'Апельсин 200-250г: К: 86–108 ккал Б: 1,7–2,1 г Ж: 0,2–0,3 г У: 21–27 г',
            'Состав': 'Свежие фрукты (яблоко, груша, банан или апельсин)',
            'Варианты': [],
            'Для премиум меню и безлактозной диеты': [
                'Боул с форелью К: 397,3 ккал Б: 27,2 г Ж: 11,5 г У: 43,9 г. Состав: Яйцо куриное отварное, форель с/с, киноа, филе апельсина, редис, листья мангольда, руккола.',
                'Боул с овощами веган К: 271,1 ккал Б: 9,4 г Ж: 12,0 г У: 31,4 г. Состав: Киноа, бобы эдамаме, кукуруза консервированная, огурец, томат, соус терияки.'
            ]
        }

def parse_lunch_dinner(column, header, has_soup):
    """Парсит данные обеда или ужина из колонки."""
    try:
        start_idx = column[column.str.contains(header, na=False)].index[0]
        if header == 'УЖИН':
            end_idx = column[column.str.contains('ВТОРОЙ УЖИН', na=False)].index[0] if not column[column.str.contains('ВТОРОЙ УЖИН', na=False)].empty else len(column)
        else:
            end_idx = column[column.str.contains('ПОЛДНИК', na=False)].index[0] if not column[column.str.contains('ПОЛДНИК', na=False)].empty else len(column)

        meal_data = {}
        idx = start_idx + 1
        
        while idx < end_idx:
            if is_skip(column[idx]):
                idx += 1
                continue

            dish = str(column[idx]).strip()
            kbju = parse_kbju(column[idx + 1]) if idx + 1 < end_idx else ''
            sostav_raw = column[idx + 2] if idx + 2 < end_idx else ''
            sostav = clean_composition(sostav_raw)

            if 'САЛАТ' in dish.upper():
                meal_data['Салат'] = dish
                meal_data['КБЖУ салата'] = kbju
                meal_data['Состав салата'] = sostav
                idx += 3
                continue

            if has_soup and ('СУП' in dish.upper() or 'БОРЩ' in dish.upper() or 'РАССОЛЬНИК' in dish.upper()):
                meal_data['Первое'] = dish
                meal_data['КБЖУ первого'] = kbju
                meal_data['Состав первого'] = sostav
                idx += 3
                continue

            if 'СУДАК' in dish.upper():
                meal_data['Основное блюдо'] = "СУДАК СО СЛИВОЧНО-ШПИНАТНЫМ СОУСОМ"
                meal_data['КБЖУ основного'] = kbju
                meal_data['Состав основного'] = "Филе судака, сливки, шпинат, цедра лимона, соль"
                idx += 3
                continue

            if 'РИС' in dish.upper() or 'ПЮРЕ' in dish.upper() or 'ГРЕЧА' in dish.upper() or 'КУС КУС' in dish.upper() or 'ОВОЩИ ЗАПЕЧЕНЫЕ' in dish.upper():
                if 'Гарнир' not in meal_data:
                    meal_data['Гарнир'] = []
                clean_dish = re.sub(r'меняются.*', '', dish, flags=re.IGNORECASE).strip()
                meal_data['Гарнир'].append({
                    'название': clean_dish,
                    'кбжу': kbju,
                    'состав': sostav
                })
                idx += 3
                continue

            if 'МОРС' in dish.upper() or 'ЧАЙ' in dish.upper() or 'КОМПОТ' in dish.upper():
                if 'МОРС' in dish.upper():
                    if 'БЕЗ САХАРА' in dish.upper():
                        meal_data['Морс без сахара'] = dish
                        meal_data['КБЖУ морса без сахара'] = kbju
                        idx += 3
                    else:
                        meal_data['Морс с сахаром'] = dish
                        meal_data['КБЖУ морса с сахаром'] = kbju
                        idx += 3
                        # Проверяем следующий элемент на морс без сахара
                        while idx < end_idx and is_skip(column[idx]):
                            idx += 1
                        if idx < end_idx and 'МОРС' in str(column[idx]).upper() and 'БЕЗ САХАРА' in str(column[idx]).upper():
                            meal_data['Морс без сахара'] = str(column[idx]).strip()
                            meal_data['КБЖУ морса без сахара'] = parse_kbju(column[idx + 1]) if idx + 1 < end_idx else ''
                            idx += 3
                else:
                    meal_data['Напиток'] = dish
                    meal_data['КБЖУ напитка'] = kbju
                    idx += 3
                continue

            if 'САХАР' in dish.upper():
                meal_data['Сахар'] = dish
                meal_data['КБЖУ сахара'] = kbju
                idx += 2
                continue

            if 'ХЛЕБ' in dish.upper():
                meal_data['Хлеб'] = dish
                meal_data['КБЖУ хлеба'] = kbju
                idx += 3
                continue

            if 'Основное блюдо' not in meal_data:
                meal_data['Основное блюдо'] = dish
                meal_data['КБЖУ основного'] = kbju
                meal_data['Состав основного'] = sostav
                idx += 3
            else:
                idx += 3

        meal_data['icon'] = EMOJI['lunch'] if header == 'ОБЕД' else EMOJI['dinner']
        
        if 'Сахар' not in meal_data:
            meal_data['Сахар'] = 'САХАР ПОРЦИОННЫЙ'
            meal_data['КБЖУ сахара'] = 'К: 20 Б: 0 Ж: 0 У: 5'
        if 'Хлеб' not in meal_data:
            meal_data['Хлеб'] = 'ХЛЕБ РЖАНО-ПШЕНИЧНЫЙ'
            meal_data['КБЖУ хлеба'] = 'К: 47 ккал Б: 1,4 г Ж: 0,4 г У: 9,5 г'
        if header == 'ОБЕД':
            if 'Морс с сахаром' not in meal_data:
                meal_data['Морс с сахаром'] = 'МОРС ЯГОДНЫЙ С САХАРОМ'
                meal_data['КБЖУ морса с сахаром'] = 'К: 100 ккал Б: 0 г Ж: 0 г У: 25 г'
            if 'Морс без сахара' not in meal_data:
                meal_data['Морс без сахара'] = 'МОРС ЯГОДНЫЙ БЕЗ САХАРА'
                meal_data['КБЖУ морса без сахара'] = 'К: 50 ккал Б: 0 г Ж: 0 г У: 12,5 г'

        if header == 'УЖИН':
            if column.name == 'Вторник':
                meal_data['Гарнир'] = [{
                    'название': 'КУС КУС С ОВОЩАМИ',
                    'кбжу': 'К: 136 ккал Б: 6,4 г Ж: 7,4 г У: 21,1 г',
                    'состав': 'Крупа кускус, соль, морковь, кабачок, масло растительное'
                }]
            elif column.name == 'Суббота':
                meal_data['Гарнир'] = [{
                    'название': 'ОВОЩИ ЗАПЕЧЕНЫЕ',
                    'кбжу': 'К: 91 ккал Б: 2,5 г Ж: 5,2 г У: 9,2 г',
                    'состав': 'Морковь, перец болгарский, баклажан, кабачок, цветная капуста, масло растительное, соль'
                }]
            
        return meal_data
    except Exception as e:
        logger.error(f"Ошибка при парсинге {header}: {e}")
        default_data = {
            'icon': EMOJI['lunch'] if header == 'ОБЕД' else EMOJI['dinner'],
            'Салат': 'МИКС САЛАТ С МОЦАРЕЛЛОЙ',
            'КБЖУ салата': '',
            'Состав салата': 'томаты черри, огурец, салат фриллис, айсберг, руккола, мёд, растительное масло, соль',
            'Первое': 'СУП КРЕМ БРОККОЛИ',
            'КБЖУ первого': 'К: 121,1 ккал Б: 3,8 г Ж: 3,9 г У: 17,7 г',
            'Состав первого': 'Брокколи, шпинат, картофель, морковь, лук репчатый, сливки, соль, масло растительное',
            'Основное блюдо': 'СУДАК СО СЛИВОЧНО-ШПИНАТНЫМ СОУСОМ',
            'КБЖУ основного': 'К: 205 ккал Б: 3,7 г Ж: 6,5 г У: 0 г',
            'Состав основного': 'Филе судака, сливки, шпинат, цедра лимона, соль',
            'Сахар': 'САХАР ПОРЦИОННЫЙ',
            'КБЖУ сахара': 'К: 20 Б: 0 Ж: 0 У: 5',
            'Хлеб': 'ХЛЕБ РЖАНО-ПШЕНИЧНЫЙ',
            'КБЖУ хлеба': 'К: 47 ккал Б: 1,4 г Ж: 0,4 г У: 9,5 г'
        }
        if header == 'ОБЕД':
            default_data['Морс с сахаром'] = 'МОРС ЯГОДНЫЙ С САХАРОМ'
            default_data['КБЖУ морса с сахаром'] = 'К: 100 ккал Б: 0 г Ж: 0 г У: 25 г'
            default_data['Морс без сахара'] = 'МОРС ЯГОДНЫЙ БЕЗ САХАРА'
            default_data['КБЖУ морса без сахара'] = 'К: 50 ккал Б: 0 г Ж: 0 г У: 12,5 г'
        return default_data

def parse_afternoon(column):
    """Парсит данные полдника из колонки."""
    try:
        start_idx = column[column.str.contains('ПОЛДНИК|Полдник|Afternoon', na=False, case=False)].index[0]
        logger.debug(f"Полдник найден в строке {start_idx} для столбца {column.name}")
        idx = start_idx + 1
        
        drinks = []
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        drink_s = str(column[idx]) if idx < len(column) else 'КОМПОТ ИЗ СУХОФРУКТОВ С САХАРОМ'
        logger.debug(f"Напиток (с сахаром): {drink_s}")
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_drink_s = parse_kbju(column[idx]) if idx < len(column) else 'К: 122,9 ккал Б: 0,5 г Ж: 0,1 г У: 29,9 г'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        drink_bez = str(column[idx]) if idx < len(column) else 'КОМПОТ ИЗ СУХОФРУКТОВ БЕЗ САХАРА'
        logger.debug(f"Напиток (без сахара): {drink_bez}")
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_drink_bez = parse_kbju(column[idx]) if idx < len(column) else 'К: 58 ккал Б: 0,3 г Ж: 0,1 г У: 15 г'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        pechenie = str(column[idx]) if idx < len(column) else 'ПЕЧЕНЬЕ СДОБНОЕ "ПРОСТОЕ" 2 ШТ.'
        logger.debug(f"Печенье: {pechenie}")
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju_pechenie = parse_kbju(column[idx]) if idx < len(column) else 'К: 226,6 ккал Б: 3,5 г Ж: 9,4 г У: 33,1 г'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        chai = str(column[idx]) if idx < len(column) else 'ЧАЙ'
        logger.debug(f"Чай: {chai}")
        idx += 1

        drinks.append({
            'название': drink_s,
            'кбжу': kbju_drink_s,
            'состав': clean_composition('')
        })
        drinks.append({
            'название': drink_bez,
            'кбжу': kbju_drink_bez,
            'состав': clean_composition('')
        })

        afternoon_data = {
            'icon': EMOJI['afternoon'],
            'Напитки': drinks,
            'Печенье': pechenie,
            'КБЖУ печенья': kbju_pechenie,
            'Чай': chai,
            'Замены': []
        }
        logger.debug(f"Полдник для {column.name}: {afternoon_data}")
        return afternoon_data
    except Exception as e:
        logger.error(f"Ошибка при парсинге полдника для столбца {column.name}: {e}")
        return {
            'icon': EMOJI['afternoon'],
            'Напитки': [
                {
                    'название': 'КОМПОТ ИЗ СУХОФРУКТОВ С САХАРОМ',
                    'кбжу': 'К: 122,9 ккал Б: 0,5 г Ж: 0,1 г У: 29,9 г',
                    'состав': ''
                },
                {
                    'название': 'КОМПОТ ИЗ СУХОФРУКТОВ БЕЗ САХАРА',
                    'кбжу': 'К: 58 ккал Б: 0,3 г Ж: 0,1 г У: 15 г',
                    'состав': ''
                }
            ],
            'Печенье': 'ПЕЧЕНЬЕ БЕЛВИТА',
            'КБЖУ печенья': 'К: 205 ккал Б: 3,6 г Ж: 7,1 г У: 30 г',
            'Чай': 'ЧАЙ 1 ШТ.',
            'КБЖУ чая': 'К: 4 ккал Б: 0 г Ж: 0 г У: 1 г',
            'Замены': []
        }

def parse_supper(column):
    """Парсит данные второго ужина из колонки."""
    try:
        start_idx = column[column.str.contains('ВТОРОЙ УЖИН', na=False)].index[0]
        idx = start_idx + 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        main_dish = str(column[idx]) if idx < len(column) else 'Не указано'
        idx += 1
        while idx < len(column) and is_skip(column[idx]):
            idx += 1
        kbju = parse_kbju(column[idx]) if idx < len(column) else ''
        
        return {
            'icon': EMOJI['supper'],
            'Основное блюдо': main_dish,
            'КБЖУ': kbju,
            'Состав': 'Кефир',
            'Замены': []
        }
    except Exception as e:
        logger.error(f"Ошибка при парсинге второго ужина: {e}")
        return {
            'icon': EMOJI['supper'],
            'Основное блюдо': 'КЕФИР',
            'КБЖУ': 'К: 125 ккал Б: 7,5 г Ж: 6,3 г У: 10 г',
            'Состав': 'Кефир',
            'Замены': []
        }

def parse_exclusions(df):
    """Парсит данные исключений из листа 'исключения по меню'."""
    exclusions = []
    try:
        for _, row in df.iterrows():
            name = row['Название']
            sostav = row['Состав']
            kbju = row['КБЖУ']
            if pd.isna(name) or pd.isna(sostav) or pd.isna(kbju):
                continue
            exclusions.append({
                'Название': name,
                'Состав': clean_composition(sostav),
                'КБЖУ': parse_kbju(kbju)
            })
        return exclusions
    except Exception as e:
        logger.error(f"Ошибка при парсинге исключений: {e}")
        return []

def get_fallback_response(user_message: str, context: ContextTypes.DEFAULT_TYPE, day_abbr: str, meal_type: str) -> str:
    """Формирует ответ по данным меню."""
    if day_abbr not in menu:
        return f"Меню на {DAY_NAMES[day_abbr]} временно недоступно."
    
    meal_data = menu[day_abbr].get(meal_type, {})
    if not meal_data:
        return f"Данные по {meal_type.lower()} на {DAY_NAMES[day_abbr]} временно недоступны."
    
    logger.debug(f"Данные для {meal_type} на {day_abbr}: {meal_data}")
    response = ""
    if meal_type == 'Завтрак':
        response += f"{EMOJI['main_dish']} <b>Основное блюдо:</b> {meal_data.get('Основное блюдо', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ основного', '')}\n"
        response += f"<b>Состав:</b> {meal_data.get('Состав основного', 'Не указано')}\n\n"
        
        response += f"{EMOJI['additional']} {meal_data.get('Additional1', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ additional1', '')}\n"
        response += f"<b>Состав:</b> {meal_data.get('Состав additional1', 'Не указано')}\n\n"
        
        if meal_data.get('Additional2', 'Не указано') != 'Не указано':
            response += f"{EMOJI['additional']} <b>Дополнительно 2:</b> {meal_data.get('Additional2', 'Не указано')}\n"
            response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ additional2', '')}\n"
            response += f"<b>Состав:</b> {meal_data.get('Состав additional2', 'Не указано')}\n\n"
        
        response += f"{EMOJI['additional']} <b>Булочка пшеничная:</b> {meal_data.get('Булочка пшеничная', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ булочки', '')}\n\n"

        response += f"{EMOJI['additional']} <b>Порционные добавки (меняются в течение недели):</b>\n"
        response += f"• Ветчина порционная: {meal_data.get('Ветчина порционная', 'Не указано')} ({meal_data.get('КБЖУ ветчины', '')})\n"
        response += f"• Сыр порционный: {meal_data.get('Сыр порционный', 'Не указано')} ({meal_data.get('КБЖУ сыра', '')})\n"
        response += f"• Сливочное масло: {meal_data.get('Сливочное масло', 'Не указано')} ({meal_data.get('КБЖУ масла', '')})\n\n"
        
        response += f"{EMOJI['drinks']} <b>Чай:</b> {meal_data.get('Чай', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ чая', '')}\n\n"
        
        response += f"{EMOJI['sugar']} <b>Сахар:</b> {meal_data.get('Сахар', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ сахара', '')}\n\n"
        
        response += f"{EMOJI['additional']} <b>Лимон:</b> {meal_data.get('Лимон', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ лимона', '')}\n\n"
        
        if meal_data.get('Замены'):
            response += f"{EMOJI['replacements']} <b>Замены:</b>\n"
            for replacement in meal_data.get('Замены', []):
                response += f"• {replacement}\n"
    
    elif meal_type == 'Завтрак 2':
        response += f"{EMOJI['main_dish']} <b>Основное блюдо:</b> {meal_data.get('Основное блюдо', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ', '')}\n"
        sostav = meal_data.get('Состав', '')
        if isinstance(sostav, str) and sostav.strip():
            response += f"<b>Состав:</b> {sostav}\n\n"
        if meal_data.get('Для премиум меню и безлактозной диеты'):
            response += f"{EMOJI['replacements']} <b>Для премиум меню и безлактозной диеты:</b>\n"
            for replacement in meal_data.get('Для премиум меню и безлактозной диеты', []):
                response += f"• {replacement}\n"
    
    elif meal_type in ['Обед', 'Ужин']:
        response += f"{EMOJI['salad']} <b>Салат:</b> {meal_data.get('Салат', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ салата', '')}\n"
        response += f"<b>Состав:</b> {meal_data.get('Состав салата', 'Не указано')}\n\n"
        
        if meal_type == 'Обед' and 'Первое' in meal_data:
            response += f"{EMOJI['soup']} <b>Первое:</b> {meal_data.get('Первое', 'Не указано')}\n"
            response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ первого', '')}\n"
            response += f"<b>Состав:</b> {meal_data.get('Состав первого', 'Не указано')}\n\n"
        
        response += f"{EMOJI['main']} <b>Основное блюдо:</b> {meal_data.get('Основное блюдо', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ основного', '')}\n"
        response += f"<b>Состав:</b> {meal_data.get('Состав основного', 'Не указано')}\n\n"
        
        if 'Гарнир' in meal_data:
            response += f"{EMOJI['garnish']} <b>Гарнир:</b>\n"
            for garnish in meal_data.get('Гарнир', []):
                response += f"• {garnish['название']}\n"
                response += f"  {EMOJI['nutrition']} <b>КБЖУ:</b> {garnish['кбжу']}\n"
                response += f"  <b>Состав:</b> {garnish['состав']}\n"
            response += "\n"
        
        if meal_type == 'Обед':
            response += f"{EMOJI['drinks']} <b>Морс с сахаром:</b> {meal_data.get('Морс с сахаром', 'Не указано')}\n"
            response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ морса с сахаром', '')}\n\n"
            response += f"{EMOJI['drinks']} <b>Морс без сахара:</b> {meal_data.get('Морс без сахара', 'Не указано')}\n"
            response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ морса без сахара', '')}\n\n"
        else:
            response += f"{EMOJI['drinks']} <b>Напиток:</b> {meal_data.get('Напиток', 'Не указано')}\n"
            response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ напитка', '')}\n\n"
        
        response += f"{EMOJI['sugar']} <b>Сахар:</b> {meal_data.get('Сахар', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ сахара', '')}\n\n"
        
        response += f"{EMOJI['bread']} <b>Хлеб:</b> {meal_data.get('Хлеб', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ хлеба', '')}\n"
    
    elif meal_type == 'Полдник':
        response += f"{EMOJI['drinks']} <b>Напиток (на выбор):</b>\n"
        for drink in meal_data.get('Напитки', []):
            response += f"• {drink['название']}\n"
            response += f"  {EMOJI['nutrition']} <b>КБЖУ:</b> {drink['кбжу']}\n"
            if drink['состав'].strip():
                response += f"  <b>Состав:</b> {drink['состав']}\n"
            response += "\n"
        response += f"{EMOJI['additional']} <b>Печенье:</b> {meal_data.get('Печенье', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ печенья', '')}\n\n"
        response += f"{EMOJI['drinks']} <b>Чай:</b> {meal_data.get('Чай', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ чая', '')}\n"
    
    elif meal_type == 'Второй ужин':
        response += f"{EMOJI['main_dish']} <b>Основное блюдо:</b> {meal_data.get('Основное блюдо', 'Не указано')}\n"
        response += f"{EMOJI['nutrition']} <b>КБЖУ:</b> {meal_data.get('КБЖУ', '')}\n"
        response += f"<b>Состав:</b> {meal_data.get('Состав', 'Не указано')}\n"
    
    return response

# Клавиатуры
main_menu = ReplyKeyboardMarkup(
    [
        ['Меню на сегодня'],
        ['ПН', 'ВТ', 'СР'],
        ['ЧТ', 'ПТ', 'СБ', 'ВС'],
        ['Исключения', 'Обратная связь']
    ],
    resize_keyboard=True
)

days_inline_markup = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("ПН", callback_data="day_ПН"),
        InlineKeyboardButton("ВТ", callback_data="day_ВТ"),
        InlineKeyboardButton("СР", callback_data="day_СР"),
        InlineKeyboardButton("ЧТ", callback_data="day_ЧТ")
    ],
    [
        InlineKeyboardButton("ПТ", callback_data="day_ПТ"),
        InlineKeyboardButton("СБ", callback_data="day_СБ"),
        InlineKeyboardButton("ВС", callback_data="day_ВС")
    ],
    [
        InlineKeyboardButton(f"{EMOJI['exclusions']} Исключения", callback_data="exclusions"),
        InlineKeyboardButton(f"{EMOJI['feedback']} Обратная связь", callback_data="feedback")
    ]
])

meals_inline_markup = InlineKeyboardMarkup([
    [
        InlineKeyboardButton(f"{EMOJI['breakfast']} Завтрак", callback_data="meal_Завтрак"),
        InlineKeyboardButton(f"{EMOJI['breakfast2']} Завтрак 2", callback_data="meal_Завтрак 2")
    ],
    [
        InlineKeyboardButton(f"{EMOJI['lunch']} Обед", callback_data="meal_Обед"),
        InlineKeyboardButton(f"{EMOJI['afternoon']} Полдник", callback_data="meal_Полдник")
    ],
    [
        InlineKeyboardButton(f"{EMOJI['dinner']} Ужин", callback_data="meal_Ужин"),
        InlineKeyboardButton(f"{EMOJI['supper']} Второй ужин", callback_data="meal_Второй ужин")
    ],
    [
        InlineKeyboardButton(f"{EMOJI['kbju_day']} КБЖУ дня", callback_data="kbju_day"),
        InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days")
    ]
])

exclusions_inline_markup = InlineKeyboardMarkup([
    [
        InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days")
    ]
])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start."""
    log_interaction(update, "command_start")
    update_user_data(update)
    user = update.effective_user
    
    try:
        user_mention = f"{user.first_name or ''} {user.last_name or ''}".strip() or f"@{user.username or user.id}"
        welcome_message = (
            f"{EMOJI['info']} <b>Привет, {user_mention}!</b>\n\n"
            f"Я бот от компании Organicare, помогаю отслеживать калорийность блюд вашего лечебного питания и знакомлю с ежедневным меню от шеф-повара Юрия Сорокина.\n\n"
            f"<b>Меню разработано в соответствии с <a href='https://base.garant.ru/74703746/'>приказом</a> Минздрава РФ от 23 сентября 2020 г. N 1008н.</b>\n\n"
            f"{EMOJI['nutrition']} <b>Что я умею:</b>\n"
            f"• Показать меню на любой день недели\n"
            f"• Рассказать КБЖУ любого блюда\n"
            f"• Подсказать, что подают на завтрак, обед или ужин\n\n"
            f"Выберите действие или день недели:"
        )

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=welcome_message,
            parse_mode="HTML",
            reply_markup=main_menu,
            disable_web_page_preview=True
        )
        logger.debug("Приветственное сообщение успешно отправлено")

    except Exception as e:
        logger.error(f"Ошибка в функции start для пользователя {user.id}: {e}", exc_info=True)
        user_mention = f"{user.first_name or ''} {user.last_name or ''}".strip() or f"Пользователь {user.id}"
        fallback_message = (
            f"{EMOJI['info']} <b>Привет, {user_mention}!</b>\n\n"
            f"Я бот от компании Organicare, помогаю отслеживать калорийность блюд.\n"
            f"Меню разработано в соответствии с приказом Минздрава РФ от 23 сентября 2020 г. N 1008н.\n\n"
            f"⚠️ Ошибка форматирования. Пожалуйста, свяжитесь с поддержкой.\n"
            f"Выберите действие или день недели:"
        )
        await update.message.reply_text(
            text=fallback_message,
            parse_mode="HTML",
            reply_markup=main_menu,
            disable_web_page_preview=True
        )
        logger.debug("Отправлено резервное текстовое сообщение")

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    log_interaction(update, "command_stats")
    update_user_data(update)
    try:
        if not users_data:
            users_data[999999] = {
                'User ID': 999999,
                'Username': '@TestUser',
                'First Name': 'Test',
                'Last Name': 'User',
                'Last Interaction': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        
        df = pd.DataFrame(list(users_data.values()))
        total_users = len(df)
        today = datetime.now().date()
        today_users = len(df[df['Last Interaction'].str.startswith(today.strftime("%Y-%m-%d"))])

        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Users')
        output.seek(0)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        filename = f"user_stats_{timestamp}.xlsx"

        await context.bot.send_document(
            chat_id=update.effective_chat.id,
            document=output,
            filename=filename,
            caption=(
                f"{EMOJI['stats']} <b>Статистика пользователей</b>\n\n"
                f"👥 Всего пользователей: {total_users}\n"
                f"📅 Активных сегодня: {today_users}\n\n"
                f"Файл со статистикой отправлен."
            ),
            parse_mode="HTML",
            reply_markup=main_menu
        )
        logger.debug("Excel-файл со статистикой успешно отправлен")
    except Exception as e:
        logger.error(f"Ошибка при создании/отправке статистики: {e}", exc_info=True)
        await update.message.reply_text(
            f"{EMOJI['stats']} <b>Статистика пользователей</b>\n\n"
            f"⚠️ Произошла ошибка при создании статистики. Попробуйте позже или свяжитесь с поддержкой.",
            parse_mode="HTML",
            reply_markup=main_menu
        )

async def total_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    log_interaction(update, "command_total_stats")
    update_user_data(update)
    try:
        visits_log = load_visits_log()
        if not visits_log:
            await update.message.reply_text(
                f"{EMOJI['stats']} <b>Статистика посещений</b>\n\n"
                f"Нет данных о посещениях.",
                parse_mode="HTML",
                reply_markup=main_menu
            )
            return

        total_visits = len(visits_log)
        unique_users = len(set(visit["user_id"] for visit in visits_log))
        today = datetime.now().date().strftime("%Y-%m-%d")
        today_visits = len([v for v in visits_log if v["timestamp"].startswith(today)])
        
        interaction_types = {}
        for visit in visits_log:
            itype = visit["interaction_type"]
            interaction_types[itype] = interaction_types.get(itype, 0) + 1

        df = pd.DataFrame(visits_log)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Visits')
        output.seek(0)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        filename = f"visits_stats_{timestamp}.xlsx"

        stats_text = (
            f"{EMOJI['stats']} <b>Статистика посещений</b>\n\n"
            f"📊 Всего взаимодействий: {total_visits}\n"
            f"👥 Уникальных пользователей: {unique_users}\n"
            f"📅 Взаимодействий сегодня: {today_visits}\n\n"
            f"<b>По типам взаимодействий:</b>\n"
        )
        for itype, count in interaction_types.items():
            stats_text += f"• {itype}: {count}\n"

        await context.bot.send_document(
            chat_id=update.effective_chat.id,
            document=output,
            filename=filename,
            caption=stats_text + "\nФайл со статистикой отправлен.",
            parse_mode="HTML",
            reply_markup=main_menu
        )
        logger.debug("Статистика посещений отправлена")
    except Exception as e:
        logger.error(f"Ошибка при создании статистики посещений: {e}", exc_info=True)
        await update.message.reply_text(
            f"{EMOJI['stats']} <b>Статистика посещений</b>\n\n"
            f"⚠️ Ошибка при создании статистики. Попробуйте позже.",
            parse_mode="HTML",
            reply_markup=main_menu
        )

async def handle_day_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "callback_day_selection")
    update_user_data(update)
    query = update.callback_query
    await query.answer()
    
    day_abbr = query.data.replace("day_", "")
    context.user_data['last_day_abbr'] = day_abbr
    
    day_name = DAY_NAMES.get(day_abbr, day_abbr)
    await query.edit_message_text(
        f"{EMOJI['info']} <b>Вы находитесь: {day_name}</b>\n\n"
        f"Выберите прием пищи или просмотрите КБЖУ за день:",
        parse_mode="HTML",
        reply_markup=meals_inline_markup
    )

async def handle_meal_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "callback_meal_selection")
    update_user_data(update)
    query = update.callback_query
    await query.answer()
    
    if query.data == "back_to_days":
        await query.edit_message_text(
            f"{EMOJI['info']} <b>Выберите день недели:</b>",
            parse_mode="HTML",
            reply_markup=days_inline_markup
        )
        return
    
    if query.data == "kbju_day":
        day_abbr = context.user_data.get('last_day_abbr', 'ПН')
        day_name = DAY_NAMES.get(day_abbr, day_abbr)
        kbju_text = get_day_kbju(day_abbr)
        await query.edit_message_text(
            f"{EMOJI['kbju_day']} <b>КБЖУ за день: {day_name}</b>\n\n{kbju_text}\n\n"
            f"Выберите другой прием пищи или вернитесь к выбору дня:",
            parse_mode="HTML",
            reply_markup=meals_inline_markup
        )
        return
    
    meal_type = query.data.replace("meal_", "")
    day_abbr = context.user_data.get('last_day_abbr', 'ПН')
    
    response = get_fallback_response("", context, day_abbr, meal_type)
    await query.edit_message_text(
        f"{EMOJI.get(meal_type.lower(), '🍽️')} <b>Вы находитесь: {DAY_NAMES[day_abbr]} → {meal_type}</b>\n\n{response}",
        parse_mode="HTML",
        reply_markup=meals_inline_markup
    )

async def handle_exclusions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "callback_exclusions")
    update_user_data(update)
    query = update.callback_query
    await query.answer()
    
    exclusions = menu.get('exclusions', [])
    if not exclusions:
        await query.edit_message_text(
            f"{EMOJI['exclusions']} <b>Вы находитесь: Исключения</b>\n\n"
            f"Список исключений временно недоступен.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days")]])
        )
        return
    
    # Определяем текущую страницу
    if query.data == "exclusions_next":
        current_page = context.user_data.get('exclusions_page', 0) + 1
    elif query.data == "exclusions_prev":
        current_page = context.user_data.get('exclusions_page', 0) - 1
    else:
        current_page = 0
    
    context.user_data['exclusions_page'] = current_page
    
    total_pages = (len(exclusions) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    if current_page >= total_pages:
        current_page = total_pages - 1
        context.user_data['exclusions_page'] = current_page
    
    start_idx = current_page * ITEMS_PER_PAGE
    end_idx = min(start_idx + ITEMS_PER_PAGE, len(exclusions))
    current_exclusions = exclusions[start_idx:end_idx]
    
    response = f"{EMOJI['exclusions']} <b>Вы находитесь: Исключения (Страница {current_page + 1} из {total_pages})</b>\n\n"
    for i, exclusion in enumerate(current_exclusions, start=start_idx + 1):
        response += f"<b>{i}. {exclusion['Название']}</b>\n"
        response += f"<i>Состав:</i> {exclusion['Состав']}\n"
        response += f"<i>КБЖУ:</i> {exclusion['КБЖУ']}\n\n"
    
    navigation_buttons = []
    if current_page > 0:
        navigation_buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data="exclusions_prev"))
    if end_idx < len(exclusions):
        navigation_buttons.append(InlineKeyboardButton("Вперед ➡️", callback_data="exclusions_next"))
    navigation_buttons.append(InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days"))
    
    keyboard = [navigation_buttons] if navigation_buttons else []
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(response, parse_mode="HTML", reply_markup=reply_markup)

async def handle_exclusions_navigation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "callback_exclusions_navigation")
    update_user_data(update)
    query = update.callback_query
    await query.answer()
    
    # Просто вызываем handle_exclusions, который сам сам определит страницу
    await handle_exclusions(update, context)

async def handle_exclusions_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "text_exclusions")
    update_user_data(update)
    exclusions = menu.get('exclusions', [])
    if not exclusions:
        await update.message.reply_text(
            f"{EMOJI['exclusions']} <b>Вы находитесь: Исключения</b>\n\n"
            f"Список исключений временно недоступен.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days")]])
        )
        return
    
    page = max(0, context.user_data.get('exclusions_page', 0))
    total_pages = (len(exclusions) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    if page >= total_pages:
        page = total_pages - 1
        context.user_data['exclusions_page'] = page
    
    start_idx = page * ITEMS_PER_PAGE
    end_idx = min(start_idx + ITEMS_PER_PAGE, len(exclusions))
    current_exclusions = exclusions[start_idx:end_idx]
    
    response = f"{EMOJI['exclusions']} <b>Вы находитесь: Исключения (Страница {page + 1} из {total_pages})</b>\n\n"
    for i, exclusion in enumerate(current_exclusions, start=start_idx + 1):
        response += f"<b>{i}. {exclusion['Название']}</b>\n"
        response += f"<i>Состав:</i> {exclusion['Состав']}\n"
        response += f"<i>КБЖУ:</i> {exclusion['КБЖУ']}\n\n"
    
    navigation_buttons = []
    if page > 0:
        navigation_buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data="exclusions_prev"))
    if end_idx < len(exclusions):
        navigation_buttons.append(InlineKeyboardButton("Вперед ➡️", callback_data="exclusions_next"))
    navigation_buttons.append(InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days"))
    
    keyboard = [navigation_buttons] if navigation_buttons else []
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(response, parse_mode="HTML", reply_markup=reply_markup)
    logger.debug(f"Отображена страница исключений {page + 1} из {total_pages} для пользователя {update.effective_user.id} (текстовый запрос)")

async def handle_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "callback_feedback")
    update_user_data(update)
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton(f"{EMOJI['feedback']} Оставить отзыв", url="https://organicare.ru/otk"),
         InlineKeyboardButton(f"{EMOJI['back']} Главное меню", callback_data="back_to_days")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"{EMOJI['info']} <b>Вы находитесь: Обратная связь</b>\n\n"
        f"Лечебное питание с учетом индивидуальных особенностей и современной гастрономией:\n"
        f"📧 book@organicare.ru\n"
        f"🌐 organicare.ru\n"
        f"📞 +7-911-734-5344",
        parse_mode="HTML",
        reply_markup=reply_markup
    )

async def handle_feedback_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "text_feedback")
    update_user_data(update)
    user = update.effective_user
    try:
        pass
    except Exception as e:
        logger.error(f"Ошибка при обновлении данных пользователя в feedback: {e}")
    
    keyboard = [
        [InlineKeyboardButton(f"{EMOJI['feedback']} Оставить отзыв", url="https://organicare.ru/otk"),
         InlineKeyboardButton(f"{EMOJI['back']} Главное меню", callback_data="back_to_days")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"{EMOJI['info']} <b>Вы находитесь: Обратная связь</b>\n\n"
        f"Лечебное питание с учетом индивидуальных особенностей и современной гастрономией:\n"
        f"📧 book@organicare.ru\n"
        f"🌐 organicare.ru\n"
        f"📞 +7-911-734-5344",
        parse_mode="HTML",
        reply_markup=reply_markup
    )

async def handle_exclusions_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "text_exclusions")
    update_user_data(update)
    exclusions = menu.get('exclusions', [])
    if not exclusions:
        await update.message.reply_text(
            f"{EMOJI['exclusions']} <b>Вы находитесь: Исключения</b>\n\n"
            f"Список исключений временно недоступен.",
            parse_mode="HTML",
            reply_markup=main_menu
        )
        return
    
    page = context.user_data.get('exclusions_page', 0)
    start_idx = page * ITEMS_PER_PAGE
    end_idx = start_idx + ITEMS_PER_PAGE
    current_exclusions = exclusions[start_idx:end_idx]
    
    response = f"{EMOJI['exclusions']} <b>Вы находитесь: Исключения</b>\n\n"
    for i, exclusion in enumerate(current_exclusions, start=start_idx + 1):
        response += f"<b>{i}. {exclusion['Название']}</b>\n"
        response += f"<i>Состав:</i> {exclusion['Состав']}\n"
        response += f"<i>КБЖУ:</i> {exclusion['КБЖУ']}\n\n"
    
    navigation_buttons = []
    if page > 0:
        navigation_buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data="exclusions_prev"))
    if end_idx < len(exclusions):
        navigation_buttons.append(InlineKeyboardButton("Вперед ➡️", callback_data="exclusions_next"))
    navigation_buttons.append(InlineKeyboardButton(f"{EMOJI['back']} Назад", callback_data="back_to_days"))
    
    keyboard = [navigation_buttons] if navigation_buttons else []
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(response, parse_mode="HTML", reply_markup=reply_markup)

def get_day_kbju(day_abbr: str) -> str:
    """Возвращает суммарное КБЖУ за день."""
    if day_abbr not in menu:
        return "Данные по КБЖУ временно недоступны."
    
    day_menu = menu[day_abbr]
    total_calories = 0
    total_protein = 0
    total_fat = 0
    total_carbs = 0
    
    meal_types = ['Завтрак', 'Завтрак 2', 'Обед', 'Полдник', 'Ужин', 'Второй ужин']
    
    for meal_type in meal_types:
        meal = day_menu.get(meal_type, {})
        for key, value in meal.items():
            if key.startswith('КБЖУ'):
                kbju_text = value
                calories_match = re.search(r'К:\s*([\d,]+(?:–[\d,]+)?)', kbju_text)
                protein_match = re.search(r'Б:\s*([\d,]+(?:–[\d,]+)?)', kbju_text)
                fat_match = re.search(r'Ж:\s*([\d,]+(?:–[\d,]+)?)', kbju_text)
                carbs_match = re.search(r'У:\s*([\d,]+(?:–[\d,]+)?)', kbju_text)
                
                if calories_match:
                    calorie_value = calories_match.group(1)
                    if '–' in calorie_value:
                        low, high = map(float, [x.replace(',', '.') for x in calorie_value.split('–')])
                        total_calories += (low + high) / 2
                    else:
                        total_calories += float(calorie_value.replace(',', '.'))
                if protein_match:
                    protein_value = protein_match.group(1)
                    if '–' in protein_value:
                        low, high = map(float, [x.replace(',', '.') for x in protein_value.split('–')])
                        total_protein += (low + high) / 2
                    else:
                        total_protein += float(protein_value.replace(',', '.'))
                if fat_match:
                    fat_value = fat_match.group(1)
                    if '–' in fat_value:
                        low, high = map(float, [x.replace(',', '.') for x in fat_value.split('–')])
                        total_fat += (low + high) / 2
                    else:
                        total_fat += float(fat_value.replace(',', '.'))
                if carbs_match:
                    carbs_value = carbs_match.group(1)
                    if '–' in carbs_value:
                        low, high = map(float, [x.replace(',', '.') for x in carbs_value.split('–')])
                        total_carbs += (low + high) / 2
                    else:
                        total_carbs += float(carbs_value.replace(',', '.'))
    
    return (
        f"<b>Общее КБЖУ за день:</b>\n"
        f"• Калории: {total_calories:.1f} ккал\n"
        f"• Белки: {total_protein:.1f} г\n"
        f"• Жиры: {total_fat:.1f} г\n"
        f"• Углеводы: {total_carbs:.1f} г"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    log_interaction(update, "handle_message")
    update_user_data(update)
    user_message = update.message.text.lower().strip()
    
    if user_message == "меню на сегодня":
        today = datetime.now().weekday()
        day_abbr = list(DAY_NAMES.keys())[today]
        context.user_data['last_day_abbr'] = day_abbr
        await update.message.reply_text(
            f"{EMOJI['info']} <b>Вы находитесь: {DAY_NAMES[day_abbr]}</b>\n\n"
            f"Выберите прием пищи:",
            parse_mode="HTML",
            reply_markup=meals_inline_markup
        )
    elif user_message in ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]:
        day_abbr = user_message.upper()
        context.user_data['last_day_abbr'] = day_abbr
        day_name = DAY_NAMES.get(day_abbr, day_abbr)
        await update.message.reply_text(
            f"{EMOJI['info']} <b>Вы находитесь: {day_name}</b>\n\n"
            f"Выберите прием пищи или просмотрите КБЖУ за день:",
            parse_mode="HTML",
            reply_markup=meals_inline_markup
        )
    
    elif user_message == "исключения":
        await handle_exclusions_text(update, context)
    elif user_message == "обратная связь":
        await handle_feedback_text(update, context)
    elif user_message in ["завтрак", "завтрак 2", "обед", "полдник", "ужин", "второй ужин"]:
        day_abbr = context.user_data.get('last_day_abbr', list(DAY_NAMES.keys())[datetime.now().weekday()])
        response = get_fallback_response(user_message, context, day_abbr, user_message.capitalize())
        await update.message.reply_text(
            f"{EMOJI.get(user_message, '🍽️')} <b>Вы находитесь: {DAY_NAMES[day_abbr]} → {user_message.capitalize()}</b>\n\n{response}",
            parse_mode="HTML",
            reply_markup=meals_inline_markup
        )
    else:
        await update.message.reply_text(
            f"{EMOJI['info']} <b>Неизвестная команда</b>\n\n"
            f"Пожалуйста, выберите день недели, прием пищи или другую опцию из меню:",
            parse_mode="HTML",
            reply_markup=main_menu
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает callback-запросы от инлайн-кнопок."""
    query = update.callback_query
    await query.answer()

    if query.data.startswith("day_"):
        await handle_day_selection(update, context)
    elif query.data.startswith("meal_") or query.data in ["back_to_days", "kbju_day"]:
        await handle_meal_selection(update, context)
    elif query.data in ["exclusions", "exclusions_prev", "exclusions_next"]:
        if query.data == "exclusions":
            context.user_data['exclusions_page'] = 0
        await handle_exclusions(update, context)
    elif query.data == "feedback":
        await handle_feedback(update, context)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error(f"Ошибка: {context.error}", exc_info=True)
    if update and hasattr(update, 'effective_message') and update.effective_message:
        await update.effective_message.reply_text(
            f"{EMOJI['info']} <b>Произошла ошибка</b>\n\n"
            f"К сожалению, что-то пошло не так. Попробуйте выбрать день недели или напишите 'Обратная связь':",
            parse_mode="HTML",
            reply_markup=main_menu
        )

def main():
    """Запускает бота."""
    global menu, users_data
    menu = load_menu_from_excel()
    users_data = load_users_data()
    application = Application.builder().token("7364254545:AAHtgh48QpNnkPH6r-uLPNIOQwtpX16DLok").build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("total_stats", total_stats))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
