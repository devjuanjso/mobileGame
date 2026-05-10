from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import services
from .models import Player, Room
from .serializers import RoomSerializer


def _broadcast(room: Room) -> None:
    """Empurra snapshot serializado para todos os clientes WS da sala."""
    layer = get_channel_layer()
    if layer is None:
        return
    payload = RoomSerializer(room).data
    async_to_sync(layer.group_send)(
        f"room.{room.code}",
        {"type": "room.update", "payload": payload},
    )


def _get_player_or_403(room: Room, user):
    try:
        return Player.objects.get(room=room, user=user)
    except Player.DoesNotExist:
        return None


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_room(request):
    game_type = request.data.get("game_type")
    name = request.data.get("name", "").strip()
    if not game_type or not name:
        return Response(
            {"detail": "game_type e name são obrigatórios."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        room = services.create_room(host_user=request.user, game_type=game_type, host_name=name)
    except (ValueError, KeyError) as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(RoomSerializer(room).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    return Response(RoomSerializer(room).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def join_room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    name = request.data.get("name", "").strip()
    if not name:
        return Response({"detail": "name é obrigatório."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        services.join_room(room=room, user=request.user, name=name)
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    _broadcast(room)
    return Response(RoomSerializer(room).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    if room.host_id != request.user.id:
        return Response({"detail": "Apenas o host pode iniciar."}, status=status.HTTP_403_FORBIDDEN)
    try:
        services.start_room(room=room)
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    _broadcast(room)
    return Response(RoomSerializer(room).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def advance_room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    if room.host_id != request.user.id:
        return Response({"detail": "Apenas o host pode avançar."}, status=status.HTTP_403_FORBIDDEN)
    try:
        services.advance_room(room=room)
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    _broadcast(room)
    return Response(RoomSerializer(room).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def answer_room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    player = _get_player_or_403(room, request.user)
    if player is None:
        return Response({"detail": "Jogador não está nesta sala."}, status=status.HTTP_403_FORBIDDEN)
    try:
        services.submit_answer(
            room=room,
            player=player,
            round_index=int(request.data.get("round_index", -1)),
            answered_index=request.data.get("answered_index"),
            guess_lat=request.data.get("guess_lat"),
            guess_lng=request.data.get("guess_lng"),
            current_phase=request.data.get("current_phase"),
            elapsed_secs=request.data.get("elapsed_secs"),
        )
    except (ValueError, KeyError) as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    _broadcast(room)
    return Response(RoomSerializer(room).data)
