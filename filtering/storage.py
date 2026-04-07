from collections import defaultdict, Counter


class InMemoryRatingsStorage:

    def __init__(self):
        self.data: dict[int, dict[int, float]] = defaultdict(dict)

    def load(self) -> dict[int, dict[int, float]]:
        return self.data

    def update(self, user_id: int, movie_id: int, rating: float) -> None:
        self.data[user_id][movie_id] = rating

    def popular(self, top_n=10) -> list[int]:
        counter = Counter()
        for movies in self.data.values():
            counter.update(movies.keys())
        return [mid for mid, _ in counter.most_common(top_n)]
