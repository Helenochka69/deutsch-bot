import csv
import os
import random
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = "8402852669:AAHiTfhQJ0ysjRolyH640kDjpFW32zpyEAs"

words = []
nouns = []
verbs = []
conjugations = []
user_state = {}

MODE_ARTICLES = "articles"
MODE_NOUNS = "nouns"
MODE_VERBS = "verbs"
MODE_CONJ = "conj"
MODE_MIX = "mix"

MODE_LABELS = {
    "Артикли": MODE_ARTICLES,
    "Множественное число": MODE_NOUNS,
    "Глаголы 3 формы": MODE_VERBS,
    "Спряжение": MODE_CONJ,
    "Смешать всё": MODE_MIX,
}

TOPIC_LABELS = {
    "natur": "🌿 ПРИРОДА",
    "produkte": "🍎 ПРОДУКТЫ",
    "kleidung": "👗 ОДЕЖДА",
    "mensch": "🧍 ЧЕЛОВЕК",
    "stadt": "🏙 ГОРОД",
    "kommunikation": "💬 ВЗАИМОДЕЙСТВИЯ",
    "alltag": "🏠 БЫТ",
}

MENU_BUTTONS = [
    ["Артикли", "Множественное число"],
    ["Глаголы 3 формы", "Спряжение"],
    ["Смешать всё", "Меню"],
]

ARTICLE_KEYBOARD = [["der", "die", "das"], ["Меню"]]

def load_csv_file(filename: str):
    with open(filename, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load_data():
    global words, nouns, verbs, conjugations
    words = load_csv_file("words.csv")
    nouns = load_csv_file("nouns.csv")
    verbs = load_csv_file("verbs.csv")
    conjugations = load_csv_file("conjugation.csv")

def main_menu_markup():
    return ReplyKeyboardMarkup(MENU_BUTTONS, resize_keyboard=True)

def article_markup():
    return ReplyKeyboardMarkup(ARTICLE_KEYBOARD, resize_keyboard=True)

def simple_menu_markup():
    return ReplyKeyboardMarkup([["Меню"]], resize_keyboard=True)

def get_topics_for_mode(mode: str):
    if mode == MODE_ARTICLES:
        items = words
    elif mode == MODE_NOUNS:
        items = nouns
    elif mode == MODE_VERBS:
        items = verbs
    elif mode == MODE_CONJ:
        items = conjugations
    elif mode == MODE_MIX:
        items = words + nouns + verbs + conjugations
    else:
        return []
    return sorted({item["topic"].strip() for item in items if item.get("topic")})

def topic_markup(mode: str):
    topics = get_topics_for_mode(mode)
    rows = []
    row = []
    for topic in topics:
        label = TOPIC_LABELS.get(topic, topic)
        row.append(label)
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(["Все темы"])
    rows.append(["Меню"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)

def filter_by_topic(items, topic):
    if topic == "Все темы":
        return items
    return [x for x in items if x["topic"].strip() == topic]

def set_state(user_id, **kwargs):
    if user_id not in user_state:
        user_state[user_id] = {}
    user_state[user_id].update(kwargs)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    set_state(update.effective_user.id, stage="menu")
    await update.message.reply_text(
        "Deutsch-Russisch Trainer\n\nВыбери режим 👇",
        reply_markup=main_menu_markup()
    )

async def ask_topic(update, user_id, mode):
    set_state(user_id, stage="topic", mode=mode)
    await update.message.reply_text("Выбери тему:", reply_markup=topic_markup(mode))

def build_article_question(item):
    return {
        "correct": item["article"].strip(),
        "text": f"Какой артикль?\n___ {item['word']}\n\n{item['translation']}",
        "success": f"✅ Верно\n{item['article']} {item['word']} — {item['translation']}",
        "fail": f"❌ Неверно\nПравильно: {item['article']} {item['word']} — {item['translation']}",
        "keyboard": "article",
    }

def build_noun_question(item):
    return {
        "correct": item["plural"].strip(),
        "text": f"Напиши множественное число:\n{item['article']} {item['singular']} — {item['translation']}",
        "success": f"✅ Верно\n{item['article']} {item['singular']} → {item['plural']}",
        "fail": f"❌ Неверно\nПравильно: {item['plural']}\n\n{item['article']} {item['singular']} → {item['plural']}",
        "keyboard": "text",
    }

def build_verb_question(item):
    ask_form = random.choice(["prateritum", "partizip2"])
    label = "Präteritum" if ask_form == "prateritum" else "Partizip II"
    asked = item[ask_form].strip()
    return {
        "correct": asked,
        "text": f"Напиши {label}:\n{item['infinitive']} — {item['translation']}",
        "success": f"✅ Верно\n{item['infinitive']} — {item['prateritum']} — {item['partizip2']}\n{item['translation']}",
        "fail": f"❌ Неверно\nПравильно: {asked}\n\n{item['infinitive']} — {item['prateritum']} — {item['partizip2']}\n{item['translation']}",
        "keyboard": "text",
    }

def build_conj_question(item):
    return {
        "correct": item["form"].strip(),
        "text": f"Проспрягай глагол:\n{item['infinitive']} ({item['person']}) — {item['translation']}",
        "success": f"✅ Верно\n{item['infinitive']} ({item['person']}) → {item['form']}",
        "fail": f"❌ Неверно\nПравильно: {item['form']}\n\n{item['infinitive']} ({item['person']})",
        "keyboard": "text",
    }

def build_mixed_question(topic):
    candidates = []
    for mode, items, builder in [
        (MODE_ARTICLES, words, build_article_question),
        (MODE_NOUNS, nouns, build_noun_question),
        (MODE_VERBS, verbs, build_verb_question),
        (MODE_CONJ, conjugations, build_conj_question),
    ]:
        pool = filter_by_topic(items, topic)
        if pool:
            candidates.append((mode, pool, builder))
    if not candidates:
        return None
    mode, pool, builder = random.choice(candidates)
    return builder(random.choice(pool))

async def send_question(update: Update, user_id: int):
    state = user_state.get(user_id, {})
    mode = state.get("mode")
    topic = state.get("topic", "Все темы")

    if mode == MODE_ARTICLES:
        pool = filter_by_topic(words, topic)
        question = build_article_question(random.choice(pool)) if pool else None
    elif mode == MODE_NOUNS:
        pool = filter_by_topic(nouns, topic)
        question = build_noun_question(random.choice(pool)) if pool else None
    elif mode == MODE_VERBS:
        pool = filter_by_topic(verbs, topic)
        question = build_verb_question(random.choice(pool)) if pool else None
    elif mode == MODE_CONJ:
        pool = filter_by_topic(conjugations, topic)
        question = build_conj_question(random.choice(pool)) if pool else None
    elif mode == MODE_MIX:
        question = build_mixed_question(topic)
    else:
        question = None

    if not question:
        await update.message.reply_text("Для этой темы пока нет данных.", reply_markup=main_menu_markup())
        set_state(user_id, stage="menu", mode=None, topic=None, question=None)
        return

    set_state(user_id, stage="answer", question=question)
    markup = article_markup() if question["keyboard"] == "article" else simple_menu_markup()
    await update.message.reply_text(question["text"], reply_markup=markup)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user_id = update.effective_user.id
    state = user_state.get(user_id, {"stage": "menu"})

    if text == "Меню":
        await start(update, context)
        return

    if text in MODE_LABELS:
        await ask_topic(update, user_id, MODE_LABELS[text])
        return

    if state.get("stage") == "topic":
        reverse = {v: k for k, v in TOPIC_LABELS.items()}
        real_topic = reverse.get(text, text)
        valid_topics = get_topics_for_mode(state.get("mode"))
        if real_topic in valid_topics or text == "Все темы":
            set_state(user_id, topic=text if text == "Все темы" else real_topic)
            await send_question(update, user_id)
            return

    if state.get("stage") == "answer":
        question = state.get("question")
        if not question:
            await update.message.reply_text("Нажми «Меню» и выбери режим.", reply_markup=main_menu_markup())
            return

        if text.lower() == question["correct"].lower():
            await update.message.reply_text(question["success"])
        else:
            await update.message.reply_text(question["fail"])

        await send_question(update, user_id)
        return

    await update.message.reply_text("Нажми «Меню» и выбери режим.", reply_markup=main_menu_markup())

def main():
    if TOKEN == "PASTE_YOUR_TOKEN_HERE" or TOKEN == "ВСТАВЬ_СВОЙ_ТОКЕН":
        raise ValueError("Вставь токен бота в переменную TOKEN или задай TOKEN как переменную окружения.")
    load_data()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("Бот запущен")
    app.run_polling()

if __name__ == "__main__":
    main()
