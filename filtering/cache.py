import pickle
from pathlib import Path

import aiofiles


class AsyncSimilarityCache:

    def __init__(self, path: Path):
        self.path = path

    def exists(self) -> bool:
        return self.path.exists()

    async def load(self) -> dict[int, dict[int, float]]:
        async with aiofiles.open(self.path, "rb") as f:
            data = await f.read()
        return pickle.loads(data)

    async def save(self, matrix: dict[int, dict[int, float]]) -> None:
        async with aiofiles.open(self.path, "wb") as f:
            await f.write(pickle.dumps(matrix))
