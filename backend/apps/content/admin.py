from django.contrib import admin

from .models import MapLocation, MusicTrack, PhotoQuestion, QuizQuestion


@admin.register(PhotoQuestion)
class PhotoQuestionAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "created_at")
    search_fields = ("title", "category")


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "category", "difficulty", "created_at")
    list_filter = ("difficulty", "category")
    search_fields = ("text", "correct")


@admin.register(MapLocation)
class MapLocationAdmin(admin.ModelAdmin):
    list_display = ("location_name", "lat", "lng", "difficulty")
    list_filter = ("difficulty",)
    search_fields = ("location_name",)


@admin.register(MusicTrack)
class MusicTrackAdmin(admin.ModelAdmin):
    list_display = ("title", "artist", "genre", "created_at")
    list_filter = ("genre",)
    search_fields = ("title", "artist")
