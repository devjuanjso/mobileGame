from django.urls import path

from . import views

urlpatterns = [
    path("", views.create_room, name="room-create"),
    path("<str:code>/", views.get_room, name="room-detail"),
    path("<str:code>/join/", views.join_room, name="room-join"),
    path("<str:code>/start/", views.start_room, name="room-start"),
    path("<str:code>/advance/", views.advance_room, name="room-advance"),
    path("<str:code>/answer/", views.answer_room, name="room-answer"),
]
