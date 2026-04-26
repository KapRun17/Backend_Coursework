from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view
from rest_framework.generics import ListAPIView
from rest_framework.response import Response

from .models import Event
from .serializers import EventSerializer, HealthCheckSerializer


@extend_schema(responses=HealthCheckSerializer)
@api_view(['GET'])
def health_check(request):
    """Проверка доступности базового API приложения."""
    return Response({
        'status': 'ok',
        'service': 'ticket-reservation',
    })


class EventListView(ListAPIView):
    """Список опубликованных событий для выбора билетов."""

    serializer_class = EventSerializer

    def get_queryset(self):
        # В публичный список попадают только опубликованные события.
        return Event.objects.filter(is_published=True).order_by('start_at', 'title')
