from django.conf import settings
from django.db import models


class GameType(models.TextChoices):
    PHOTO = "photo", "Foto Misteriosa"
    QUIZ = "quiz", "Quiz Geral"
    MAP = "map", "Onde no Mapa?"
    MUSIC = "music", "Adivinhe a Música"


class RoomStatus(models.TextChoices):
    LOBBY = "lobby", "Lobby"
    QUESTION = "question", "Em pergunta"
    REVEAL = "reveal", "Revelação"
    FINISHED = "finished", "Finalizada"


class Room(models.Model):
    code = models.CharField(max_length=6, primary_key=True)
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hosted_rooms"
    )
    status = models.CharField(
        max_length=10, choices=RoomStatus.choices, default=RoomStatus.LOBBY
    )
    game_type = models.CharField(max_length=10, choices=GameType.choices)
    current_index = models.IntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    duration_secs = models.IntegerField(default=20)
    questions = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} ({self.game_type})"


class Player(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="players")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=40)
    score = models.IntegerField(default=0)
    is_host = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("room", "user")

    def __str__(self):
        return f"{self.name} @ {self.room_id}"


class Answer(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="answers")
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="answers")
    round_index = models.IntegerField()
    answered_index = models.IntegerField(null=True, blank=True)
    guess_lat = models.FloatField(null=True, blank=True)
    guess_lng = models.FloatField(null=True, blank=True)
    current_phase = models.IntegerField(null=True, blank=True)
    elapsed_secs = models.FloatField(null=True, blank=True)
    round_score = models.IntegerField(default=0)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("room", "player", "round_index")
