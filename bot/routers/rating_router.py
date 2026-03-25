from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from bot.config import dp
from bot.keyboards import navigation_kb, rating_kb
from bot.routers.common import start
from filtering.service import RecommenderService
from importer.models import Movie


class RateState(StatesGroup):
    browsing = State()
    waiting_rating = State()


rating_router = Router()


@rating_router.message(F.text == "/rate")
async def start_rating(message: Message, state: FSMContext):
    await state.set_state(RateState.browsing)
    await state.update_data(page=0)
    await send_page(message, state)


@rating_router.message(F.text == "Отмена")
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await start(message)


@rating_router.message(RateState.browsing, F.text.in_(["< Назад", "Вперёд >"]))
async def navigate(message: Message, state: FSMContext):
    data = await state.get_data()
    page: int = data.get("page", 0)

    if message.text == "< Назад":
        page = max(page - 1, 0)
    else:
        page += 1

    await state.update_data(page=page)
    await send_page(message, state)


@rating_router.message(RateState.browsing, F.text.regexp(r"^\d+$"))
async def choose_film(message: Message, state: FSMContext):
    data = await state.get_data()
    page: int = data.get("page", 0)
    movies: list[tuple[int, Movie]] = dp["movies_list"]

    index: int = int(message.text) - 1

    if index < 0 or index >= len(movies):
        await message.answer("Нет фильма с таким номером")
        return

    movie_id, movie = movies[index]

    await state.update_data(wait_movie_id=movie_id)

    text = f"Вы выбрали: {movie.title}\nВведите оценку (1–5):"

    await message.answer(text, reply_markup=rating_kb())
    await state.set_state(RateState.waiting_rating)


@rating_router.message(RateState.waiting_rating, F.text.in_(["1", "2", "3", "4", "5"]))
async def set_rating(message: Message, state: FSMContext):
    user_id: int = message.from_user.id
    rating = int(message.text)
    data = await state.get_data()

    movie_id: int = data["wait_movie_id"]
    service: RecommenderService = dp["service"]

    await service.add_rating(user_id, movie_id, rating)

    await state.set_state(RateState.browsing)
    await message.answer("Спасибо! Оценка сохранена", reply_markup=navigation_kb())


async def send_page(message: Message, state: FSMContext):
    data = await state.get_data()
    page: int = data.get("page", 0)

    movies: list[tuple[int, Movie]] = dp["movies_list"]

    start_ = page * 10
    chunk: list[tuple[int, Movie]] = movies[start_ : start_ + 10]

    if not chunk:
        await message.answer("Больше фильмов нет")
        return

    text = f"Страница {page + 1}\n\n"
    for idx, (mid, movie) in enumerate(chunk, start=start_ + 1):
        text += f"{idx}. {movie.title}\n"

    await message.answer(text, reply_markup=navigation_kb())
