from django.db import models


class Difficulty(models.TextChoices):
    EASY = "easy", "Fácil"
    MEDIUM = "medium", "Médio"
    HARD = "hard", "Difícil"


def _validate_three_strings(value):
    from django.core.exceptions import ValidationError

    if not isinstance(value, list) or len(value) != 3 or not all(isinstance(v, str) for v in value):
        raise ValidationError("wrong_options deve ser uma lista de exatamente 3 strings.")


class PhotoQuestion(models.Model):
    title = models.CharField(max_length=200, help_text="Resposta correta (nome da pessoa/objeto/lugar).")
    image = models.ImageField(upload_to="photos/")
    category = models.CharField(max_length=80, blank=True)
    wrong_options = models.JSONField(
        default=list,
        validators=[_validate_three_strings],
        help_text="Lista com 3 alternativas erradas.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class QuizQuestion(models.Model):
    text = models.TextField()
    correct = models.CharField(max_length=200)
    wrong_options = models.JSONField(
        default=list,
        validators=[_validate_three_strings],
    )
    category = models.CharField(max_length=80, blank=True)
    difficulty = models.CharField(
        max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM
    )
    image = models.ImageField(upload_to="quiz/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text[:60]


class MapLocation(models.Model):
    photo = models.ImageField(upload_to="maps/")
    lat = models.FloatField()
    lng = models.FloatField()
    location_name = models.CharField(max_length=200)
    difficulty = models.CharField(
        max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.location_name


class MusicTrack(models.Model):
    title = models.CharField(max_length=200)
    artist = models.CharField(max_length=200)
    stem_drums = models.FileField(upload_to="music/")
    stem_bass = models.FileField(upload_to="music/")
    stem_other = models.FileField(upload_to="music/")
    stem_full = models.FileField(upload_to="music/")
    cover = models.ImageField(upload_to="music/covers/", blank=True, null=True)
    genre = models.CharField(max_length=80, blank=True)
    wrong_options = models.JSONField(
        default=list,
        validators=[_validate_three_strings],
        help_text="3 títulos de músicas como alternativas erradas.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.artist} — {self.title}"
