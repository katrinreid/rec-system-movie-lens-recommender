from collections import defaultdict

from filtering.similarity import SimpleSimilarityProvider
from filtering.storage import InMemoryRatingsStorage


class RecommenderCollaborativeFilteringItemBased:
    """
    Рекомендательная система на основе item-based коллаборативной фильтрации
    """

    def __init__(
        self,
        storage: InMemoryRatingsStorage,
        similarity: SimpleSimilarityProvider
    ):
        self.storage: InMemoryRatingsStorage = storage
        self.similarity: SimpleSimilarityProvider = similarity

    def recommend(self, user_id: int, top_n: int = 10) -> list[int]:
        """
        Возвращает рекомендации для пользователя.

        Если пользователь ещё ничего не оценил, используется fallback —
        самые популярные фильмы

        Args:
            user_id (int): Идентификатор пользователя
            top_n (int, optional): Сколько фильмов вернуть. По умолчанию 10

        Returns:
            list[int]: Список идентификаторов рекомендованных фильмов
        """
        rated_movies_by_user: dict[int, float] = self.storage.load().get(user_id, {})

        # Холодный старт
        if not rated_movies_by_user:
            return self.storage.popular(top_n)

        similarity_matrix: dict[int, dict[int, float]] = self.similarity.get_matrix()

        aggregated: dict[int, float] = defaultdict(float)
        similarity_sum: dict[int, float] = defaultdict(float)

        for known_movie_id, user_rating in rated_movies_by_user.items():
            movies_similarities: dict[int, float] | None = similarity_matrix.get(known_movie_id)
            if not movies_similarities:
                continue

            for candidate_movie, similarity in movies_similarities.items():
                # Не рекомендуем уже просмотренные
                if candidate_movie in rated_movies_by_user:
                    continue

                aggregated[candidate_movie] += user_rating * similarity
                similarity_sum[candidate_movie] += abs(similarity)

        # Вычисляем итоговые предсказания
        scored: list[tuple[int, float]] = []
        for film_id, total in aggregated.items():
            denominator: float = similarity_sum.get(film_id, 0.0)
            if denominator > 0:
                score: float = total / denominator
                scored.append((film_id, score))

        scored.sort(key=lambda pair: pair[1], reverse=True)

        return [film_id for film_id, _ in scored[:top_n]]