from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from reservations.models import Event, Reservation, Session, Ticket


class Command(BaseCommand):
    help = 'Создает демонстрационные данные для проверки API резервирования билетов.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Удаляет существующие данные приложения и сбрасывает счетчики идентификаторов.',
        )

    def handle(self, *args, **options):
        if options['reset']:
            self._reset_application_data()

        self._create_demo_data()
        self.stdout.write(self.style.SUCCESS('Демонстрационные данные успешно созданы.'))

    def _reset_application_data(self):
        """Полностью очищает базу данных и сбрасывает счетчики идентификаторов."""
        call_command('flush', interactive=False)

    def _create_demo_data(self):
        """Создает набор мероприятий, сеансов и билетов для ручной проверки."""
        current_timezone = timezone.get_current_timezone()

        movie = Event.objects.create(
            title='Интерстеллар',
            event_type=Event.EventType.MOVIE,
            description='Научно-фантастический фильм.',
            venue='Кинозал 2',
            duration_minutes=169,
            is_published=True,
        )
        theater = Event.objects.create(
            title='Гамлет',
            event_type=Event.EventType.THEATER,
            description='Театральная постановка.',
            venue='Большая сцена',
            duration_minutes=150,
            is_published=True,
        )

        movie_session_1 = Session.objects.create(
            event=movie,
            start_at=timezone.datetime(2026, 5, 10, 18, 0, tzinfo=current_timezone),
            is_published=True,
        )
        movie_session_2 = Session.objects.create(
            event=movie,
            start_at=timezone.datetime(2026, 5, 11, 20, 0, tzinfo=current_timezone),
            is_published=True,
        )
        theater_session_1 = Session.objects.create(
            event=theater,
            start_at=timezone.datetime(2026, 5, 10, 19, 0, tzinfo=current_timezone),
            is_published=True,
        )

        for seat_number in ('A1', 'A2', 'A3', 'A4'):
            Ticket.objects.create(
                session=movie_session_1,
                seat_number=seat_number,
                price='500.00',
                status=Ticket.Status.AVAILABLE,
            )

        for seat_number in ('A1', 'A2', 'A3'):
            Ticket.objects.create(
                session=movie_session_2,
                seat_number=seat_number,
                price='550.00',
                status=Ticket.Status.AVAILABLE,
            )

        for seat_number in ('B1', 'B2', 'B3', 'B4'):
            Ticket.objects.create(
                session=theater_session_1,
                seat_number=seat_number,
                price='1200.00',
                status=Ticket.Status.AVAILABLE,
            )
