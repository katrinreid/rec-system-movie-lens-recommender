from collections import defaultdict, Counter


class InMemoryRatingsStorage:
    """
    Простое хранилище рейтингов в оперативной памяти.
    """

    def __init__(self):
        self.data: dict[int, dict[int, float]] = defaultdict(dict)

    def load(self) -> dict[int, dict[int, float]]:
        """
        Возвращает все рейтинги

        Returns:
            dict[int, dict[int, float]]: Словарь всех оценок пользователей.
        """
        return self.data

    def update(self, user_id: int, movie_id: int, rating: float) -> None:
        """
        Добавляет или обновляет оценку фильма пользователем

        Args:
            user_id (int): Идентификатор пользователя
            movie_id (int): Идентификатор фильма
            rating (float): Оценка (обычно 1–5)
        """
        self.data[user_id][movie_id] = rating

    def popular(self, top_n=10) -> list[int]:
        """
        Возвращает список самых популярных фильмов.

        Популярность определяется количеством оценок,
        независимо от их значения

        Args:
            top_n (int, optional): Сколько фильмов вернуть. По умолчанию 10

        Returns:
            list[int]: Список идентификаторов популярных фильмов
        """
        counter = Counter()
        for movies in self.data.values():
            counter.update(movies.keys())
        return [mid for mid, _ in counter.most_common(top_n)]
