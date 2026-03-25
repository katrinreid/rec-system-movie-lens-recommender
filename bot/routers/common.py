from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove

common_router = Router()


@common_router.message(F.text == "/start")
async def start(message: Message):
    await message.answer(
        "Привет! Я рекомендательный бот.\n"
        "/rate — оценить фильмы\n"
        "/recommend — рекомендации",
        reply_markup=ReplyKeyboardRemove(),
    )
