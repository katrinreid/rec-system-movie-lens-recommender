import asyncio
from pathlib import Path

from bot.config import bot, dp
from bot.routers.common import common_router
from bot.routers.rating_router import rating_router
from bot.routers.recommend_router import recommend_router
from filtering.cache import AsyncSimilarityCache
from filtering.service import RecommenderService
from filtering.service_svd import RecommenderServiceSVD
from importer.importer import MovieLensPandasImporter


async def main():
    importer = MovieLensPandasImporter(Path("../assets/"))
    await importer.load_all_movie_lens_assets()

    cache = AsyncSimilarityCache(Path("similarity_cache.pkl"))

    service = RecommenderService(cache)
    #service = RecommenderServiceSVD()
    await service.init_from_dataset(importer.ratings)

    dp["service"] = service
    dp["importer"] = importer
    dp["movies_list"] = list(importer.movies.items())

    dp.include_router(common_router)
    dp.include_router(rating_router)
    dp.include_router(recommend_router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
