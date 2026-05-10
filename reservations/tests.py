from importlib import import_module
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework import serializers as drf_serializers

from .models import Event, Purchase, Reservation, Session, Ticket
from .serializers import ReservationPurchaseSerializer
from .services import release_expired_reservations

User = get_user_model()


class EventApiTests(TestCase):
    """Проверки каталога, сеансов и резервирования через API."""

    def setUp(self):
        """Создает тестовую учетную запись для проверки связей с пользователем."""
        self.user = User.objects.create_user(
            username='test_user',
            email='test_user@example.com',
            password='secret123',
        )

    def test_event_list_returns_only_published_events(self):
        """Публичный каталог должен скрывать неопубликованные мероприятия."""
        Event.objects.create(
            title='Гамлет',
            event_type=Event.EventType.THEATER,
            venue='Большой театр',
            duration_minutes=150,
            is_published=True,
        )
        Event.objects.create(
            title='Служебный показ',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 1',
            duration_minutes=90,
            is_published=False,
        )

        response = self.client.get('/api/events/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['title'], 'Гамлет')

    def test_session_list_by_date_returns_only_selected_day(self):
        """Список по дате должен возвращать только сеансы выбранного дня."""
        event = Event.objects.create(
            title='Интерстеллар',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 2',
            duration_minutes=169,
            is_published=True,
        )
        Session.objects.create(
            event=event,
            start_at=timezone.datetime(2026, 5, 10, 18, 0, tzinfo=timezone.get_current_timezone()),
            is_published=True,
        )
        Session.objects.create(
            event=event,
            start_at=timezone.datetime(2026, 5, 11, 20, 0, tzinfo=timezone.get_current_timezone()),
            is_published=True,
        )

        response = self.client.get('/api/sessions/by-date/?date=2026-05-10')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['title'], 'Интерстеллар')

    def test_event_session_list_returns_sessions_for_selected_event(self):
        """Список сеансов мероприятия должен поддерживать выбор дат после карточки."""
        event = Event.objects.create(
            title='Щелкунчик',
            event_type=Event.EventType.THEATER,
            venue='Сцена А',
            duration_minutes=140,
            is_published=True,
        )
        Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        Session.objects.create(
            event=event,
            start_at=timezone.now() + timezone.timedelta(days=1),
            is_published=True,
        )

        response = self.client.get(f'/api/events/{event.id}/sessions/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)
        self.assertEqual(response.json()[0]['event_id'], event.id)

    def test_ticket_list_returns_tickets_for_selected_session(self):
        """API должен возвращать билеты только выбранного опубликованного сеанса."""
        event = Event.objects.create(
            title='Пиковая дама',
            event_type=Event.EventType.THEATER,
            venue='Основная сцена',
            duration_minutes=130,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        Ticket.objects.create(
            session=session,
            seat_number='A1',
            price='1500.00',
            status=Ticket.Status.AVAILABLE,
        )
        Ticket.objects.create(
            session=session,
            seat_number='A2',
            price='1500.00',
            status=Ticket.Status.RESERVED,
        )

        response = self.client.get(f'/api/sessions/{session.id}/tickets/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)
        self.assertEqual(response.json()[0]['seat_number'], 'A1')

    def test_reservation_creation_marks_ticket_as_reserved(self):
        """Создание резервирования должно менять статус билета."""
        event = Event.objects.create(
            title='Дюна',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 5',
            duration_minutes=155,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='B5',
            price='2300.00',
            status=Ticket.Status.AVAILABLE,
        )

        response = self.client.post(
            '/api/reservations/',
            data={
                'user_id': self.user.id,
                'ticket_id': ticket.id,
                'customer_name': 'Иван Петров',
                'customer_email': 'ivan@example.com',
                'comment': 'Нужен билет у прохода',
            },
            content_type='application/json',
        )

        ticket.refresh_from_db()
        reservation = Reservation.objects.get()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(reservation.user, self.user)
        self.assertEqual(ticket.status, Ticket.Status.RESERVED)
        self.assertEqual(reservation.customer_name, 'Иван Петров')
        self.assertEqual(
            reservation.expires_at.replace(second=0, microsecond=0),
            (reservation.reserved_at + timezone.timedelta(minutes=1)).replace(second=0, microsecond=0),
        )

    def test_reservation_creation_rejects_unavailable_ticket(self):
        """Нельзя создать резервирование для уже недоступного билета."""
        event = Event.objects.create(
            title='Премьера',
            event_type=Event.EventType.THEATER,
            venue='Камерный зал',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='C3',
            price='1800.00',
            status=Ticket.Status.RESERVED,
        )

        response = self.client.post(
            '/api/reservations/',
            data={
                'ticket_id': ticket.id,
                'customer_name': 'Мария Соколова',
                'customer_email': 'maria@example.com',
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_purchase_marks_ticket_as_sold(self):
        """Mock-покупка должна переводить билет в состояние продажи."""
        event = Event.objects.create(
            title='Король Лев',
            event_type=Event.EventType.THEATER,
            venue='Главная сцена',
            duration_minutes=125,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='D7',
            price='2500.00',
            status=Ticket.Status.AVAILABLE,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='Ольга Смирнова',
            customer_email='olga@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )
        ticket.status = Ticket.Status.RESERVED
        ticket.save(update_fields=['status'])

        response = self.client.post(f'/api/reservations/{reservation.id}/purchase/', data={}, content_type='application/json')

        reservation.refresh_from_db()
        ticket.refresh_from_db()
        purchase = Purchase.objects.get()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(reservation.status, Reservation.Status.PURCHASED)
        self.assertIsNotNone(reservation.purchased_at)
        self.assertEqual(ticket.status, Ticket.Status.SOLD)
        self.assertEqual(purchase.user, reservation.user)
        self.assertEqual(purchase.status, Purchase.Status.COMPLETED)
        self.assertEqual(purchase.amount, ticket.price)

    def test_expired_reservation_returns_ticket_to_available(self):
        """Просроченная бронь должна освобождать билет для нового выбора."""
        event = Event.objects.create(
            title='Мастер и Маргарита',
            event_type=Event.EventType.THEATER,
            venue='Сцена Б',
            duration_minutes=145,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='E2',
            price='1700.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='Павел Миронов',
            customer_email='pavel@example.com',
            expires_at=timezone.now() - timezone.timedelta(seconds=5),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.get(f'/api/sessions/{session.id}/tickets/')

        reservation.refresh_from_db()
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(reservation.status, Reservation.Status.EXPIRED)
        self.assertEqual(ticket.status, Ticket.Status.AVAILABLE)
        self.assertEqual(response.json()[0]['status'], Ticket.Status.AVAILABLE)

    def test_expired_reservation_is_released_on_any_api_request(self):
        """Просроченная бронь должна сниматься при следующем обращении к API."""
        event = Event.objects.create(
            title='Солярис',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 3',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='F1',
            price='600.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='Елена Власова',
            customer_email='elena@example.com',
            expires_at=timezone.now() - timezone.timedelta(seconds=10),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.get('/api/events/')

        reservation.refresh_from_db()
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(reservation.status, Reservation.Status.EXPIRED)
        self.assertEqual(ticket.status, Ticket.Status.AVAILABLE)

    def test_reservation_detail_returns_created_reservation(self):
        """API должен возвращать текущее состояние резервирования."""
        event = Event.objects.create(
            title='Чайка',
            event_type=Event.EventType.THEATER,
            venue='Экспериментальная сцена',
            duration_minutes=110,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='G4',
            price='1400.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='Анна Романова',
            customer_email='anna@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.get(f'/api/reservations/{reservation.id}/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], reservation.id)
        self.assertEqual(response.json()['status'], Reservation.Status.ACTIVE)

    def test_reservation_list_can_be_filtered_by_user(self):
        """Список резервирований должен поддерживать фильтрацию по пользователю."""
        event = Event.objects.create(
            title='Идиот',
            event_type=Event.EventType.THEATER,
            venue='Сцена В',
            duration_minutes=115,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='K1',
            price='1300.00',
            status=Ticket.Status.RESERVED,
        )
        Reservation.objects.create(
            user=self.user,
            ticket=ticket,
            customer_name='Пользователь 1',
            customer_email='user1@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.get(f'/api/reservations/list/?user_id={self.user.id}')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['user_id'], self.user.id)

    def test_health_check_returns_service_status(self):
        """РўРµС…РЅРёС‡РµСЃРєРёР№ endpoint РґРѕР»Р¶РµРЅ РІРѕР·РІСЂР°С‰Р°С‚СЊ СЃС‚Р°С‚СѓСЃ СЃРµСЂРІРёСЃР°."""
        response = self.client.get('/api/health/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')
        self.assertEqual(response.json()['service'], 'ticket-reservation')

    def test_session_by_date_returns_empty_list_for_invalid_date(self):
        """РќРµРєРѕСЂСЂРµРєС‚РЅР°СЏ РґР°С‚Р° РЅРµ РґРѕР»Р¶РЅР° РїСЂРёРІРѕРґРёС‚СЊ Рє РѕС€РёР±РєРµ API."""
        response = self.client.get('/api/sessions/by-date/?date=not-a-date')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_purchase_returns_404_for_missing_reservation(self):
        """РџРѕРєСѓРїРєР° РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµР№ Р±СЂРѕРЅРё РґРѕР»Р¶РЅР° РІРѕР·РІСЂР°С‰Р°С‚СЊ 404."""
        response = self.client.post('/api/reservations/9999/purchase/', data={}, content_type='application/json')

        self.assertEqual(response.status_code, 404)

    def test_cancel_returns_404_for_missing_reservation(self):
        """РћС‚РјРµРЅР° РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµР№ Р±СЂРѕРЅРё РґРѕР»Р¶РЅР° РІРѕР·РІСЂР°С‰Р°С‚СЊ 404."""
        response = self.client.post('/api/reservations/9999/cancel/', data={}, content_type='application/json')

        self.assertEqual(response.status_code, 404)

    def test_purchase_cancel_returns_404_for_missing_reservation(self):
        """РћС‚РјРµРЅР° РїРѕРєСѓРїРєРё РґР»СЏ РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµР№ Р±СЂРѕРЅРё РґРѕР»Р¶РЅР° РІРѕР·РІСЂР°С‰Р°С‚СЊ 404."""
        response = self.client.post('/api/reservations/9999/purchase/cancel/', data={}, content_type='application/json')

        self.assertEqual(response.status_code, 404)

    def test_purchase_cancel_returns_404_when_purchase_missing(self):
        """РћС‚РјРµРЅР° РїРѕРєСѓРїРєРё РЅРµРІРѕР·РјРѕР¶РЅР° Р±РµР· СЃРІСЏР·Р°РЅРЅРѕР№ Р·Р°РїРёСЃРё Рѕ РїРѕРєСѓРїРєРµ."""
        event = Event.objects.create(
            title='РўРµСЃС‚ Р±РµР· РїРѕРєСѓРїРєРё',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 1',
            duration_minutes=90,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='M1',
            price='500.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РўРµСЃС‚РѕРІС‹Р№ РєР»РёРµРЅС‚',
            customer_email='nopurchase@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/cancel/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 404)


class ReservationValidationTests(TestCase):
    """Р”РѕРїРѕР»РЅРёС‚РµР»СЊРЅС‹Рµ РїСЂРѕРІРµСЂРєРё РѕС€РёР±РѕРє РІР°Р»РёРґР°С†РёРё Рё РєСЂР°РµРІС‹С… СЃС†РµРЅР°СЂРёРµРІ."""

    def setUp(self):
        self.active_user = User.objects.create_user(
            username='active_user',
            email='active@example.com',
            password='secret123',
        )
        self.inactive_user = User.objects.create_user(
            username='inactive_user',
            email='inactive@example.com',
            password='secret123',
            is_active=False,
        )

    def test_model_string_representations_are_human_readable(self):
        """РћСЃРЅРѕРІРЅС‹Рµ СЃСѓС‰РЅРѕСЃС‚Рё РґРѕР»Р¶РЅС‹ РёРјРµС‚СЊ РѕСЃРјС‹СЃР»РµРЅРЅРѕРµ СЃС‚СЂРѕРєРѕРІРѕРµ РїСЂРµРґСЃС‚Р°РІР»РµРЅРёРµ."""
        event = Event.objects.create(
            title='РЎС‚СЂРѕРєРѕРІС‹Р№ С‚РµСЃС‚',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 2',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.datetime(2026, 5, 10, 18, 0, tzinfo=timezone.get_current_timezone()),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='A10',
            price='700.00',
            status=Ticket.Status.AVAILABLE,
        )
        reservation = Reservation.objects.create(
            user=self.active_user,
            ticket=ticket,
            customer_name='РЎС‚СЂРѕРєРѕРІС‹Р№ РєР»РёРµРЅС‚',
            customer_email='strings@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )
        purchase = Purchase.objects.create(
            user=self.active_user,
            reservation=reservation,
            ticket=ticket,
            amount='700.00',
            status=Purchase.Status.COMPLETED,
        )

        self.assertEqual(str(event), 'РЎС‚СЂРѕРєРѕРІС‹Р№ С‚РµСЃС‚')
        self.assertIn('РЎС‚СЂРѕРєРѕРІС‹Р№ С‚РµСЃС‚', str(session))
        self.assertEqual(str(ticket), 'РЎС‚СЂРѕРєРѕРІС‹Р№ С‚РµСЃС‚ - A10')
        self.assertEqual(str(reservation), f'РЎС‚СЂРѕРєРѕРІС‹Р№ РєР»РёРµРЅС‚ - {ticket}')
        self.assertIn(str(ticket), str(purchase))
        self.assertIn('700.00', str(purchase))

    def test_reservation_creation_rejects_inactive_user(self):
        """РќРµР°РєС‚РёРІРЅР°СЏ СѓС‡РµС‚РЅР°СЏ Р·Р°РїРёСЃСЊ РЅРµ РґРѕР»Р¶РЅР° РёСЃРїРѕР»СЊР·РѕРІР°С‚СЊСЃСЏ РґР»СЏ Р±СЂРѕРЅРё."""
        event = Event.objects.create(
            title='РќРµР°РєС‚РёРІРЅС‹Р№ РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 3',
            duration_minutes=110,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(session=session, seat_number='B1', price='800.00')

        response = self.client.post(
            '/api/reservations/',
            data={
                'user_id': self.inactive_user.id,
                'ticket_id': ticket.id,
                'customer_name': 'РќРµР°РєС‚РёРІРЅС‹Р№',
                'customer_email': 'inactive@example.com',
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('user_id', response.json())

    def test_reservation_creation_rejects_unknown_ticket(self):
        """Р‘СЂРѕРЅСЊ РЅРµРІРѕР·РјРѕР¶РЅР° РґР»СЏ РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ Р±РёР»РµС‚Р°."""
        response = self.client.post(
            '/api/reservations/',
            data={
                'user_id': self.active_user.id,
                'ticket_id': 9999,
                'customer_name': 'РљР»РёРµРЅС‚',
                'customer_email': 'unknown-ticket@example.com',
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('ticket_id', response.json())

    def test_reservation_creation_rejects_hidden_session(self):
        """Р—Р°РєСЂС‹С‚С‹Рµ СЃРµР°РЅСЃС‹ РЅРµ РґРѕР»Р¶РЅС‹ Р±С‹С‚СЊ РґРѕСЃС‚СѓРїРЅС‹ РґР»СЏ Р±СЂРѕРЅРё."""
        event = Event.objects.create(
            title='РЎРєСЂС‹С‚С‹Р№ СЃРµР°РЅСЃ',
            event_type=Event.EventType.THEATER,
            venue='Р—Р°Р» 4',
            duration_minutes=120,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=False)
        ticket = Ticket.objects.create(session=session, seat_number='B2', price='850.00')

        response = self.client.post(
            '/api/reservations/',
            data={
                'user_id': self.active_user.id,
                'ticket_id': ticket.id,
                'customer_name': 'РљР»РёРµРЅС‚',
                'customer_email': 'hidden@example.com',
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('ticket_id', response.json())

    def test_purchase_rejects_non_active_reservation(self):
        """РџРѕРєСѓРїРєР° РЅРµРІРѕР·РјРѕР¶РЅР° РґР»СЏ РЅРµР°РєС‚РёРІРЅРѕР№ Р±СЂРѕРЅРё."""
        event = Event.objects.create(
            title='РќРµР°РєС‚РёРІРЅР°СЏ Р±СЂРѕРЅСЊ',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 5',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='C1',
            price='900.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='inactive-reservation@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.CANCELED,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    @patch('reservations.serializers.release_expired_reservations')
    def test_purchase_rejects_expired_reservation(self, mocked_release):
        """РџРѕРєСѓРїРєР° РЅРµРґРѕСЃС‚СѓРїРЅР° РїРѕСЃР»Рµ РёСЃС‚РµС‡РµРЅРёСЏ СЃСЂРѕРєР° Р±СЂРѕРЅРё."""
        mocked_release.return_value = None
        event = Event.objects.create(
            title='РџСЂРѕСЃСЂРѕС‡РµРЅРЅР°СЏ Р±СЂРѕРЅСЊ',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 6',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='C2',
            price='900.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='expired@example.com',
            expires_at=timezone.now() - timezone.timedelta(seconds=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    @patch('reservations.serializers.release_expired_reservations')
    def test_purchase_serializer_raises_for_expired_reservation(self, mocked_release):
        """РЎРµСЂРёР°Р»РёР·Р°С‚РѕСЂ РїРѕРєСѓРїРєРё РґРѕР»Р¶РµРЅ РѕС‚РґРµР»СЊРЅРѕ РѕР±СЂР°Р±Р°С‚С‹РІР°С‚СЊ РёСЃС‚РµРєС€СѓСЋ Р±СЂРѕРЅСЊ."""
        mocked_release.return_value = None
        event = Event.objects.create(
            title='РџСЂРѕСЃСЂРѕС‡РµРЅРЅС‹Р№ СЃРµСЂРёР°Р»РёР·Р°С‚РѕСЂ',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 6A',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='C2A',
            price='900.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='serializer-expired@example.com',
            expires_at=timezone.now() - timezone.timedelta(seconds=1),
            status=Reservation.Status.ACTIVE,
        )
        serializer = ReservationPurchaseSerializer(context={'reservation': reservation})

        with self.assertRaises(drf_serializers.ValidationError):
            serializer.save()

    def test_purchase_rejects_inconsistent_ticket_state(self):
        """РџРѕРєСѓРїРєР° РЅРµ РґРѕР»Р¶РЅР° РїСЂРѕС…РѕРґРёС‚СЊ РїСЂРё РЅР°СЂСѓС€РµРЅРЅРѕРј СЃРѕСЃС‚РѕСЏРЅРёРё Р±РёР»РµС‚Р°."""
        event = Event.objects.create(
            title='РќРµСЃРѕРіР»Р°СЃРѕРІР°РЅРЅС‹Р№ Р±РёР»РµС‚',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 7',
            duration_minutes=100,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='C3',
            price='900.00',
            status=Ticket.Status.AVAILABLE,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='inconsistent@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_cancel_rejects_non_active_reservation(self):
        """РћС‚РјРµРЅСЏС‚СЊ РјРѕР¶РЅРѕ С‚РѕР»СЊРєРѕ Р°РєС‚РёРІРЅСѓСЋ Р±СЂРѕРЅСЊ."""
        event = Event.objects.create(
            title='РћС‚РјРµРЅР° РЅРµР°РєС‚РёРІРЅРѕР№ Р±СЂРѕРЅРё',
            event_type=Event.EventType.THEATER,
            venue='Р—Р°Р» 8',
            duration_minutes=130,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='D1',
            price='1000.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='canceled@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.CANCELED,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/cancel/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_cancel_rejects_inconsistent_ticket_state(self):
        """РћС‚РјРµРЅР° РґРѕР»Р¶РЅР° РѕС‚РєР»РѕРЅСЏС‚СЊСЃСЏ, РµСЃР»Рё Р±РёР»РµС‚ СѓР¶Рµ РѕСЃРІРѕР±РѕР¶РґРµРЅ."""
        event = Event.objects.create(
            title='РќРµСЃРѕРіР»Р°СЃРѕРІР°РЅРЅР°СЏ РѕС‚РјРµРЅР°',
            event_type=Event.EventType.THEATER,
            venue='Р—Р°Р» 9',
            duration_minutes=130,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='D2',
            price='1000.00',
            status=Ticket.Status.AVAILABLE,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='cancel-state@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/cancel/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_purchase_cancel_rejects_non_completed_purchase(self):
        """РћС‚РјРµРЅР° РЅРµРІРѕР·РјРѕР¶РЅР° РґР»СЏ СѓР¶Рµ РѕС‚РјРµРЅРµРЅРЅРѕР№ РїРѕРєСѓРїРєРё."""
        event = Event.objects.create(
            title='РќРµР°РєС‚РёРІРЅР°СЏ РїРѕРєСѓРїРєР°',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 10',
            duration_minutes=140,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='E1',
            price='1100.00',
            status=Ticket.Status.SOLD,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='purchase-canceled@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            purchased_at=timezone.now(),
            status=Reservation.Status.PURCHASED,
        )
        Purchase.objects.create(
            reservation=reservation,
            ticket=ticket,
            amount='1100.00',
            status=Purchase.Status.CANCELED,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/cancel/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_purchase_cancel_rejects_inconsistent_ticket_state(self):
        """РћС‚РјРµРЅР° РїРѕРєСѓРїРєРё РґРѕР»Р¶РЅР° РѕС‚РєР»РѕРЅСЏС‚СЊСЃСЏ, РµСЃР»Рё Р±РёР»РµС‚ СѓР¶Рµ РЅРµ РїРѕРјРµС‡РµРЅ РєР°Рє РїСЂРѕРґР°РЅРЅС‹Р№."""
        event = Event.objects.create(
            title='РќРµСЃРѕРіР»Р°СЃРѕРІР°РЅРЅР°СЏ РїРѕРєСѓРїРєР°',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 11',
            duration_minutes=140,
            is_published=True,
        )
        session = Session.objects.create(event=event, start_at=timezone.now(), is_published=True)
        ticket = Ticket.objects.create(
            session=session,
            seat_number='E2',
            price='1100.00',
            status=Ticket.Status.AVAILABLE,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='РљР»РёРµРЅС‚',
            customer_email='purchase-state@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            purchased_at=timezone.now(),
            status=Reservation.Status.PURCHASED,
        )
        Purchase.objects.create(
            reservation=reservation,
            ticket=ticket,
            amount='1100.00',
            status=Purchase.Status.COMPLETED,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/cancel/',
            data={},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)


class InfrastructureTests(TransactionTestCase):
    """РџСЂРѕРІРµСЂРєРё СЃР»СѓР¶РµР±РЅС‹С… РєРѕРјРїРѕРЅРµРЅС‚РѕРІ РїСЂРѕРµРєС‚Р°."""

    reset_sequences = True

    def setUp(self):
        self.user = User.objects.create_user(
            username='infrastructure_user',
            email='infra@example.com',
            password='secret123',
        )

    def test_seed_demo_data_command_creates_expected_entities(self):
        """РљРѕРјР°РЅРґР° Р·Р°РїРѕР»РЅРµРЅРёСЏ РґРѕР»Р¶РЅР° СЃРѕР·РґР°РІР°С‚СЊ РґРµРјРѕРЅСЃС‚СЂР°С†РёРѕРЅРЅС‹Р№ РЅР°Р±РѕСЂ РґР°РЅРЅС‹С…."""
        Event.objects.create(
            title='Р’СЂРµРјРµРЅРЅРѕРµ СЃРѕР±С‹С‚РёРµ',
            event_type=Event.EventType.MOVIE,
            venue='Р—Р°Р» 12',
            duration_minutes=90,
            is_published=True,
        )

        call_command('seed_demo_data', '--reset')

        self.assertTrue(User.objects.filter(username='demo_user').exists())
        self.assertTrue(User.objects.filter(username='demo_admin').exists())
        self.assertEqual(Event.objects.count(), 2)
        self.assertEqual(Session.objects.count(), 3)
        self.assertEqual(Ticket.objects.count(), 11)
        self.assertEqual(Reservation.objects.count(), 2)
        self.assertEqual(Purchase.objects.count(), 1)

    def test_wsgi_and_asgi_modules_expose_application(self):
        """РўРѕС‡РєРё РІС…РѕРґР° WSGI Рё ASGI РґРѕР»Р¶РЅС‹ РёРЅРёС†РёР°Р»РёР·РёСЂРѕРІР°С‚СЊ Django-РїСЂРёР»РѕР¶РµРЅРёРµ."""
        asgi_module = import_module('config.asgi')
        wsgi_module = import_module('config.wsgi')

        self.assertIsNotNone(asgi_module.application)
        self.assertIsNotNone(wsgi_module.application)

    def test_cancel_returns_ticket_to_available(self):
        """Ручная отмена брони должна освобождать билет."""
        event = Event.objects.create(
            title='Начало',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 4',
            duration_minutes=148,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='H6',
            price='700.00',
            status=Ticket.Status.RESERVED,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='Дмитрий Волков',
            customer_email='dmitry@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            status=Reservation.Status.ACTIVE,
        )

        response = self.client.post(f'/api/reservations/{reservation.id}/cancel/', data={}, content_type='application/json')

        reservation.refresh_from_db()
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(reservation.status, Reservation.Status.CANCELED)
        self.assertEqual(ticket.status, Ticket.Status.AVAILABLE)

    def test_purchase_cancel_returns_ticket_to_available(self):
        """Отмена покупки должна возвращать билет в доступное состояние."""
        event = Event.objects.create(
            title='Матрица',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 1',
            duration_minutes=136,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='J3',
            price='900.00',
            status=Ticket.Status.SOLD,
        )
        reservation = Reservation.objects.create(
            ticket=ticket,
            customer_name='Игорь Мельников',
            customer_email='igor@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            purchased_at=timezone.now(),
            status=Reservation.Status.PURCHASED,
        )
        purchase = Purchase.objects.create(
            reservation=reservation,
            ticket=ticket,
            amount='900.00',
            status=Purchase.Status.COMPLETED,
        )

        response = self.client.post(
            f'/api/reservations/{reservation.id}/purchase/cancel/',
            data={},
            content_type='application/json',
        )

        ticket.refresh_from_db()
        purchase.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ticket.status, Ticket.Status.AVAILABLE)
        self.assertEqual(purchase.status, Purchase.Status.CANCELED)
        self.assertIsNotNone(purchase.canceled_at)

    def test_purchase_list_can_be_filtered_by_user(self):
        """Список покупок должен поддерживать фильтрацию по пользователю."""
        event = Event.objects.create(
            title='Тенет',
            event_type=Event.EventType.MOVIE,
            venue='Кинозал 6',
            duration_minutes=150,
            is_published=True,
        )
        session = Session.objects.create(
            event=event,
            start_at=timezone.now(),
            is_published=True,
        )
        ticket = Ticket.objects.create(
            session=session,
            seat_number='L2',
            price='950.00',
            status=Ticket.Status.SOLD,
        )
        reservation = Reservation.objects.create(
            user=self.user,
            ticket=ticket,
            customer_name='Пользователь 2',
            customer_email='user2@example.com',
            expires_at=timezone.now() + timezone.timedelta(minutes=1),
            purchased_at=timezone.now(),
            status=Reservation.Status.PURCHASED,
        )
        Purchase.objects.create(
            user=self.user,
            reservation=reservation,
            ticket=ticket,
            amount='950.00',
            status=Purchase.Status.COMPLETED,
        )

        response = self.client.get(f'/api/purchases/?user_id={self.user.id}')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]['user_id'], self.user.id)
