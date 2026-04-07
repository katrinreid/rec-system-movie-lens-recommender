import math
from collections import defaultdict


class SimpleSimilarityProvider:
    """
    Провайдер схожести фильмов (item-based collaborative filtering).
    Строит и обновляет матрицу косинусного сходства между фильмами.
    Использует пользовательские оценки для формирования векторов фильмов
    """

    def __init__(self, ratings: dict[int, dict[int, float]]):
        self.ratings = ratings
        self.matrix: dict[int, dict[int, float]] = defaultdict(dict)

    def _movie_vector(self, movie_id: int) -> dict[int, float]:
        """
        Формирует вектор фильма: какие пользователи его оценили.

        Args:
            movie_id: ID фильма.

        Returns:
            dict[int, float]: {user_id -> rating}.
        """
        return {
            uid: movies[movie_id]
            for uid, movies in self.ratings.items()
            if movie_id in movies
        }

    def _cosine(self, vector_a: dict[int, float], vector_b: dict[int, float]):
        """
        Вычисляет косинусное сходство между двумя векторами.

        Args:
            vector_a: Вектор фильма A ({user_id -> rating}).
            vector_b: Вектор фильма B.

        Returns:
            float: Значение косинусного сходства.
        """
        shared_users = set(vector_a.keys()) & set(vector_b.keys())
        if not shared_users:
            return 0.0

        dot_product = sum(vector_a[u] * vector_b[u] for u in shared_users)  # A * B
        norm_a = math.sqrt(sum(r ** 2 for r in vector_a.values())) # ||A||
        norm_b = math.sqrt(sum(r ** 2 for r in vector_b.values())) # ||B||

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b) # (A * B) / (||A|| * ||B||)

    def build_full_matrix(self) -> None:
        """
        Строит полную матрицу сходства для всех фильмов.

        Перебирает все пары фильмов и вычисляет косинусное сходство.
        """
        all_movies = []
        for user_movies in self.ratings.values():
            for movie_id in user_movies:
                all_movies.append(movie_id)
        all_movies = sorted(all_movies)

        for i, movie_a in enumerate(all_movies):
            vector_a: dict[int, float] = self._movie_vector(movie_a)

            for movie_b in all_movies[i + 1 :]:
                vector_b: dict[int, float] = self._movie_vector(movie_b)

                similarity: float = self._cosine(vector_a, vector_b)
                if similarity > 0:
                    self.matrix[movie_a][movie_b] = similarity
                    self.matrix[movie_b][movie_a] = similarity

    def update_pair(self, movie_a: int, movie_b: int) -> None:
        """
        Пересчитывает сходство двух конкретных фильмов.

        Используется при добавлении новой оценки

        Args:
            movie_a: Первый фильм
            movie_b: Второй фильм
        """
        vector_a = self._movie_vector(movie_a)
        vector_b = self._movie_vector(movie_b)

        similarity = self._cosine(vector_a, vector_b)

        if similarity > 0:
            self.matrix[movie_a][movie_b] = similarity
            self.matrix[movie_b][movie_a] = similarity
        else:
            # удаляем если схожесть стала нулевой
            self.matrix[movie_a].pop(movie_b, None)
            self.matrix[movie_b].pop(movie_a, None)

    def get_matrix(self) -> dict[int, dict[int, float]]:
        """
        Возвращает текущую матрицу схожести.

        Returns:
            dict[int, dict[int, float]]: Матрица похожести.
        """
        return self.matrix
