from rest_framework import serializers

from .models import Answer, Player, Room


class PlayerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Player
        fields = ("id", "user", "name", "score", "is_host", "joined_at")


class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = (
            "player",
            "round_index",
            "answered_index",
            "guess_lat",
            "guess_lng",
            "current_phase",
            "round_score",
            "answered_at",
        )


class RoomSerializer(serializers.ModelSerializer):
    players = PlayerSerializer(many=True, read_only=True)
    current_round_answers = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = (
            "code",
            "host",
            "status",
            "game_type",
            "current_index",
            "started_at",
            "duration_secs",
            "questions",
            "players",
            "current_round_answers",
            "created_at",
        )

    def get_current_round_answers(self, obj):
        qs = obj.answers.filter(round_index=obj.current_index)
        return AnswerSerializer(qs, many=True).data
