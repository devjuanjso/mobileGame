"""Funções puras de pontuação dos 4 minigames.

Mecânicas extraídas do design doc — alterações de balanceamento
moram aqui e em lugar nenhum mais.
"""
from __future__ import annotations

import math

PHOTO_POINTS_BY_PHASE = {1: 1000, 2: 800, 3: 600, 4: 400}
MUSIC_POINTS_BY_PHASE = {1: 1000, 2: 750, 3: 500, 4: 250}

MAP_MAX_KM = 5000.0
MAP_MAX_POINTS = 1000

QUIZ_BASE = 500
QUIZ_BONUS = 500


def score_photo(correct: bool, phase: int | None) -> int:
    if not correct or phase is None:
        return 0
    return PHOTO_POINTS_BY_PHASE.get(phase, 0)


def score_quiz(correct: bool, elapsed_secs: float, duration_secs: float) -> int:
    if not correct:
        return 0
    if duration_secs <= 0:
        return QUIZ_BASE + QUIZ_BONUS
    ratio = max(0.0, min(1.0, elapsed_secs / duration_secs))
    return round(QUIZ_BASE + QUIZ_BONUS * (1.0 - ratio))


def score_music(correct: bool, phase: int | None) -> int:
    if not correct or phase is None:
        return 0
    return MUSIC_POINTS_BY_PHASE.get(phase, 0)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def score_map(guess_lat: float, guess_lng: float, real_lat: float, real_lng: float) -> int:
    distance = haversine_km(guess_lat, guess_lng, real_lat, real_lng)
    factor = max(0.0, 1.0 - distance / MAP_MAX_KM)
    return round(MAP_MAX_POINTS * factor)
