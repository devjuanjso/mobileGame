import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import Room
from .serializers import RoomSerializer


class RoomConsumer(AsyncJsonWebsocketConsumer):
    """ws/rooms/<code>/?token=<jwt> — broadcast do estado da sala."""

    async def connect(self):
        self.code = self.scope["url_route"]["kwargs"]["code"].upper()
        user = self.scope.get("user")
        if user is None or not user.is_authenticated:
            await self.close(code=4401)
            return
        room = await self._get_room(self.code)
        if room is None:
            await self.close(code=4404)
            return
        self.group_name = f"room.{self.code}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        snapshot = await self._serialize(room)
        await self.send_json({"type": "room.update", "payload": snapshot})

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def room_update(self, event):
        await self.send_json({"type": "room.update", "payload": event["payload"]})

    @database_sync_to_async
    def _get_room(self, code):
        return Room.objects.filter(code=code).first()

    @database_sync_to_async
    def _serialize(self, room):
        return RoomSerializer(room).data

    @classmethod
    async def encode_json(cls, content):
        # JSONField pode trazer objetos não-JSON-nativos (datetime já vai como string via DRF)
        return json.dumps(content, default=str)
