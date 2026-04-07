import asyncio
import random
from collections import defaultdict

from filtering.cache import AsyncSimilarityCache
from filtering.recommender import RecommenderCollaborativeFilteringItemBased
from filtering.similarity import SimpleSimilarityProvider
from filtering.storage import InMemoryRatingsStorage
from importer.models import Rating


class RecommenderServiceSVD:
    def __init__(self):
        # Хранилище оценок (user -> movie -> rating)
        self.storage = InMemoryRatingsStorage()

        # Гиперпараметры модели
        self.k = 20        # размер вектора (сколько "скрытых факторов")
        self.lr = 0.005    # скорость обучения
        self.reg = 0.02    # регуляризация (чтобы не переобучалось)
        self.epochs = 20   # сколько раз пройтись по данным

        # Вектора пользователей и фильмов
        self.P: dict[int, list[float]] = {}  # user vectors
        self.Q: dict[int, list[float]] = {}  # item vectors

        # Смещения
        self.bu: dict[int, float] = defaultdict(float)
        self.bi: dict[int, float] = defaultdict(float)
        self.mu: float = 0.0  # средняя оценка по всем

    async def init_from_dataset(self, ratings: list[Rating]) -> None:
        # Загружаем все оценки в память
        for r in ratings:
            self.storage.update(r.user_id, r.movie_id, r.rating)

        # Обучаем модель (в отдельном потоке)
        await asyncio.to_thread(self._train_svd)

    def _train_svd(self) -> None:
        data = self.storage.data

        all_ratings = []
        total = 0.0
        count = 0

        # Собираем все оценки в список
        for u, movies in data.items():
            for i, r in movies.items():
                all_ratings.append((u, i, r))
                total += r
                count += 1

        # Средняя оценка (baseline)
        self.mu = total / count if count else 0.0

        # Уникальные пользователи и фильмы
        users = {u for u, _, _ in all_ratings}
        items = {i for _, i, _ in all_ratings}

        # Инициализация случайными числами
        for u in users:
            self.P[u] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        for i in items:
            self.Q[i] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        # Обучение (несколько проходов)
        for _ in range(self.epochs):
            random.shuffle(all_ratings)
            for u, i, r in all_ratings:
                self._sgd_step(u, i, r)

    def _sgd_step(self, u: int, i: int, r: float) -> None:
        # Предсказанная оценка
        pred = self._predict_raw(u, i)

        # Ошибка (насколько не угадали)
        err = r - pred

        # Обновляем bias пользователя и фильма
        self.bu[u] += self.lr * (err - self.reg * self.bu[u])
        self.bi[i] += self.lr * (err - self.reg * self.bi[i])

        pu = self.P[u]
        qi = self.Q[i]

        # Обновляем вектора
        for f in range(self.k):
            pu_f = pu[f]
            qi_f = qi[f]

            pu[f] += self.lr * (err * qi_f - self.reg * pu_f)
            qi[f] += self.lr * (err * pu_f - self.reg * qi_f)

    async def add_rating(self, user_id: int, movie_id: int, rating: float) -> None:
        # Добавляем новую оценку
        self.storage.update(user_id, movie_id, rating)

        # Если новый пользователь - создаём вектор
        if user_id not in self.P:
            self.P[user_id] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        # Если новый фильм - тоже
        if movie_id not in self.Q:
            self.Q[movie_id] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        # Делаем один шаг обучения
        await asyncio.to_thread(self._sgd_step, user_id, movie_id, rating)

    def _predict_raw(self, u: int, i: int) -> float:
        pu = self.P.get(u)
        qi = self.Q.get(i)

        # Если нет данных — возвращаем среднее
        if pu is None or qi is None:
            return self.mu

        # Скалярное произведение векторов
        dot = 0.0
        for f in range(self.k):
            dot += pu[f] * qi[f]

        # Финальная формула
        return self.mu + self.bu[u] + self.bi[i] + dot

    async def recommend(self, user_id: int, top_n: int = 10) -> list[int]:
        # Если пользователь неизвестен - ничего не рекомендуем
        if user_id not in self.P:
            return []

        # Уже оцененные фильмы
        rated = set(self.storage.data.get(user_id, {}).keys())

        # Кандидаты (все остальные фильмы)
        candidates = set(self.Q.keys()) - rated

        scores = []

        # Считаем оценку для каждого фильма
        for movie_id in candidates:
            score = self._predict_raw(user_id, movie_id)
            scores.append((movie_id, score))

        # Сортируем по убыванию
        scores.sort(key=lambda x: x[1], reverse=True)

        # Возвращаем топ-N фильмов
        return [movie for movie, _ in scores[:top_n]]
