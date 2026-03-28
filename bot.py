import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, update

from config import TOKEN, ADMIN_ID
from database import init_db, async_session, Doctor, Appointment, User
import keyboards as kb
from states import AppointmentStates

# Logging sozlamalari
logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
dp = Dispatcher()


# --- YORDAMCHI FUNKSIYALAR ---

async def get_all_admins():
    """Bazadagi barcha adminlarni va Super Adminni ro'yxatga oladi"""
    async with async_session() as session:
        result = await session.execute(select(User.user_id).where(User.is_admin == True))
        admin_ids = list(result.scalars().all())
        s_admin = int(ADMIN_ID)
        if s_admin not in admin_ids:
            admin_ids.append(s_admin)
        return admin_ids


async def is_user_admin(user_id: int):
    """Foydalanuvchi admin ekanligini tekshiradi"""
    admins = await get_all_admins()
    return user_id in admins


async def broadcast_to_admins(text, parse_mode="Markdown"):
    """Barcha adminlarga ariza haqida xabar berish"""
    admins = await get_all_admins()
    for admin_id in admins:
        try:
            await bot.send_message(admin_id, text, parse_mode=parse_mode)
        except Exception as e:
            logging.error(f"Admin {admin_id}ga xabar yuborishda xato: {e}")


# --- ASOSIY HANDLERLAR ---

@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    async with async_session() as session:
        user_check = await session.execute(select(User).where(User.user_id == message.from_user.id))
        if not user_check.scalar():
            session.add(User(
                user_id=message.from_user.id,
                full_name=message.from_user.full_name,
                is_admin=False
            ))
            await session.commit()

    await state.clear()
    # Foydalanuvchi admin bo'lsa, admin tugmasi bor menyuni chiqaramiz
    is_admin = await is_user_admin(message.from_user.id)
    await message.answer("Xosh keldińiz! Klinika menyusın tańlań.",
                         reply_markup=kb.get_main_menu(is_admin))


# --- ADMIN PANEL BOSHQUROVI ---

@dp.message(F.text == "⚙️ Admin Panel")
@dp.message(Command("admin_panel"))
async def show_admin_panel(message: types.Message):
    if await is_user_admin(message.from_user.id):
        await message.answer("⚙️ Admin basqarıw paneline xosh keldińiz:", reply_markup=kb.admin_menu)
    else:
        await message.answer("❌ Sizda bu bo'limga kirish huquqi yo'q.")


@dp.message(F.text == "👥 Paydalanıwshılar dizimi")
async def list_users_admin(message: types.Message):
    if await is_user_admin(message.from_user.id):
        async with async_session() as session:
            users_result = await session.execute(select(User))
            users = users_result.scalars().all()

            await message.answer(f"📊 Jámi paydalanıwshılar: {len(users)}")
            for u in users:
                role = "👑 Admin" if u.is_admin or u.user_id == int(ADMIN_ID) else "👤 Paydalanıwshı"
                status_text = f"👤 **{u.full_name}**\n🆔 ID: `{u.user_id}`\n🎭 Role: {role}"

                # Faqat Super Admin (configdagi ID) boshqalarni admin qila oladi
                markup = kb.get_user_manage_kb(u.user_id) if not u.is_admin and message.from_user.id == int(
                    ADMIN_ID) else None
                await message.answer(status_text, reply_markup=markup, parse_mode="Markdown")


@dp.callback_query(F.data.startswith("makeadmin_"))
async def process_make_admin(callback: types.CallbackQuery):
    if callback.from_user.id == int(ADMIN_ID):
        target_id = int(callback.data.split("_")[1])
        async with async_session() as session:
            await session.execute(update(User).where(User.user_id == target_id).values(is_admin=True))
            await session.commit()

            await callback.answer("✅ Admin etip tayınlandı!", show_alert=True)
            await callback.message.edit_reply_markup(reply_markup=None)
            try:
                await bot.send_message(target_id, "🎉 Siz ushbu botda **Admin** etib tayinlandingiz!")
            except:
                pass
    else:
        await callback.answer("⚠️ Faqat Super Admin buni bajara oladi!", show_alert=True)


@dp.message(F.text == "🏠 Bas menyu")
async def back_to_main(message: types.Message):
    is_admin = await is_user_admin(message.from_user.id)
    await message.answer("🏠 Bas menyuǵa qaytıńız:", reply_markup=kb.get_main_menu(is_admin))


# --- ARIZA JARAYONI (FSM) ---

@dp.message(F.text.contains("jazılıw"))
async def start_appointment(message: types.Message, state: FSMContext):
    async with async_session() as session:
        doctors_res = await session.execute(select(Doctor))
        doctors = doctors_res.scalars().all()
        await message.answer("Shipakerdi tan'lan':", reply_markup=await kb.get_doctors_kb(doctors))
        await state.set_state(AppointmentStates.choosing_doctor)


@dp.callback_query(AppointmentStates.choosing_doctor, F.data.startswith("doc_"))
async def doctor_chosen(callback: types.CallbackQuery, state: FSMContext):
    doc_id = int(callback.data.split("_")[1])
    async with async_session() as session:
        doctor = await session.get(Doctor, doc_id)
        await state.update_data(doctor_id=doc_id, doctor_name=doctor.name)
        await callback.message.edit_text(f"👨‍⚕️ {doctor.name} ushın sananı tańlań:",
                                         reply_markup=await kb.get_dates_kb())
        await state.set_state(AppointmentStates.choosing_date)


@dp.callback_query(AppointmentStates.choosing_date, F.data.startswith("date_"))
async def date_chosen(callback: types.CallbackQuery, state: FSMContext):
    date = callback.data.split("_")[1]
    await state.update_data(chosen_date=date)
    data = await state.get_data()
    async with async_session() as session:
        result = await session.execute(select(Appointment.date_time).where(
            Appointment.doctor_name == data['doctor_name'], Appointment.date_time.contains(date)))
        booked_slots = [t.split(" ")[0] for t in result.scalars().all()]
        await callback.message.edit_text(f"📅 {date} kúni ushın waqıttı tańlań:",
                                         reply_markup=await kb.get_time_slots_kb(booked_slots))
        await state.set_state(AppointmentStates.choosing_time)


@dp.callback_query(AppointmentStates.choosing_time, F.data.startswith("slot_"))
async def time_chosen(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(chosen_time=callback.data.split("_")[1])
    try:
        await callback.message.delete()
    except:
        pass
    await callback.message.answer("📱 Tómendegi túyme arqalı kontaktıńızdı jiberiń:", reply_markup=kb.contact_kb)
    await state.set_state(AppointmentStates.entering_phone)


@dp.message(AppointmentStates.entering_phone, F.contact)
async def contact_received(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number, user_name=message.from_user.full_name)
    data = await state.get_data()
    summary = (f"❓ Maǵlıwmatlardı tastıyıqlaysızba?\n\n👨‍⚕️ Shipaker: {data['doctor_name']}\n"
               f"📅 Waqıt: {data['chosen_time']} ({data['chosen_date']})\n📞 Tel: {data['phone']}")
    await message.answer(summary, reply_markup=kb.confirm_kb)
    await state.set_state(AppointmentStates.confirming)


@dp.callback_query(AppointmentStates.confirming, F.data == "confirm")
async def process_confirm(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    full_time = f"{data['chosen_time']} ({data['chosen_date']})"
    async with async_session() as session:
        new_app = Appointment(user_id=callback.from_user.id, user_name=data['user_name'],
                              user_phone=data['phone'], doctor_name=data['doctor_name'], date_time=full_time)
        session.add(new_app)
        await session.commit()

    admin_msg = (f"🆕 **JAN'A ARZA!**\n\n🆔 ID: `{callback.from_user.id}`\n👤 Nawqas: {data['user_name']}\n"
                 f"📞 Tel: {data['phone']}\n👨‍⚕️ Shipaker: {data['doctor_name']}\n📅 Waqit: {full_time}\n\n"
                 f"💬 Juwap beriw ushın usı xabarǵa 'reply' qılıń.")
    await broadcast_to_admins(admin_msg)

    try:
        await callback.message.delete()
    except:
        pass
    is_admin = await is_user_admin(callback.from_user.id)
    await callback.message.answer("✅ Arzańız qabıllandı!", reply_markup=kb.get_main_menu(is_admin))
    await state.clear()


# --- ADMIN REPLY ---

@dp.message(F.reply_to_message)
async def admin_reply_handler(message: types.Message):
    if await is_user_admin(message.from_user.id):
        try:
            original_text = message.reply_to_message.text
            if "🆔 ID:" in original_text:
                target_id = original_text.split("🆔 ID:")[1].split("\n")[0].strip()
                await bot.send_message(target_id, f"👨‍⚕️ **Klinika admininen juwap:**\n\n{message.text}",
                                       parse_mode="Markdown")
                await message.answer("✅ Juwabıńız jiberildi.")
        except Exception as e:
            logging.error(f"Reply error: {e}")


# --- BOSHQA ---

@dp.message(F.text.contains("Shipakerler"))
async def list_doctors(message: types.Message):
    async with async_session() as session:
        doctors_res = await session.execute(select(Doctor))
        text = "👨‍⚕️ **Bizdiń shipakerler:**\n\n"
        for d in doctors_res.scalars().all():
            text += f"• {d.name} - {d.specialty}\n"
        await message.answer(text, parse_mode="Markdown")


@dp.message(F.text.contains("Baylanis"))
async def contact_info(message: types.Message):
    await message.answer("📞 **Baylanis:** +998 90 123 45 67\n📍 **Ma'nzil:** No'kis q., Tele centr.",
                         parse_mode="Markdown")


@dp.callback_query(F.data == "cancel")
async def process_cancel(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    try:
        await callback.message.delete()
    except:
        pass
    is_admin = await is_user_admin(callback.from_user.id)
    await callback.message.answer("❌ Biykar etildi.", reply_markup=kb.get_main_menu(is_admin))


async def main():
    await init_db()
    print("Bot iske tu'sti...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
