"""Regras de negócio das salas: criação, snapshot de perguntas, transições."""
from __future__ import annotations

import random
import secrets
import string
from typing import Iterable

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.content.models import MapLocation, MusicTrack, PhotoQuestion, QuizQuestion
from apps.games import scoring

from .models import Answer, GameType, Player, Room, RoomStatus

ROUND_COUNT = {
    GameType.PHOTO: 6,
    GameType.QUIZ: 6,
    GameType.MAP: 5,
    GameType.MUSIC: 6,
}

DEFAULT_DURATION = {
    GameType.PHOTO: 20,
    GameType.QUIZ: 20,
    GameType.MAP: 30,
    GameType.MUSIC: 32,
}

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0/O/1/I/L


def generate_room_code() -> str:
    for _ in range(10):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if not Room.objects.filter(code=code).exists():
            return code
    raise RuntimeError("Não foi possível gerar código de sala único.")


def _shuffle_options(correct: str, wrong: Iterable[str]) -> tuple[list[str], int]:
    options = [correct, *wrong]
    random.shuffle(options)
    return options, options.index(correct)


def _build_photo_questions(n: int) -> list[dict]:
    pool = list(PhotoQuestion.objects.order_by("?")[:n])
    out = []
    for q in pool:
        options, correct_index = _shuffle_options(q.title, q.wrong_options)
        out.append({
            "text": q.title,
            "image_url": q.image.url,
            "options": options,
            "correct_index": correct_index,
            "category": q.category,
        })
    return out


def _build_quiz_questions(n: int) -> list[dict]:
    pool = list(QuizQuestion.objects.order_by("?")[:n])
    out = []
    for q in pool:
        options, correct_index = _shuffle_options(q.correct, q.wrong_options)
        out.append({
            "text": q.text,
            "options": options,
            "correct_index": correct_index,
            "image_url": q.image.url if q.image else None,
            "category": q.category,
            "difficulty": q.difficulty,
        })
    return out


def _build_map_questions(n: int) -> list[dict]:
    pool = list(MapLocation.objects.order_by("?")[:n])
    return [
        {
            "image_url": loc.photo.url,
            "lat": loc.lat,
            "lng": loc.lng,
            "location_name": loc.location_name,
            "difficulty": loc.difficulty,
        }
        for loc in pool
    ]


def _build_music_questions(n: int) -> list[dict]:
    pool = list(MusicTrack.objects.order_by("?")[:n])
    out = []
    for t in pool:
        options, correct_index = _shuffle_options(t.title, t.wrong_options)
        out.append({
            "text": t.title,
            "artist": t.artist,
            "options": options,
            "correct_index": correct_index,
            "stem_drums_url": t.stem_drums.url,
            "stem_bass_url": t.stem_bass.url,
            "stem_other_url": t.stem_other.url,
            "stem_full_url": t.stem_full.url,
            "cover_url": t.cover.url if t.cover else None,
            "genre": t.genre,
        })
    return out


_BUILDERS = {
    GameType.PHOTO: _build_photo_questions,
    GameType.QUIZ: _build_quiz_questions,
    GameType.MAP: _build_map_questions,
    GameType.MUSIC: _build_music_questions,
}


def build_question_snapshot(game_type: str) -> list[dict]:
    n = ROUND_COUNT[game_type]
    builder = _BUILDERS[game_type]
    return builder(n)


@transaction.atomic
def create_room(*, host_user, game_type: str, host_name: str) -> Room:
    questions = build_question_snapshot(game_type)
    if not questions:
        raise ValueError(f"Sem conteúdo cadastrado para o jogo '{game_type}'.")
    room = Room.objects.create(
        code=generate_room_code(),
        host=host_user,
        game_type=game_type,
        duration_secs=DEFAULT_DURATION[game_type],
        questions=questions,
    )
    Player.objects.create(room=room, user=host_user, name=host_name, is_host=True)
    return room


@transaction.atomic
def join_room(*, room: Room, user, name: str) -> Player:
    if room.status != RoomStatus.LOBBY:
        raise ValueError("A sala já iniciou.")
    if room.players.count() >= 4:
        raise ValueError("A sala está cheia (máx. 4 jogadores).")
    player, created = Player.objects.get_or_create(
        room=room, user=user, defaults={"name": name}
    )
    if not created and player.name != name:
        player.name = name
        player.save(update_fields=["name"])
    return player


@transaction.atomic
def start_room(*, room: Room) -> Room:
    if room.status != RoomStatus.LOBBY:
        raise ValueError("A sala não está no lobby.")
    if room.players.count() < 2:
        raise ValueError("Precisa de pelo menos 2 jogadores.")
    room.status = RoomStatus.QUESTION
    room.current_index = 0
    room.started_at = timezone.now()
    room.save(update_fields=["status", "current_index", "started_at"])
    return room


@transaction.atomic
def advance_room(*, room: Room) -> Room:
    """Host avança o fluxo: question -> reveal -> question/finished."""
    if room.status == RoomStatus.QUESTION:
        room.status = RoomStatus.REVEAL
        room.save(update_fields=["status"])
        return room
    if room.status == RoomStatus.REVEAL:
        if room.current_index + 1 >= len(room.questions):
            room.status = RoomStatus.FINISHED
            room.save(update_fields=["status"])
            return room
        room.current_index += 1
        room.status = RoomStatus.QUESTION
        room.started_at = timezone.now()
        room.save(update_fields=["status", "current_index", "started_at"])
        return room
    raise ValueError(f"Não é possível avançar a partir de '{room.status}'.")


@transaction.atomic
def submit_answer(
    *,
    room: Room,
    player: Player,
    round_index: int,
    answered_index: int | None = None,
    guess_lat: float | None = None,
    guess_lng: float | None = None,
    current_phase: int | None = None,
    elapsed_secs: float | None = None,
) -> Answer:
    if room.status != RoomStatus.QUESTION:
        raise ValueError("A sala não está aceitando respostas no momento.")
    if round_index != room.current_index:
        raise ValueError("Resposta para rodada errada.")
    if Answer.objects.filter(room=room, player=player, round_index=round_index).exists():
        raise ValueError("Jogador já respondeu nesta rodada.")

    question = room.questions[round_index]
    score = _compute_score(
        room.game_type, question, answered_index, guess_lat, guess_lng,
        current_phase, elapsed_secs, room.duration_secs,
    )

    answer = Answer.objects.create(
        room=room,
        player=player,
        round_index=round_index,
        answered_index=answered_index,
        guess_lat=guess_lat,
        guess_lng=guess_lng,
        current_phase=current_phase,
        elapsed_secs=elapsed_secs,
        round_score=score,
    )
    Player.objects.filter(pk=player.pk).update(score=F("score") + score)
    player.refresh_from_db(fields=["score"])
    return answer


def _compute_score(
    game_type, question, answered_index, guess_lat, guess_lng,
    current_phase, elapsed_secs, duration_secs,
) -> int:
    if game_type == GameType.PHOTO:
        correct = answered_index is not None and answered_index == question["correct_index"]
        return scoring.score_photo(correct, current_phase)
    if game_type == GameType.QUIZ:
        correct = answered_index is not None and answered_index == question["correct_index"]
        return scoring.score_quiz(correct, elapsed_secs or 0.0, float(duration_secs))
    if game_type == GameType.MUSIC:
        correct = answered_index is not None and answered_index == question["correct_index"]
        return scoring.score_music(correct, current_phase)
    if game_type == GameType.MAP:
        if guess_lat is None or guess_lng is None:
            return 0
        return scoring.score_map(guess_lat, guess_lng, question["lat"], question["lng"])
    return 0
