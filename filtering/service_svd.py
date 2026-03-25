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
        self.storage = InMemoryRatingsStorage()
        self.similarity: SimpleSimilarityProvider | None = None
        self.recommender: RecommenderCollaborativeFilteringItemBased | None = None

        self.k = 20
        self.lr = 0.005
        self.reg = 0.02
        self.epochs = 20

        self.P: dict[int, list[float]] = {}
        self.Q: dict[int, list[float]] = {}
        self.bu: dict[int, float] = defaultdict(float)
        self.bi: dict[int, float] = defaultdict(float)
        self.mu: float = 0.0

    async def init_from_dataset(self, ratings: list[Rating]) -> None:
        for r in ratings:
            self.storage.update(r.user_id, r.movie_id, r.rating)

        await asyncio.to_thread(self._train_svd)

    def _train_svd(self) -> None:
        data = self.storage.data

        all_ratings = []
        total = 0.0
        count = 0

        for u, movies in data.items():
            for i, r in movies.items():
                all_ratings.append((u, i, r))
                total += r
                count += 1

        self.mu = total / count if count else 0.0

        users = {u for u, _, _ in all_ratings}
        items = {i for _, i, _ in all_ratings}

        for u in users:
            self.P[u] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        for i in items:
            self.Q[i] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        for _ in range(self.epochs):
            random.shuffle(all_ratings)
            for u, i, r in all_ratings:
                self._sgd_step(u, i, r)

    def _sgd_step(self, u: int, i: int, r: float) -> None:
        pred = self._predict_raw(u, i)
        err = r - pred

        self.bu[u] += self.lr * (err - self.reg * self.bu[u])
        self.bi[i] += self.lr * (err - self.reg * self.bi[i])

        pu = self.P[u]
        qi = self.Q[i]

        for f in range(self.k):
            pu_f = pu[f]
            qi_f = qi[f]

            pu[f] += self.lr * (err * qi_f - self.reg * pu_f)
            qi[f] += self.lr * (err * pu_f - self.reg * qi_f)

    async def add_rating(self, user_id: int, movie_id: int, rating: float) -> None:
        self.storage.update(user_id, movie_id, rating)

        if user_id not in self.P:
            self.P[user_id] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        if movie_id not in self.Q:
            self.Q[movie_id] = [random.uniform(-0.1, 0.1) for _ in range(self.k)]

        await asyncio.to_thread(self._sgd_step, user_id, movie_id, rating)


    def _predict_raw(self, u: int, i: int) -> float:
        pu = self.P.get(u)
        qi = self.Q.get(i)

        if pu is None or qi is None:
            return self.mu

        dot = sum(pu[f] * qi[f] for f in range(self.k))
        return self.mu + self.bu[u] + self.bi[i] + dot

    async def recommend(self, user_id: int, top_n: int = 10) -> list[int]:
        if user_id not in self.P:
            return []

        rated = set(self.storage.data.get(user_id, {}).keys())
        candidates = set(self.Q.keys()) - rated

        scores = []
        for movie_id in candidates:
            score = self._predict_raw(user_id, movie_id)
            scores.append((movie_id, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [movie for movie, _ in scores[:top_n]]
