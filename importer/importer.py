from datetime import datetime, date
from pathlib import Path

import pandas as pd

from importer.models import Movie, User, Gender, Occupation, Genre, Rating


class MovieLensPandasImporter:
    def __init__(self, assets_path: Path):
        self.assets_path = assets_path

        self.genres: dict[int, Genre] = {}
        self.occupations: dict[int, Occupation] = {}
        self.users: dict[int, User] = {}
        self.movies: dict[int, Movie] = {}
        self.ratings: list[Rating] = []

    async def load_all_movie_lens_assets(self) -> None:
        self.__load_genres_movie_lens()
        self.__load_occupations_movie_lens()
        self.__load_users_movie_lens()
        self.__load_movies_movie_lens()
        self.__load_ratings_movie_lens()

    def __load_genres_movie_lens(self) -> None:
        df = pd.read_csv(
            self.assets_path / "u.genre",
            sep="|",
            header=None,
            names=["name", "id"],
            engine="python",
        ).dropna()

        self.genres = {
            int(row.id): Genre(id=int(row.id), name=row.name) for row in df.itertuples()
        }

    def __load_occupations_movie_lens(self) -> None:
        df = pd.read_csv(
            self.assets_path / "u.occupation",
            sep="|",
            header=None,
            names=["name"],
            engine="python",
        )
        df["id"] = df.index

        self.occupations = {
            int(row.id): Occupation(id=int(row.id), name=row.name)
            for row in df.itertuples()
        }

    def __load_users_movie_lens(self) -> None:
        df = pd.read_csv(
            self.assets_path / "u.user",
            sep="|",
            header=None,
            names=["id", "age", "gender", "occupation", "zipcode"],
            engine="python",
        )

        occ_map = {o.name: o.id for o in self.occupations.values()}

        df["occupation_id"] = df["occupation"].map(occ_map)
        df["gender"] = df["gender"].map({"M": Gender.M, "F": Gender.F})

        self.users = {
            int(row.id): User(
                id=int(row.id),
                age=row.age,
                gender=row.gender,
                occupation_id=row.occupation_id,
            )
            for row in df.itertuples()
        }

    def __load_movies_movie_lens(self) -> None:
        df = pd.read_csv(
            self.assets_path / "u.item",
            sep="|",
            header=None,
            encoding="latin-1",
            engine="python",
        )

        df = df.rename(columns={0: "id", 1: "title", 2: "release"})

        df["release"] = df["release"].apply(parse_date)

        genre_flags = df.iloc[:, 5:]
        genre_ids = list(self.genres.keys())

        self.movies = {}
        for row in df.itertuples():
            flags = genre_flags.iloc[row.Index].tolist()
            assigned = [gid for gid, f in zip(genre_ids, flags) if f == 1]

            self.movies[int(row.id)] = Movie(
                id=int(row.id),
                title=row.title,
                release_date=row.release,
                genres=assigned,
            )

    def __load_ratings_movie_lens(self) -> None:
        df = pd.read_csv(
            self.assets_path / "u.data",
            sep="\t",
            header=None,
            names=["user_id", "movie_id", "rating", "timestamp"],
            engine="python",
        )

        self.ratings = [
            Rating(
                user_id=int(row.user_id),
                movie_id=int(row.movie_id),
                rating=int(row.rating),
                timestamp=int(row.timestamp),
            )
            for row in df.itertuples()
        ]


def parse_date(date_str: str) -> date | None:
    try:
        return datetime.strptime(date_str, "%d-%b-%Y").date()
    except (ValueError, TypeError):
        return None
