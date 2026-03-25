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
        rated_by_user: dict[int, float] = self.storage.load().get(user_id, {})

        # Холодный старт
        if not rated_by_user:
            return self.storage.popular(top_n)

        similarity: dict[int, dict[int, float]] = self.similarity.get_matrix()

        aggregated: dict[int, float] = defaultdict(float)
        similarity_sum: dict[int, float] = defaultdict(float)

        for known_movie, user_score in rated_by_user.items():
            related: dict[int, float] | None = similarity.get(known_movie)
            if not related:
                continue

            for candidate, sim in related.items():
                # Не рекомендуем уже просмотренные
                if candidate in rated_by_user:
                    continue

                aggregated[candidate] += user_score * sim
                similarity_sum[candidate] += abs(sim)

        # Вычисляем итоговые предсказания
        scored: list[tuple[int, float]] = []
        for film_id, total in aggregated.items():
            denominator: float = similarity_sum.get(film_id, 0.0)
            if denominator > 0:
                score: float = total / denominator
                scored.append((film_id, score))

        scored.sort(key=lambda pair: pair[1], reverse=True)

        return [film_id for film_id, _ in scored[:top_n]]