from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def navigation_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="< Назад"), KeyboardButton(text="Вперёд >")],
            [KeyboardButton(text="Отмена")],
        ],
        resize_keyboard=True,
    )


def rating_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=str(i)) for i in range(1, 6)],
            [KeyboardButton(text="Отмена")],
        ],
        resize_keyboard=True,
    )
