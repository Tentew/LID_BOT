import asyncio
from aiogram import Bot, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand, CallbackQuery
from aiogram import Dispatcher
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

import asyncpg

stg = MemoryStorage()
Bot_token = Bot(token="",
                default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=stg)

database_url = "postgresql://postgres:@localhost:5432/poseidon_bot"

class UserStates(StatesGroup):
    name_user = State()
    number_user = State()
    name_project = State()
    about = State()
    money = State()
    bad = State()
    cool = State()
    
async def create_db():
    return await asyncpg.connect(database_url)

async def create_db_table():
    conn = await create_db()
    try:
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS applications (
                id SERIAL PRIMARY KEY,
                user_id BIGINT,
                username VARCHAR(100),
                name VARCHAR(100),
                phone VARCHAR(20),
                project_name TEXT,
                description TEXT,
                budget VARCHAR(100),
                created_at TIMESTAMP DEFAULT NOW()
            )
                           ''')
    
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS feedbacks (
                id SERIAL PRIMARY KEY,
                user_id BIGINT,
                rating VARCHAR(50),
                feedback_text TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
        ''')
        print("✅ Таблицы созданы/проверены")
    finally:
        await conn.close()
        
async def save_db(user_data: dict, user_id: int, username: str):
    conn = await create_db()
    try:
        await conn.execute('''
            INSERT INTO applications (user_id, username, name, phone, project_name, description, budget)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
                           ''', user_id, username,
                           user_data.get('name'),
                           user_data.get('number'),
                           user_data.get('project'),
                           user_data.get('about'),
                           user_data.get('money')
                           )
    finally:
        await conn.close()
    
async def save_feedback(user_id: int, rating: str, feedback_text: str = None):
    conn = await create_db()
    try:
        await conn.execute('''
            INSERT INTO feedbacks (user_id, rating, feedback_text)
            VALUES ($1, $2, $3)
        ''', user_id, rating, feedback_text)
    finally:
        await conn.close()
    
def button_edit():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Изменить предыдущий ответ", callback_data= "insert")]
    ])

def ozenka():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Оценить работу бота", callback_data="itog")]
    ])

def phone_format(phone):
    clean_phone = ''.join(filter(str.isdigit, phone))
    return f"+7 ({clean_phone[1:4]}) {clean_phone[4:7]}-{clean_phone[7:9]}-{clean_phone[9:11]}"

@dp.message(CommandStart())
async def main(message: Message): 
    main_button = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text = 'Оставить заявку', callback_data = "application")],
        [InlineKeyboardButton(text = "Поддержка", callback_data = "support")]
])
    await message.answer("""🚀 Добро пожаловать в бот-помощник веб-студии <b>"Посейдон"</b>!

Я помогу вам сформировать заявку на разработку сайта или digital-услуги. Ответьте на несколько вопросов, и наш менеджер свяжется с вами в течение 15 минут с готовым расчетом.

Готовы начать? Нажмите <b>«Оставить заявку»</b> 👇""", reply_markup=main_button)
    
@dp.callback_query(F.data == "support")
async def support(callback: CallbackQuery):
    support_text = """
📞 <b>Служба поддержки</b>

Мы всегда готовы помочь вам! 

<b>Способы связи:</b>
• Telegram: @poseidon_support
• Email: support@poseidon.ru
• Телефон: +7 (999) 123-45-67

<b>Время работы:</b>
Пн-Пт: 9:00 - 18:00
Сб-Вс: 10:00 - 16:00

Обычно отвечаем в течение 15 минут ⏱️
"""
    await callback.message.answer(support_text)
    await callback.answer()

@dp.callback_query(F.data == 'application')
async def application(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("👥 <b>Введите свое имя:</b>\n\nДалее<b> >> </b>номер телефона☎️")
    await state.set_state(UserStates.name_user)
    await callback.answer()

@dp.message(UserStates.name_user)
async def application_name(message: Message, state: FSMContext):
    await state.update_data(name = message.text)
    await message.answer(f"<b>Ваше имя:</b> {message.text}📌\n\n<b>Введите номер телефона:</b>\n\nДалее <b> >> </b> название проекта📑", reply_markup=button_edit())
    await state.set_state(UserStates.number_user)
    

@dp.message(UserStates.number_user)
async def application_number(message: Message, state: FSMContext):
    form_number = phone_format(message.text)
    
    await state.update_data(number = message.text)
    await message.answer(f"<b>Ваш номер: {form_number}</b>📌\n\n<b>Введите название проекта(Например: создание сайта на aiogram):</b>\n\nДалее <b> >> </b> описание🧾", reply_markup=button_edit())
    await state.set_state(UserStates.name_project)
    
@dp.message(UserStates.name_project)
async def application_project(message: Message, state: FSMContext):
    await state.update_data(project = message.text)
    await message.answer(f"<b>Название проекта:</b> {message.text}📌\n\n<b>Напишите описание к нему:</b>\n\nДалее <b> >> </b> выплата💰", reply_markup=button_edit())
    await state.set_state(UserStates.about)

@dp.message(UserStates.about)
async def application_about(message: Message, state: FSMContext):
    await state.update_data(about = message.text)
    await message.answer(f"❤️ <b>Отлично!</b> \n\n<b>Сколько вы готовы заплатить за услугу(Например: 1000-2000):</b>\n\nДалее итог 💚", reply_markup=button_edit())
    await state.set_state(UserStates.money)
    
@dp.message(UserStates.money)
async def application_time(message: Message, state:  FSMContext):
    await state.update_data(money = message.text)
    user_data = await state.get_data()
    
    await save_db(
        user_data=user_data,
        user_id=message.from_user.id,
        username=message.from_user.username or "Не указан"
    )
    
    application_end = ("🎉<b>Заявка оформлена!</b>\n\n"
        f"👤 <b>Имя:</b> {user_data['name']}\n"
        f"📞 <b>Телефон: {phone_format(user_data['number'])}</b>\n"
        f"🔧 <b>Название:</b> {user_data['project']}\n"
        f"🧾 <b>ТЗ:</b> {user_data['about']}\n"
        f"💰 <b>Сумма:</b> {user_data['money']}\n\n"
        "Спасибо за заявку! Мы свяжемся с вами в ближайшее время."
    )
    await message.answer(application_end, reply_markup=ozenka())
    await state.clear()

@dp.callback_query(F.data == "itog")
async def itog_end(callback: CallbackQuery):
    button_itog = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Отлично", callback_data='two'), InlineKeyboardButton(text="Плохо", callback_data='one')]
    ])
    await callback.message.answer("Пожалуйста, оцените работу чат-бота", reply_markup=button_itog)
    
@dp.callback_query(F.data == "one")
async def bad(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Пожалуйста напишите, как мы можем улучшить работу чат-бота:")
    await state.set_state(UserStates.bad)

@dp.callback_query(F.data == "two")
async def cool(callback: CallbackQuery, state: FSMContext):
    
    await save_feedback(
        user_id=callback.from_user.id,
        rating = 'good'
    )
    
    await callback.message.answer("Большое спасибо за отзыв!")
    await state.set_state(UserStates.cool)

@dp.message(UserStates.bad)
async def bad_user(message: Message, state: FSMContext):
    
    await save_feedback(
        user_id=message.from_user.id,
        rating='bad',
        feedback_text=message.text
    )
    
    await state.update_data(feedback = message.text)
    
    await message.answer("✅ Спасибо за ваш отзыв! Мы обязательно учтем его!")
    
@dp.callback_query(F.data == "insert")
async def insert_edit(callback: CallbackQuery, state: FSMContext):
    insert_need = await state.get_state()
    
    if insert_need == UserStates.number_user.state:
        await callback.message.answer("👥 <b>Измените свое имя:</b>")
        await state.set_state(UserStates.name_user)
        
    elif insert_need == UserStates.name_project.state:
        await callback.message.answer("<b>☎️ Измените номер телефона:</b>")
        await state.set_state(UserStates.number_user)
        await callback.answer()
    
    elif insert_need == UserStates.about.state:
        await callback.message.answer("<b>📑 Измените название проекта:</b>")
        await state.set_state(UserStates.name_project)
        await callback.answer()
    
    elif insert_need == UserStates.money.state:
        await callback.message.answer("<b>🧾 Измените описание к нему:</b>")
        await state.set_state(UserStates.name_project)
        await callback.answer()
    
    elif insert_need == None:
        await callback.message.answer("<b>💰 Измените сумму:</b>")
        await state.set_state(UserStates.money)
        await callback.answer()
    
    
    
async def main_bot():
    await create_db_table()
    await dp.start_polling(Bot_token)

if __name__ == "__main__":
    asyncio.run(main_bot())
