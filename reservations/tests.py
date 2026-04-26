from django.test import TestCase
from django.utils import timezone

from .models import Event


class EventApiTests(TestCase):
    """Проверки базового чтения опубликованных событий через API."""

    def test_event_list_returns_only_published_events(self):
        # Опубликованное событие должно быть видно в публичном списке.
        Event.objects.create(
            title='Концерт',
            venue='Большой зал',
            start_at=timezone.now(),
            is_published=True,
        )
        # Черновик события не должен попадать в публичный API.
        Event.objects.create(
            title='Закрытая репетиция',
            venue='Малая сцена',
            start_at=timezone.now(),
            is_published=False,
        )

        response = self.client.get('/api/events/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['title'], 'Концерт')
