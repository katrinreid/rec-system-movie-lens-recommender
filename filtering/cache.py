import pickle
from pathlib import Path

import aiofiles


class AsyncSimilarityCache:
    """
    Асинхронный кэш для матрицы схожести
    """

    def __init__(self, path: Path):
        self.path = path

    def exists(self) -> bool:
        """Проверяет, существует ли файл кэша

        Returns:
            bool: True, если файл существует, иначе False
        """
        return self.path.exists()

    async def load(self) -> dict[int, dict[int, float]]:
        """Асинхронно загружает матрицу схожести из файла

        Returns:
            dict: Матрица схожести вида {movie_id: {other_movie_id: similarity}}

        Raises:
            pickle.UnpicklingError: Если файл повреждён или содержит неверные данные
        """
        async with aiofiles.open(self.path, "rb") as f:
            data = await f.read()
        return pickle.loads(data)

    async def save(self, matrix: dict[int, dict[int, float]]) -> None:
        """Асинхронно сохраняет матрицу схожести в файл

        Args:
            matrix (dict): Матрица сходства item-item, которую нужно сохранить

        Raises:
            pickle.PicklingError: Если объект нельзя сериализовать
        """
        async with aiofiles.open(self.path, "wb") as f:
            await f.write(pickle.dumps(matrix))
