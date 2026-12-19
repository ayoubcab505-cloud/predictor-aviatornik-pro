
"""
PREDICTOR AVIATOR PRO
Telegram statistics bot
Python 3.10+
Install: pip install python-telegram-bot==21.10
"""

import os
import re
import json
import statistics

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Set TELEGRAM_BOT_TOKEN environment variable first.")

HISTORY_FILE = os.getenv("HISTORY_FILE", "history.json")
histories = {}

KEYBOARD = ReplyKeyboardMarkup(
    [["📊 الإحصائيات", "🎯 تحليل الجولة"],
     ["➕ إضافة نتيجة", "🔄 تحديث النتائج"],
     ["🧹 مسح السجل"],
     ["ℹ️ المساعدة"]],
    resize_keyboard=True
)

WELCOME = (
    "🚀 أهلاً بك في PREDICTOR AVIATOR PRO\n\n"
    "بوت إحصائي لتحليل النتائج التي تدخلها بنفسك.\n"
    "لا يستطيع معرفة المضاعف القادم أو ضمان الربح.\n\n"
    "أرسل نتيجة واحدة أو عدة نتائج في رسالة واحدة.\n"
    "مثال:\n1.45\n2.30\n4.80\n12.5"
)

HELP = (
    "📌 طريقة الاستخدام:\n"
    "• أرسل مضاعفاً واحداً أو عدة مضاعفات.\n"
    "• ضع كل نتيجة في سطر أو افصل بينها بمسافة.\n"
    "• /stats لعرض الإحصائيات.\n"
    "• /signal لتحليل النتائج السابقة.\n"
    "• /clear لمسح السجل.\n\n"
    "هذا تحليل وصفي للماضي وليس توقعاً للجولة القادمة."
)


def load_history():
    global histories
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            loaded = json.load(file)
            histories = {
                int(uid): values
                for uid, values in loaded.items()
                if isinstance(values, list)
            }
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        histories = {}


def save_history():
    temp_file = HISTORY_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(histories, file, ensure_ascii=False)
    os.replace(temp_file, HISTORY_FILE)


def get_history(user_id):
    return histories.setdefault(user_id, [])


def stats_text(data):
    if not data:
        return "لا توجد نتائج بعد. أرسل مضاعفاً مثل 1.45."

    n = len(data)
    low = sum(x < 2 for x in data)
    mid = sum(2 <= x < 10 for x in data)
    high = sum(x >= 10 for x in data)
    recent = data[-10:]

    return (
        f"📊 إحصائيات سجلّك ({n} جولة)\n\n"
        f"• المتوسط: {statistics.mean(data):.2f}x\n"
        f"• الوسيط: {statistics.median(data):.2f}x\n"
        f"• أعلى نتيجة: {max(data):.2f}x\n"
        f"• أقل نتيجة: {min(data):.2f}x\n\n"
        f"• أقل من 2x: {low} ({low/n*100:.1f}%)\n"
        f"• من 2x إلى أقل من 10x: {mid} ({mid/n*100:.1f}%)\n"
        f"• 10x أو أكثر: {high} ({high/n*100:.1f}%)\n\n"
        f"آخر 10 جولات: "
        f"{sum(x < 2 for x in recent)}/{len(recent)} أقل من 2x."
    )


def signal_text(data):
    if len(data) < 10:
        return (
            "🎯 التحليل غير كافٍ\n"
            f"لديك {len(data)} نتائج فقط.\n"
            "أدخل 10 نتائج على الأقل للتحليل الوصفي."
        )

    recent = data[-10:]
    low_rate = sum(x < 2 for x in recent) / len(recent)

    if low_rate >= 0.7:
        status = "⚠️ نسبة مرتفعة من النتائج الأقل من 2x"
    elif low_rate >= 0.4:
        status = "🟡 نتائج متباينة في العينة الأخيرة"
    else:
        status = "ℹ️ نسبة النتائج الأقل من 2x كانت أقل"

    return (
        "🎯 تقرير إحصائي — آخر 10 جولات\n\n"
        f"{status}\n"
        f"نسبة النتائج الأقل من 2x: {low_rate*100:.0f}%\n\n"
        "هذا وصف للماضي فقط ولا يتنبأ بالجولة القادمة."
    )


def parse_multipliers(message):
    # يقبل الأرقام المفصولة بأسطر أو مسافات أو فواصل
    tokens = re.split(r"[\s,;]+", message.strip())
    values = []

    for token in tokens:
        if not token:
            continue

        token = token.lower().removesuffix("x")

        try:
            value = float(token)
        except ValueError:
            return None

        if not (1 <= value <= 1_000_000):
            return None

        values.append(value)

    if not values or len(values) > 500:
        return None

    return values


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, reply_markup=KEYBOARD)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP, reply_markup=KEYBOARD)


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        stats_text(get_history(update.effective_user.id)),
        reply_markup=KEYBOARD
    )


async def signal_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        signal_text(get_history(update.effective_user.id)),
        reply_markup=KEYBOARD
    )


async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    histories[update.effective_user.id] = []
    save_history()
    await update.message.reply_text(
        "🧹 تم مسح سجل النتائج.",
        reply_markup=KEYBOARD
    )



async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message.text.strip()
    uid = update.effective_user.id

    if message == "📊 الإحصائيات":
        await update.message.reply_text(
            stats_text(get_history(uid)),
            reply_markup=KEYBOARD
        )
        return

    if message == "🎯 تحليل الجولة":
        await update.message.reply_text(
            signal_text(get_history(uid)),
            reply_markup=KEYBOARD
        )
        return

    if message == "➕ إضافة نتيجة":
        await update.message.reply_text(
            "أرسل نتيجة واحدة أو عدة نتائج.\n"
            "مثال:\n1.45\n2.30\n4.80",
            reply_markup=KEYBOARD
        )
        return

    if message == "🔄 تحديث النتائج":
        data = get_history(uid)
        recent = data[-10:]

        if not recent:
            reply = "📭 لا توجد نتائج مسجلة حتى الآن."
        else:
            reply = (
                "🔄 آخر النتائج المسجلة:\n\n"
                + "\n".join(
                    f"{x:.2f}x" for x in reversed(recent)
                )
                + f"\n\n📊 مجموع النتائج: {len(data)}"
                + "\n\nتم تحديث عرض السجل."
            )

        await update.message.reply_text(
            reply,
            reply_markup=KEYBOARD
        )
        return

    if message == "🧹 مسح السجل":
        await clear_cmd(update, context)
        return

    if message == "ℹ️ المساعدة":
        await help_cmd(update, context)
        return

    values = parse_multipliers(message)

    if values is None:
        await update.message.reply_text(
            "❌ لم أتمكن من قراءة النتائج.\n"
            "أرسل أرقاماً مثل:\n1.45\n2.30\n4.80",
            reply_markup=KEYBOARD
        )
        return

    data = get_history(uid)
    data.extend(values)

    if len(data) > 500:
        del data[:-500]

    save_history()

    await update.message.reply_text(
        f"✅ تمت إضافة {len(values)} نتيجة بنجاح!\n"
        f"📊 مجموع النتائج المسجلة: {len(data)}\n\n"
        "استخدم زر 📊 الإحصائيات لعرض التحليل.",
        reply_markup=KEYBOARD
    )

def main():
    load_history()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("signal", signal_cmd))
    app.add_handler(CommandHandler("clear", clear_cmd))

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text)
    )

    print("PREDICTOR AVIATOR PRO is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
