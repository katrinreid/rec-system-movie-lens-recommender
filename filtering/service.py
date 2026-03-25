import asyncio

from filtering.cache import AsyncSimilarityCache
from filtering.recommender import RecommenderCollaborativeFilteringItemBased
from filtering.similarity import SimpleSimilarityProvider
from filtering.storage import InMemoryRatingsStorage
from importer.models import Rating


class RecommenderService:

    def __init__(self, cache_service: AsyncSimilarityCache | None):
        self.storage = InMemoryRatingsStorage()
        self.similarity: SimpleSimilarityProvider | None = None
        self.recommender: RecommenderCollaborativeFilteringItemBased | None = None
        self.cache: AsyncSimilarityCache | None = cache_service

    async def init_from_dataset(self, ratings: list[Rating]) -> None:
        for r in ratings:
            self.storage.update(r.user_id, r.movie_id, r.rating)

        self.similarity = SimpleSimilarityProvider(self.storage.data)

        if self.cache and self.cache.exists():
            print("Матрица схожести загружена из кэша")
            self.similarity.matrix = await self.cache.load()
        else:
            print("Строим матрицу схожести")
            await asyncio.to_thread(self.similarity.build_full_matrix)

            if self.cache:
                print("Сохраняем матрицу схожести в кэш")
                await self.cache.save(self.similarity.matrix)

        self.recommender = RecommenderCollaborativeFilteringItemBased(
            self.storage, self.similarity
        )

    async def add_rating(self, user_id: int, movie_id: int, rating: float) -> None:
        self.storage.update(user_id, movie_id, rating)

        user_movies: dict[int, float] = self.storage.data[user_id]
        for other in user_movies.keys():
            if other != movie_id:
                await asyncio.to_thread(self.similarity.update_pair, movie_id, other)

        if self.cache:
            await self.cache.save(self.similarity.matrix)

    async def recommend(self, user_id: int, top_n: int = 10) -> list[int]:
        return self.recommender.recommend(user_id, top_n)
