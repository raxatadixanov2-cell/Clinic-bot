from sqlalchemy import BigInteger, String, select, Boolean
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

# Ma'lumotlar bazasi ulanishi
engine = create_async_engine("sqlite+aiosqlite:///clinic.db")
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

# Foydalanuvchilar jadvali - ID larni ushlab qolish uchun
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)

# Shifokorlar jadvali
class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    specialty: Mapped[str] = mapped_column(String(100))

# Arizalar jadvali
class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger) # Telegram ID
    user_name: Mapped[str] = mapped_column(String(100))
    user_phone: Mapped[str] = mapped_column(String(20))
    doctor_name: Mapped[str] = mapped_column(String(100))
    date_time: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), default="Kutilmekte")

# Bazani ishga tushirish funksiyasi
async def init_db():
    async with engine.begin() as conn:
        # Jadvallarni yaratish
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        # Agar shifokorlar bo'lmasa, ularni qo'shish
        res = await session.execute(select(Doctor))
        if not res.scalars().all():
            session.add_all([
                Doctor(name="Dr. Alisherov", specialty="Stomatolog"),
                Doctor(name="Dr. Malika", specialty="Terapevt"),
                Doctor(name="Dr. Karimov", specialty="Xirurg")
            ])
            await session.commit()
            print("Shifokorlar ro'yxati bazaga yuklandi.")