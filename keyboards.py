from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta

# 1. Kontakt yuborish
contact_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Kontaktı jiberiw", request_contact=True)]],
    resize_keyboard=True,
    one_time_keyboard=True
)


# 2. Dinamik Asosiy Menyu (Adminlar va Userlar uchun)
def get_main_menu(is_admin: bool):
    buttons = [
        [KeyboardButton(text="👨‍⚕️ Shipakerler"), KeyboardButton(text="🗓 Qabıllawǵa jazılıw")],
        [KeyboardButton(text="☎️ Baylanis")]
    ]
    if is_admin:
        # Agar foydalanuvchi admin bo'lsa, menyuga Admin Panel tugmasini qo'shamiz
        buttons.append([KeyboardButton(text="⚙️ Admin Panel")])

    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


# 3. Adminlar uchun maxsus ichki menyu
admin_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👥 Paydalanıwshılar dizimi")],
        [KeyboardButton(text="🏠 Bas menyu")]
    ],
    resize_keyboard=True
)


# 4. Shifokorlar ro'yxati
async def get_doctors_kb(doctors):
    keyboard = [[InlineKeyboardButton(text=f"{doc.name} ({doc.specialty})", callback_data=f"doc_{doc.id}")] for doc in
                doctors]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# 5. Sanalarni tanlash
async def get_dates_kb():
    keyboard = []
    for i in range(3):
        date = (datetime.now() + timedelta(days=i)).strftime("%d-%m")
        keyboard.append([InlineKeyboardButton(text=f"📅 {date}", callback_data=f"date_{date}")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# 6. Vaqtlar jadvali
async def get_time_slots_kb(booked_slots):
    all_slots = ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"]
    keyboard = []
    row = []
    for slot in all_slots:
        btn_text = f"❌ {slot}" if slot in booked_slots else f"✅ {slot}"
        callback = "slot_booked" if slot in booked_slots else f"slot_{slot}"
        row.append(InlineKeyboardButton(text=btn_text, callback_data=callback))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row: keyboard.append(row)
    keyboard.append([InlineKeyboardButton(text="⬅️ Artqa", callback_data="back_to_doctors")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# 7. Tasdiqlash
confirm_kb = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="✅ Tastiyiqlaw", callback_data="confirm"),
        InlineKeyboardButton(text="❌ Biykar etiw", callback_data="cancel")
    ]
])


# 8. Admin boshqaruv tugmalari
def get_user_manage_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👑 Admin qılıw", callback_data=f"makeadmin_{user_id}")]
    ])