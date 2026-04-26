from rest_framework import serializers

from .models import Event


class HealthCheckSerializer(serializers.Serializer):
    """Формат ответа технической проверки API."""

    status = serializers.CharField()
    service = serializers.CharField()


class EventSerializer(serializers.ModelSerializer):
    """Сериализатор опубликованных событий для публичного API."""

    class Meta:
        model = Event
        fields = (
            'id',
            'title',
            'description',
            'venue',
            'start_at',
        )
