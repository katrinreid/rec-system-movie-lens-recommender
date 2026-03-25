from dataclasses import dataclass
from datetime import date
from enum import Enum


class Gender(Enum):
    M = "M"
    F = "F"


@dataclass
class Genre:
    id: int
    name: str


@dataclass
class Occupation:
    id: int
    name: str


@dataclass
class User:
    id: int
    age: int
    gender: Gender
    occupation_id: int


@dataclass
class Movie:
    id: int
    title: str
    release_date: date | None
    genres: list[int]


@dataclass
class Rating:
    user_id: int
    movie_id: int
    rating: int
    timestamp: int
