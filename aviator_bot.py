"""
PREDICTOR AVIATOR PRO — Telegram statistics bot
Important: This bot does NOT predict or access future Aviator rounds.
It analyzes only multipliers manually entered by the user.
Python 3.10+
Install: pip install python-telegram-bot==21.10
Run (Linux/macOS): export TELEGRAM_BOT_TOKEN="YOUR_TOKEN" && python aviator_bot.py
Run (Windows PowerShell): $env:TELEGRAM_BOT_TOKEN="YOUR_TOKEN"; python aviator_bot.py
"""

import os
import statistics
from collections import Counter
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Set TELEGRAM_BOT_TOKEN environment variable first.")

# In-memory per-user history. It resets when the bot restarts.
histories = {}

KEYBOARD = ReplyKeyboardMarkup(
    [["📊 الإحصائيات", "🎯 تحليل الجولة"],
     ["➕ إضافة نتيجة", "🧹 مسح السجل"],
     ["ℹ️ المساعدة"]],
    resize_keyboard=True
)

WELCOME = (
    "🚀 أهلاً بك في PREDICTOR AVIATOR PRO\n\n"
    "بوت إحصائي لتحليل النتائج التي تدخلها بنفسك.\n"
    "لا يستطيع معرفة المضاعف القادم أو ضمان الربح.\n\n"
    "أرسل مضاعفاً مثل: 1.45 أو 3.20 أو 12.5\n"
    "أو استخدم الأزرار بالأسفل."
)

HELP = (
    "📌 طريقة الاستخدام:\n"
    "• أرسل مضاعف الجولة كرقم، مثال: 1.45\n"
    "• /stats لعرض الإحصائيات\n"
    "• /signal لتحليل السجل وإظهار تنبيه مخاطر\n"
    "• /clear لمسح سجلّك\n\n"
    "هذا تحليل وصفي لنتائج سابقة فقط، وليس توقعاً للجولة التالية."
)

def get_history(user_id):
    return histories.setdefault(user_id, [])

def stats_text(data):
    if not data:
        return "لا توجد نتائج بعد. أرسل مضاعفاً مثل 1.45 لإضافته."
    n = len(data)
    low = sum(x < 2 for x in data)
    mid = sum(2 <= x < 10 for x in data)
    high = sum(x >= 10 for x in data)
    avg = statistics.mean(data)
    med = statistics.median(data)
    best = max(data)
    recent = data[-10:]
    recent_low = sum(x < 2 for x in recent)
    return (
        f"📊 إحصائيات سجلّك ({n} جولة)\n\n"
        f"• المتوسط: {avg:.2f}x\n"
        f"• الوسيط: {med:.2f}x\n"
        f"• أعلى نتيجة مسجلة: {best:.2f}x\n\n"
        f"• أقل من 2x: {low} ({low/n*100:.1f}%)\n"
        f"• من 2x إلى أقل من 10x: {mid} ({mid/n*100:.1f}%)\n"
        f"• 10x أو أكثر: {high} ({high/n*100:.1f}%)\n\n"
        f"آخر 10 جولات: {recent_low}/{len(recent)} أقل من 2x."
    )

def signal_text(data):
    if len(data) < 10:
        return (
            "🎯 التحليل غير كافٍ\n"
            f"لديك {len(data)} نتائج فقط؛ أدخل 10 نتائج على الأقل.\n\n"
            "لا توجد إشارة موثوقة للجولة القادمة."
        )
    recent = data[-10:]
    low_rate = sum(x < 2 for x in recent) / len(recent)
    if low_rate >= 0.7:
        status = "⚠️ مخاطرة مرتفعة في العينة الأخيرة"
    elif low_rate >= 0.4:
        status = "🟡 نتائج متباينة في العينة الأخيرة"
    else:
        status = "ℹ️ نسبة النتائج الأقل من 2x كانت أقل في العينة الأخيرة"
    return (
        "🎯 تقرير إحصائي — آخر 10 جولات\n\n"
        f"{status}\n"
        f"نسبة النتائج الأقل من 2x: {low_rate*100:.0f}%\n\n"
        "هذا وصف للماضي فقط. لا يعني أن الجولة القادمة سترتفع أو تنخفض، "
        "ولا توجد أفضلية مضمونة أو توقيت مضمون للسحب."
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, reply_markup=KEYBOARD)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP, reply_markup=KEYBOARD)

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(stats_text(get_history(update.effective_user.id)),
                                    reply_markup=KEYBOARD)

async def signal_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(signal_text(get_history(update.effective_user.id)),
                                    reply_markup=KEYBOARD)

async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    histories[update.effective_user.id] = []
    await update.message.reply_text("🧹 تم مسح سجل النتائج.", reply_markup=KEYBOARD)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    uid = update.effective_user.id

    if text == "📊 الإحصائيات":
        await update.message.reply_text(stats_text(get_history(uid)), reply_markup=KEYBOARD)
        return
    if text == "🎯 تحليل الجولة":
        await update.message.reply_text(signal_text(get_history(uid)), reply_markup=KEYBOARD)
        return
    if text == "➕ إضافة نتيجة":
        await update.message.reply_text("أرسل المضاعف كرقم، مثال: 1.45")
        return
    if text == "🧹 مسح السجل":
        await clear_cmd(update, context)
        return
    if text == "ℹ️ المساعدة":
        await help_cmd(update, context)
        return

    try:
        value = float(text.lower().replace("x", "").replace(",", ".").strip())
        if value < 1 or value > 1_000_000:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "لم أفهم الرقم. أرسل مضاعفاً مثل 1.45 أو اضغط «ℹ️ المساعدة».",
            reply_markup=KEYBOARD
        )
        return

    data = get_history(uid)
    data.append(value)
    if len(data) > 500:
        del data[:-500]
    await update.message.reply_text(
        f"✅ تمت إضافة النتيجة: {value:.2f}x\n"
        f"عدد النتائج المسجلة: {len(data)}\n\n"
        "تذكير: النتائج السابقة لا تكشف نتيجة الجولة القادمة.",
        reply_markup=KEYBOARD
    )

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("signal", signal_cmd))
    app.add_handler(CommandHandler("clear", clear_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("PREDICTOR AVIATOR PRO is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
