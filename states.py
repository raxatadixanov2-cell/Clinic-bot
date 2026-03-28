from aiogram.fsm.state import StatesGroup, State

class AppointmentStates(StatesGroup):
    choosing_doctor = State()
    choosing_date = State()
    choosing_time = State()
    entering_phone = State()
    confirming = State()