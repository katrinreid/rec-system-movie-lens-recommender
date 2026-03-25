from aiogram import Router, F
from aiogram.types import Message

from bot.config import dp
from filtering.service import RecommenderService
from importer.importer import MovieLensPandasImporter

recommend_router = Router()


@recommend_router.message(F.text == "/recommend")
async def recommend(message: Message):
    service: RecommenderService = dp["service"]
    importer: MovieLensPandasImporter = dp["importer"]

    user_id: int = message.from_user.id
    recommendations: list[int] = await service.recommend(user_id)

    if not recommendations:
        await message.answer("Пока нет рекомендаций")
        return

    text = "Ваши рекомендации:\n\n"
    for movie_id in recommendations:
        text += importer.movies[movie_id].title + "\n"

    await message.answer(text)
