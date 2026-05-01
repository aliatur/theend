#!/usr/bin/env python3
"""
Bot Tử Vi Đại Kỵ - Telegram Bot
Phân tích Tứ Trụ, Ngày Đại Kỵ, Vượng/Suy theo Tiết Khí
"""

import logging
import json
import os
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ConversationHandler, ContextTypes, filters
)
from core.tutu import TuTruCalculator
from core.daiky import DaiKyEngine
from core.tietki import TietKiEngine
from core.profile import ProfileManager
from core.caodao import get_random_cao_dao

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ConversationHandler states
SETINFO_WAIT = 1

profile_manager = ProfileManager("data/profiles.json")
tietki_engine = TietKiEngine()
tutu_calc = TuTruCalculator(tietki_engine)
daiky_engine = DaiKyEngine(tutu_calc, tietki_engine)


# ─── /start ────────────────────────────────────────────────────────────────────
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    cao_dao = get_random_cao_dao()
    text = (
        f"✨ *Kính chào {user.first_name}!* ✨\n\n"
        f"_{cao_dao}_\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔮 *BOT TỬ VI ĐẠI KỴ* 🔮\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📜 *Danh sách lệnh:*\n\n"
        "🔹 /start — Chào hỏi & menu lệnh\n"
        "🔹 /setinfo — Nhập ngày/giờ sinh & giới tính\n"
        "🔹 /ngaydaiky — Xem ngày đại kỵ cả năm\n"
        "🔹 /homnay — Phân tích đại kỵ hôm nay\n"
        "🔹 /canhbao — Cảnh báo đại kỵ mạnh sắp tới\n"
        "🔹 /tutu — Xem Tứ Trụ đầy đủ\n"
        "🔹 /vuongsuy — Phân tích Vượng/Suy theo Tiết Khí\n"
        "🔹 /thangdaiky [tháng] — Xem đại kỵ 1 tháng cụ thể\n"
        "🔹 /dongpha — Phân tích ngày 'đồng pha 4 khung'\n"
        "🔹 /help — Hướng dẫn chi tiết\n\n"
        "⚡ Hãy bắt đầu bằng /setinfo để nhập thông tin sinh!"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /help ─────────────────────────────────────────────────────────────────────
async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📖 *HƯỚNG DẪN SỬ DỤNG*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 *Bước 1: Nhập thông tin*\n"
        "Dùng /setinfo và nhập theo định dạng:\n"
        "`DD-MM-YYYY-HH:MM-gioi_tinh`\n"
        "Ví dụ: `15-08-1990-14:30-nam`\n"
        "Hoặc: `15-08-1990-14:30-nu`\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 *Khái niệm Đại Kỵ:*\n"
        "• *Đại Kỵ* = ngày Can Chi xung khắc nặng với Tứ Trụ\n"
        "• *Đồng pha 4 khung* = cả 4 trụ (Năm/Tháng/Ngày/Giờ) đều xung hoặc khắc — cực kỵ\n"
        "• *Mức độ:* 🔴 Rất nặng | 🟠 Nặng | 🟡 Trung bình | 🟢 Nhẹ\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 *Tiết Khí & Vượng/Suy:*\n"
        "Bot tính Vượng/Suy dựa theo 24 Tiết Khí trong năm\n"
        "Mỗi ngũ hành có thời điểm Vượng-Tướng-Hưu-Tù-Tử khác nhau\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "💡 *Lưu ý:* Bot dùng lịch âm Việt Nam chuẩn\n"
        "Giờ sinh ảnh hưởng đến Trụ Giờ và toàn bộ phân tích!"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /setinfo ─────────────────────────────────────────────────────────────────
async def cmd_setinfo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📝 *NHẬP THÔNG TIN SINH*\n\n"
        "Vui lòng nhập theo định dạng:\n"
        "`DD-MM-YYYY-HH:MM-gioi_tinh`\n\n"
        "📌 *Ví dụ:*\n"
        "`15-08-1990-14:30-nam`\n"
        "`03-03-1985-06:00-nu`\n\n"
        "⚠️ Giờ sinh rất quan trọng cho Trụ Giờ!\n"
        "Nếu không biết giờ, nhập `00:00`\n\n"
        "👇 Nhập thông tin của bạn:"
    )
    await update.message.reply_text(text, parse_mode="Markdown")
    return SETINFO_WAIT


async def handle_setinfo_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    raw = update.message.text.strip()

    try:
        parts = raw.split("-")
        if len(parts) < 5:
            raise ValueError("Thiếu thông tin")

        day = int(parts[0])
        month = int(parts[1])
        year = int(parts[2])
        time_parts = parts[3].split(":")
        hour = int(time_parts[0])
        minute = int(time_parts[1]) if len(time_parts) > 1 else 0
        gender = parts[4].lower().strip()

        if gender not in ["nam", "nu", "nữ"]:
            raise ValueError("Giới tính phải là 'nam' hoặc 'nu'")
        if not (1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100):
            raise ValueError("Ngày tháng năm không hợp lệ")
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Giờ phút không hợp lệ")

        # Tính Tứ Trụ
        birth_dt = datetime(year, month, day, hour, minute)
        tutu = tutu_calc.calculate(birth_dt, gender)

        profile = {
            "day": day, "month": month, "year": year,
            "hour": hour, "minute": minute,
            "gender": gender,
            "tutu": tutu
        }
        profile_manager.save(user_id, profile)

        text = (
            f"✅ *Đã lưu thông tin thành công!*\n\n"
            f"📅 Ngày sinh: {day:02d}/{month:02d}/{year}\n"
            f"⏰ Giờ sinh: {hour:02d}:{minute:02d}\n"
            f"👤 Giới tính: {'Nam' if gender == 'nam' else 'Nữ'}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔮 *TỨ TRỤ CỦA BẠN:*\n"
            f"📌 Trụ Năm: *{tutu['year_pillar']['can']} {tutu['year_pillar']['chi']}*\n"
            f"📌 Trụ Tháng: *{tutu['month_pillar']['can']} {tutu['month_pillar']['chi']}*\n"
            f"📌 Trụ Ngày: *{tutu['day_pillar']['can']} {tutu['day_pillar']['chi']}*\n"
            f"📌 Trụ Giờ: *{tutu['hour_pillar']['can']} {tutu['hour_pillar']['chi']}*\n\n"
            f"🌟 Mệnh: *{tutu['menh']}*\n"
            f"💫 Ngũ Hành chủ: *{tutu['ngu_hanh_chu']}*\n\n"
            f"Dùng /ngaydaiky để xem ngày đại kỵ cả năm!"
        )
        await update.message.reply_text(text, parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(
            f"❌ *Lỗi nhập liệu:* {str(e)}\n\n"
            "Vui lòng nhập lại đúng định dạng:\n"
            "`DD-MM-YYYY-HH:MM-gioi_tinh`\n"
            "Ví dụ: `15-08-1990-14:30-nam`",
            parse_mode="Markdown"
        )
        return SETINFO_WAIT

    return ConversationHandler.END


async def cancel_setinfo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Đã hủy nhập thông tin.")
    return ConversationHandler.END


# ─── /tutu ────────────────────────────────────────────────────────────────────
async def cmd_tutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text(
            "⚠️ Bạn chưa nhập thông tin sinh!\nDùng /setinfo để nhập.",
            parse_mode="Markdown"
        )
        return

    tutu = profile["tutu"]
    birth_dt = datetime(profile["year"], profile["month"], profile["day"],
                        profile["hour"], profile["minute"])

    # Phân tích chi tiết từng trụ
    tietki_now = tietki_engine.get_current_tietki(datetime.now())
    vs_analysis = {}
    for pillar_key in ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"]:
        p = tutu[pillar_key]
        vs = tietki_engine.analyze_vuong_suy(p["ngu_hanh"], tietki_now["name"])
        vs_analysis[pillar_key] = vs

    text = (
        f"🔮 *TỨ TRỤ ĐẦY ĐỦ*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 {'Nam' if profile['gender'] == 'nam' else 'Nữ'} sinh {profile['day']:02d}/{profile['month']:02d}/{profile['year']} "
        f"lúc {profile['hour']:02d}:{profile['minute']:02d}\n\n"
    )

    pillar_names = {
        "year_pillar": "📅 Trụ NĂM",
        "month_pillar": "📆 Trụ THÁNG",
        "day_pillar": "📋 Trụ NGÀY (Nhật Chủ)",
        "hour_pillar": "⏰ Trụ GIỜ"
    }

    for key, label in pillar_names.items():
        p = tutu[key]
        vs = vs_analysis[key]
        vs_emoji = {"Vượng": "🔥", "Tướng": "⚡", "Hưu": "💤", "Tù": "🔒", "Tử": "❄️"}.get(vs["trang_thai"], "❓")

        text += (
            f"*{label}:* {p['can']} {p['chi']}\n"
            f"  • Thiên Can: {p['can']} ({p['can_hanh']})\n"
            f"  • Địa Chi: {p['chi']} ({p['chi_hanh']})\n"
            f"  • Tàng Can: {', '.join(p['tang_can'])}\n"
            f"  • Trạng thái: {vs_emoji} {vs['trang_thai']}\n\n"
        )

    text += (
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🌟 *Mệnh:* {tutu['menh']}\n"
        f"💫 *Ngũ Hành chủ:* {tutu['ngu_hanh_chu']}\n"
        f"⚖️ *Nhật Chủ:* {tutu['nhat_chu']}\n"
        f"🎯 *Dụng Thần:* {tutu['dung_than']}\n"
        f"🚫 *Kỵ Thần:* {tutu['ky_than']}\n\n"
        f"📍 *Tiết Khí hiện tại:* {tietki_now['name']}\n"
        f"({tietki_now['start_date'].strftime('%d/%m')} – {tietki_now['end_date'].strftime('%d/%m/%Y')})"
    )

    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /vuongsuy ───────────────────────────────────────────────────────────────
async def cmd_vuongsuy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text("⚠️ Dùng /setinfo trước!", parse_mode="Markdown")
        return

    tutu = profile["tutu"]
    now = datetime.now()
    nhat_chu_hanh = tutu["day_pillar"]["can_hanh"]

    text = (
        f"📊 *PHÂN TÍCH VƯỢNG/SUY THEO TIẾT KHÍ*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 Nhật Chủ: *{tutu['day_pillar']['can']}* ({nhat_chu_hanh})\n\n"
        f"📅 *Trạng thái 12 tháng tới:*\n\n"
    )

    current_month = now.month
    current_year = now.year

    for i in range(12):
        m = ((current_month - 1 + i) % 12) + 1
        y = current_year + ((current_month - 1 + i) // 12)
        check_date = datetime(y, m, 15)
        tietki = tietki_engine.get_current_tietki(check_date)
        vs = tietki_engine.analyze_vuong_suy(nhat_chu_hanh, tietki["name"])
        vs_emoji = {"Vượng": "🔥", "Tướng": "⚡", "Hưu": "💤", "Tù": "🔒", "Tử": "❄️"}.get(vs["trang_thai"], "❓")
        label = "◀️ *Hiện tại*" if i == 0 else ""

        text += (
            f"{vs_emoji} *T{m}/{y}* — {tietki['name']}: "
            f"*{vs['trang_thai']}* ({vs['diem']} điểm) {label}\n"
        )

    text += (
        f"\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔥 Vượng (10đ) | ⚡ Tướng (7đ) | 💤 Hưu (4đ) | 🔒 Tù (2đ) | ❄️ Tử (0đ)"
    )

    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /ngaydaiky ──────────────────────────────────────────────────────────────
async def cmd_ngaydaiky(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text("⚠️ Dùng /setinfo trước!", parse_mode="Markdown")
        return

    now = datetime.now()
    year = now.year

    # Keyboard chọn tháng
    keyboard = []
    row = []
    for m in range(1, 13):
        row.append(InlineKeyboardButton(f"T{m}", callback_data=f"daiky_month_{m}_{year}"))
        if len(row) == 4:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append([
        InlineKeyboardButton("📋 Xem cả năm (tóm tắt)", callback_data=f"daiky_year_{year}")
    ])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        f"📅 *NGÀY ĐẠI KỴ NĂM {year}*\n\n"
        "Chọn tháng để xem chi tiết hoặc xem tóm tắt cả năm:",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )


async def callback_daiky(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await query.edit_message_text("⚠️ Dùng /setinfo trước!")
        return

    data = query.data
    tutu = profile["tutu"]

    if data.startswith("daiky_month_"):
        parts = data.split("_")
        month = int(parts[2])
        year = int(parts[3])
        text = _build_month_daiky(tutu, month, year, daiky_engine, tietki_engine)

        keyboard = [[InlineKeyboardButton("🔙 Chọn tháng khác", callback_data=f"back_months_{year}")]]
        await query.edit_message_text(text, parse_mode="Markdown",
                                       reply_markup=InlineKeyboardMarkup(keyboard))

    elif data.startswith("daiky_year_"):
        year = int(data.split("_")[2])
        text = _build_year_summary(tutu, year, daiky_engine)
        await query.edit_message_text(text, parse_mode="Markdown")

    elif data.startswith("back_months_"):
        year = int(data.split("_")[2])
        keyboard = []
        row = []
        for m in range(1, 13):
            row.append(InlineKeyboardButton(f"T{m}", callback_data=f"daiky_month_{m}_{year}"))
            if len(row) == 4:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([
            InlineKeyboardButton("📋 Xem cả năm (tóm tắt)", callback_data=f"daiky_year_{year}")
        ])
        await query.edit_message_text(
            f"📅 *NGÀY ĐẠI KỴ NĂM {year}*\n\nChọn tháng:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )


def _build_month_daiky(tutu, month, year, daiky_engine, tietki_engine):
    days = daiky_engine.get_month_daiky(tutu, month, year)
    month_names = ["", "Một", "Hai", "Ba", "Tư", "Năm", "Sáu",
                   "Bảy", "Tám", "Chín", "Mười", "Mười Một", "Mười Hai"]
    tietki = tietki_engine.get_tietki_of_month(month, year)

    text = (
        f"📅 *THÁNG {month} ({month_names[month]}) — {year}*\n"
        f"🌿 Tiết Khí: *{tietki}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    if not days:
        text += "✅ Tháng này không có ngày đại kỵ đáng lo ngại!\n"
        return text

    # Nhóm theo mức độ
    rat_nang = [d for d in days if d["level"] == 4]
    nang = [d for d in days if d["level"] == 3]
    trung = [d for d in days if d["level"] == 2]
    nhe = [d for d in days if d["level"] == 1]

    if rat_nang:
        text += "🔴 *CỰC KỴ (Đồng pha 4 khung):*\n"
        for d in rat_nang:
            text += f"  • Ngày {d['date']} ({d['can_chi']}) — {d['reason']}\n"
        text += "\n"

    if nang:
        text += "🟠 *ĐẠI KỴ NẶNG:*\n"
        for d in nang:
            text += f"  • Ngày {d['date']} ({d['can_chi']}) — {d['reason']}\n"
        text += "\n"

    if trung:
        text += "🟡 *ĐẠI KỴ TRUNG BÌNH:*\n"
        for d in trung:
            text += f"  • Ngày {d['date']} ({d['can_chi']})\n"
        text += "\n"

    if nhe:
        text += "🟢 *KỴ NHẸ (lưu ý):*\n"
        for d in nhe:
            text += f"  • Ngày {d['date']} ({d['can_chi']})\n"
        text += "\n"

    text += (
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 Tổng: {len(days)} ngày kỵ "
        f"({len(rat_nang)}🔴 {len(nang)}🟠 {len(trung)}🟡 {len(nhe)}🟢)"
    )
    return text


def _build_year_summary(tutu, year, daiky_engine):
    text = f"📅 *TÓM TẮT ĐẠI KỴ NĂM {year}*\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
    total_critical = 0

    for month in range(1, 13):
        days = daiky_engine.get_month_daiky(tutu, month, year)
        critical = [d for d in days if d["level"] >= 3]
        total_critical += len(critical)

        level_icons = ""
        for d in days:
            if d["level"] == 4:
                level_icons += "🔴"
            elif d["level"] == 3:
                level_icons += "🟠"
            elif d["level"] == 2:
                level_icons += "🟡"
            elif d["level"] == 1:
                level_icons += "🟢"

        count_str = f"{len(days)} ngày" if days else "✅ An toàn"
        text += f"*T{month:02d}:* {count_str} {level_icons}\n"

    text += f"\n━━━━━━━━━━━━━━━━━━━━━━\n"
    text += f"⚠️ Tổng ngày cần tránh: *{total_critical}* ngày nặng"
    return text


# ─── /thangdaiky ─────────────────────────────────────────────────────────────
async def cmd_thang_daiky(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text("⚠️ Dùng /setinfo trước!", parse_mode="Markdown")
        return

    args = context.args
    now = datetime.now()

    try:
        month = int(args[0]) if args else now.month
        year = int(args[1]) if len(args) > 1 else now.year
        if not (1 <= month <= 12):
            raise ValueError
    except (ValueError, IndexError):
        await update.message.reply_text(
            "❌ Dùng: /thangdaiky [tháng] [năm]\nVí dụ: `/thangdaiky 8 2025`",
            parse_mode="Markdown"
        )
        return

    tutu = profile["tutu"]
    text = _build_month_daiky(tutu, month, year, daiky_engine, tietki_engine)
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /homnay ─────────────────────────────────────────────────────────────────
async def cmd_homnay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text("⚠️ Dùng /setinfo trước!", parse_mode="Markdown")
        return

    tutu = profile["tutu"]
    now = datetime.now()
    analysis = daiky_engine.analyze_day(tutu, now)
    tietki = tietki_engine.get_current_tietki(now)
    nhat_chu = tutu["day_pillar"]["can"]
    vs = tietki_engine.analyze_vuong_suy(tutu["day_pillar"]["can_hanh"], tietki["name"])
    vs_emoji = {"Vượng": "🔥", "Tướng": "⚡", "Hưu": "💤", "Tù": "🔒", "Tử": "❄️"}.get(vs["trang_thai"], "❓")

    level_text = {
        0: "✅ *AN TOÀN* — Ngày tốt, có thể làm việc lớn",
        1: "🟢 *KỴ NHẸ* — Cẩn thận nhỏ, tránh ký kết quan trọng",
        2: "🟡 *TRUNG BÌNH* — Nên hạn chế việc lớn, xuất hành cẩn thận",
        3: "🟠 *ĐẠI KỴ NẶNG* — Tránh đầu tư, ký hợp đồng, xuất hành xa",
        4: "🔴 *CỰC KỴ — ĐỒNG PHA 4 KHUNG* — KHÔNG làm việc hệ trọng!"
    }

    text = (
        f"📅 *HÔM NAY: {now.strftime('%d/%m/%Y')}*\n"
        f"🀄 Can Chi: *{analysis['can_chi']}*\n"
        f"🌿 Tiết Khí: *{tietki['name']}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🎯 *Nhật Chủ {nhat_chu}:* {vs_emoji} {vs['trang_thai']} hôm nay ({vs['diem']}đ)\n\n"
        f"⚡ *Mức độ kỵ:*\n{level_text.get(analysis['level'], '❓')}\n\n"
    )

    if analysis["reasons"]:
        text += "📌 *Lý do:*\n"
        for r in analysis["reasons"]:
            text += f"  • {r}\n"
        text += "\n"

    if analysis["dongpha_detail"]:
        text += "🚨 *Chi tiết Đồng Pha:*\n"
        for d in analysis["dongpha_detail"]:
            text += f"  {d}\n"
        text += "\n"

    # Lời khuyên
    if analysis["level"] == 0:
        text += "💡 *Lời khuyên:* Ngày thuận lợi, có thể làm việc lớn!"
    elif analysis["level"] == 1:
        text += "💡 *Lời khuyên:* Bình thường, tránh ký kết quan trọng."
    elif analysis["level"] == 2:
        text += "💡 *Lời khuyên:* Hạn chế việc lớn, giữ bình tâm."
    elif analysis["level"] == 3:
        text += "💡 *Lời khuyên:* Ở nhà nghỉ ngơi, đừng khởi sự việc mới."
    elif analysis["level"] == 4:
        text += "🚨 *Lời khuyên:* TUYỆT ĐỐI tránh mọi việc hệ trọng hôm nay!"

    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /canhbao ─────────────────────────────────────────────────────────────────
async def cmd_canhbao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text("⚠️ Dùng /setinfo trước!", parse_mode="Markdown")
        return

    args = context.args
    days_ahead = 30
    try:
        if args:
            days_ahead = int(args[0])
            days_ahead = max(1, min(days_ahead, 90))
    except ValueError:
        pass

    tutu = profile["tutu"]
    now = datetime.now()
    upcoming = []

    for i in range(days_ahead):
        check_date = now + timedelta(days=i)
        analysis = daiky_engine.analyze_day(tutu, check_date)
        if analysis["level"] >= 3:
            upcoming.append({
                "date": check_date,
                "analysis": analysis,
                "days_from_now": i
            })

    text = (
        f"🚨 *CẢNH BÁO ĐẠI KỴ MẠNH*\n"
        f"📅 Trong {days_ahead} ngày tới\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    if not upcoming:
        text += f"✅ *Tốt lành!* Không có ngày đại kỵ mạnh trong {days_ahead} ngày tới.\n"
    else:
        for item in upcoming:
            d = item["date"]
            a = item["analysis"]
            days_left = item["days_from_now"]
            level_emoji = "🔴" if a["level"] == 4 else "🟠"
            level_text = "CỰC KỴ" if a["level"] == 4 else "ĐẠI KỴ NẶNG"

            if days_left == 0:
                when = "HÔM NAY!"
            elif days_left == 1:
                when = "NGÀY MAI!"
            else:
                when = f"Còn {days_left} ngày"

            text += (
                f"{level_emoji} *{d.strftime('%d/%m/%Y')}* ({a['can_chi']})\n"
                f"   ⚠️ {level_text} — {when}\n"
                f"   📌 {'; '.join(a['reasons'][:2])}\n\n"
            )

    text += (
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💡 Dùng `/canhbao 60` để xem 60 ngày tới"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /dongpha ─────────────────────────────────────────────────────────────────
async def cmd_dongpha(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    profile = profile_manager.load(user_id)
    if not profile:
        await update.message.reply_text("⚠️ Dùng /setinfo trước!", parse_mode="Markdown")
        return

    tutu = profile["tutu"]
    now = datetime.now()

    text = (
        f"⚡ *PHÂN TÍCH ĐỒNG PHA 4 KHUNG*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🔮 *Khái niệm:* 'Đồng pha 4 khung' xảy ra khi\n"
        f"ngày hiện tại có Can/Chi XUNG hoặc KHẮC với\n"
        f"CẢ 4 trụ (Năm + Tháng + Ngày + Giờ) của bạn.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 *Tứ Trụ của bạn:*\n"
        f"  Năm: *{tutu['year_pillar']['can']} {tutu['year_pillar']['chi']}*\n"
        f"  Tháng: *{tutu['month_pillar']['can']} {tutu['month_pillar']['chi']}*\n"
        f"  Ngày: *{tutu['day_pillar']['can']} {tutu['day_pillar']['chi']}*\n"
        f"  Giờ: *{tutu['hour_pillar']['can']} {tutu['hour_pillar']['chi']}*\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔴 *Ngày ĐỒNG PHA 4 KHUNG trong 3 tháng tới:*\n\n"
    )

    critical_days = []
    for i in range(90):
        check_date = now + timedelta(days=i)
        analysis = daiky_engine.analyze_day(tutu, check_date)
        if analysis["level"] == 4:
            critical_days.append((check_date, analysis))

    if not critical_days:
        text += "✅ *Không có ngày Đồng Pha 4 Khung trong 3 tháng tới!*\n"
    else:
        for d, a in critical_days:
            text += f"🔴 *{d.strftime('%d/%m/%Y')}* ({a['can_chi']})\n"
            for detail in a["dongpha_detail"]:
                text += f"   {detail}\n"
            text += "\n"

    text += (
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ Tổng: *{len(critical_days)} ngày* Đồng Pha 4 Khung trong 90 ngày tới"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

    application = Application.builder().token(token).build()

    # ConversationHandler cho /setinfo
    setinfo_handler = ConversationHandler(
        entry_points=[CommandHandler("setinfo", cmd_setinfo)],
        states={
            SETINFO_WAIT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_setinfo_input)
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_setinfo)]
    )

    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(setinfo_handler)
    application.add_handler(CommandHandler("tutu", cmd_tutu))
    application.add_handler(CommandHandler("vuongsuy", cmd_vuongsuy))
    application.add_handler(CommandHandler("ngaydaiky", cmd_ngaydaiky))
    application.add_handler(CommandHandler("thangdaiky", cmd_thang_daiky))
    application.add_handler(CommandHandler("homnay", cmd_homnay))
    application.add_handler(CommandHandler("canhbao", cmd_canhbao))
    application.add_handler(CommandHandler("dongpha", cmd_dongpha))
    application.add_handler(CallbackQueryHandler(callback_daiky))

    logger.info("Bot đang chạy...")
    application.run_polling()


if __name__ == "__main__":
    main()
