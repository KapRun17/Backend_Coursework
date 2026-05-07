from datetime import datetime

from django.utils.dateparse import parse_date
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.generics import CreateAPIView, GenericAPIView, ListAPIView, RetrieveAPIView
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from .models import Event, Purchase, Reservation, Session, Ticket
from .serializers import (
    ReservationCancelSerializer,
    EventSerializer,
    HealthCheckSerializer,
    PurchaseCancelSerializer,
    PurchaseSerializer,
    ReservationCreateSerializer,
    ReservationPurchaseSerializer,
    ReservationSerializer,
    SessionSerializer,
    TicketSerializer,
)
from .services import release_expired_reservations


@extend_schema(responses=HealthCheckSerializer)
@api_view(['GET'])
def health_check(request):
    """Проверка доступности базового API приложения."""
    return Response({
        'status': 'ok',
        'service': 'ticket-reservation',
    })


class EventListView(ListAPIView):
    """Список опубликованных мероприятий для каталога."""

    serializer_class = EventSerializer

    def get_queryset(self):
        # В каталог попадают только опубликованные мероприятия.
        return Event.objects.filter(is_published=True).order_by('title')


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='date',
            location=OpenApiParameter.QUERY,
            required=True,
            type=str,
            description='Дата в формате YYYY-MM-DD.',
        ),
    ]
)
class SessionByDateListView(ListAPIView):
    """Список сеансов на выбранную дату."""

    serializer_class = SessionSerializer

    def get_queryset(self):
        # Отбор сеансов поддерживает сценарий выбора даты перед мероприятием.
        selected_date = parse_date(self.request.query_params.get('date', ''))
        queryset = Session.objects.filter(
            is_published=True,
            event__is_published=True,
        ).select_related('event')

        if selected_date is None:
            return queryset.none()

        return queryset.filter(start_at__date=selected_date).order_by('start_at', 'event__title')


class EventSessionListView(ListAPIView):
    """Список сеансов выбранного мероприятия."""

    serializer_class = SessionSerializer

    def get_queryset(self):
        # Отбор сеансов поддерживает сценарий выбора мероприятия перед датой.
        return Session.objects.filter(
            event_id=self.kwargs['event_id'],
            is_published=True,
            event__is_published=True,
        ).select_related('event').order_by('start_at')


class TicketListView(ListAPIView):
    """Список билетов выбранного сеанса."""

    serializer_class = TicketSerializer

    def get_queryset(self):
        # Перед выдачей списка освобождаются места с истекшей бронью.
        release_expired_reservations()
        # Клиент получает билеты только опубликованного сеанса.
        return Ticket.objects.filter(
            session_id=self.kwargs['session_id'],
            session__is_published=True,
            session__event__is_published=True,
        ).exclude(
            status=Ticket.Status.SOLD,
        ).select_related('session__event').order_by('seat_number')


@extend_schema(
    request=ReservationCreateSerializer,
    responses={201: ReservationSerializer},
)
class ReservationCreateView(CreateAPIView):
    """Создание резервирования для выбранного билета."""

    serializer_class = ReservationCreateSerializer

    def create(self, request, *args, **kwargs):
        """Возвращает созданное резервирование в удобном для клиента формате."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reservation = serializer.save()
        response_serializer = ReservationSerializer(reservation)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(
    request=None,
    responses={200: ReservationSerializer},
)
class ReservationPurchaseView(GenericAPIView):
    """Mock-покупка билета по активному резервированию."""

    serializer_class = ReservationPurchaseSerializer

    def get_reservation(self):
        """Возвращает резервирование по идентификатору из URL."""
        try:
            return Reservation.objects.select_related('ticket').get(pk=self.kwargs['reservation_id'])
        except Reservation.DoesNotExist as exc:
            raise NotFound('Указанное резервирование не найдено.') from exc

    def post(self, request, *args, **kwargs):
        """Завершает mock-покупку и помечает билет как проданный."""
        reservation = self.get_reservation()
        serializer = self.get_serializer(data=request.data, context={'reservation': reservation})
        serializer.is_valid(raise_exception=True)
        reservation = serializer.save()
        response_serializer = PurchaseSerializer(reservation.purchase)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


class ReservationDetailView(RetrieveAPIView):
    """Просмотр состояния резервирования по идентификатору."""

    serializer_class = ReservationSerializer

    def get_queryset(self):
        # Перед просмотром состояние брони синхронизируется с текущим временем.
        release_expired_reservations()
        return Reservation.objects.select_related('ticket__session__event')


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='user_id',
            location=OpenApiParameter.QUERY,
            required=False,
            type=int,
            description='Идентификатор пользователя для фильтрации списка.',
        ),
    ]
)
class ReservationListView(ListAPIView):
    """Список резервирований с возможностью фильтрации по пользователю."""

    serializer_class = ReservationSerializer

    def get_queryset(self):
        # Перед выдачей списка состояние брони синхронизируется с текущим временем.
        release_expired_reservations()
        queryset = Reservation.objects.select_related('ticket__session__event', 'user').order_by('-reserved_at')

        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        return queryset


@extend_schema(
    request=None,
    responses={200: ReservationSerializer},
)
class ReservationCancelView(GenericAPIView):
    """Ручная отмена активного резервирования."""

    serializer_class = ReservationCancelSerializer

    def get_reservation(self):
        """Возвращает резервирование по идентификатору из URL."""
        try:
            return Reservation.objects.select_related('ticket').get(pk=self.kwargs['reservation_id'])
        except Reservation.DoesNotExist as exc:
            raise NotFound('Указанное резервирование не найдено.') from exc

    def post(self, request, *args, **kwargs):
        """Отменяет активную бронь и освобождает билет."""
        reservation = self.get_reservation()
        serializer = self.get_serializer(data=request.data, context={'reservation': reservation})
        serializer.is_valid(raise_exception=True)
        reservation = serializer.save()
        response_serializer = ReservationSerializer(reservation)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    request=None,
    responses={200: PurchaseSerializer},
)
class PurchaseCancelView(GenericAPIView):
    """Отмена ранее завершенной покупки билета."""

    serializer_class = PurchaseCancelSerializer

    def get_purchase(self):
        """Возвращает покупку по идентификатору резервирования."""
        try:
            reservation = Reservation.objects.select_related('purchase', 'ticket').get(
                pk=self.kwargs['reservation_id']
            )
        except Reservation.DoesNotExist as exc:
            raise NotFound('Указанное резервирование не найдено.') from exc

        try:
            return reservation.purchase
        except Exception as exc:
            raise NotFound('Для указанного резервирования покупка не найдена.') from exc

    def post(self, request, *args, **kwargs):
        """Отменяет покупку и возвращает билет в список доступных."""
        purchase = self.get_purchase()
        serializer = self.get_serializer(data=request.data, context={'purchase': purchase})
        serializer.is_valid(raise_exception=True)
        purchase = serializer.save()
        response_serializer = PurchaseSerializer(purchase)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='user_id',
            location=OpenApiParameter.QUERY,
            required=False,
            type=int,
            description='Идентификатор пользователя для фильтрации списка покупок.',
        ),
    ]
)
class PurchaseListView(ListAPIView):
    """Список покупок с возможностью фильтрации по пользователю."""

    serializer_class = PurchaseSerializer

    def get_queryset(self):
        queryset = Purchase.objects.select_related('ticket__session__event', 'user').order_by('-purchased_at')

        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        return queryset
