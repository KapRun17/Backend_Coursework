from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Event, Reservation, Session, Ticket
from .services import release_expired_reservations


class HealthCheckSerializer(serializers.Serializer):
    """Формат ответа технической проверки API."""

    status = serializers.CharField()
    service = serializers.CharField()


class EventSerializer(serializers.ModelSerializer):
    """Сериализатор карточки мероприятия для каталога."""

    class Meta:
        model = Event
        fields = (
            'id',
            'title',
            'event_type',
            'description',
            'venue',
            'duration_minutes',
        )


class SessionSerializer(serializers.ModelSerializer):
    """Сериализатор сеансов выбранного мероприятия."""

    event_id = serializers.IntegerField(source='event.id', read_only=True)
    title = serializers.CharField(source='event.title', read_only=True)
    event_type = serializers.CharField(source='event.event_type', read_only=True)
    venue = serializers.CharField(source='event.venue', read_only=True)

    class Meta:
        model = Session
        fields = (
            'id',
            'event_id',
            'title',
            'event_type',
            'venue',
            'start_at',
        )


class DateOptionSerializer(serializers.Serializer):
    """Сериализатор доступной даты для выбранного мероприятия."""

    date = serializers.DateField()


class TicketSerializer(serializers.ModelSerializer):
    """Сериализатор билетов выбранного сеанса."""

    session_id = serializers.IntegerField(source='session.id', read_only=True)
    event_id = serializers.IntegerField(source='session.event.id', read_only=True)

    class Meta:
        model = Ticket
        fields = (
            'id',
            'session_id',
            'event_id',
            'seat_number',
            'price',
            'status',
        )


class ReservationSerializer(serializers.ModelSerializer):
    """Сериализатор созданного резервирования."""

    ticket = TicketSerializer(read_only=True)

    class Meta:
        model = Reservation
        fields = (
            'id',
            'ticket',
            'customer_name',
            'customer_email',
            'reserved_at',
            'expires_at',
            'purchased_at',
            'status',
            'comment',
        )


class ReservationCreateSerializer(serializers.Serializer):
    """Сериализатор создания нового резервирования."""

    ticket_id = serializers.IntegerField()
    customer_name = serializers.CharField(max_length=255)
    customer_email = serializers.EmailField()
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate_ticket_id(self, value):
        """Проверяет существование билета и доступность связанного сеанса."""
        try:
            ticket = Ticket.objects.select_related('session__event').get(pk=value)
        except Ticket.DoesNotExist as exc:
            raise serializers.ValidationError('Указанный билет не существует.') from exc

        if not ticket.session.is_published or not ticket.session.event.is_published:
            raise serializers.ValidationError('Резервирование недоступно для скрытого сеанса.')

        return value

    def create(self, validated_data):
        """Создает резервирование и переводит билет в состояние резерва на одну минуту."""
        ticket_id = validated_data['ticket_id']
        comment = validated_data.get('comment', '')

        # Перед новой бронью освобождаются все резервы с истекшим временем.
        release_expired_reservations()

        with transaction.atomic():
            updated_rows = Ticket.objects.filter(
                pk=ticket_id,
                status=Ticket.Status.AVAILABLE,
            ).update(status=Ticket.Status.RESERVED)

            if updated_rows == 0:
                raise serializers.ValidationError({
                    'ticket_id': 'Выбранный билет уже недоступен для резервирования.'
                })

            ticket = Ticket.objects.select_related('session__event').get(pk=ticket_id)

            reservation = Reservation.objects.create(
                ticket=ticket,
                customer_name=validated_data['customer_name'],
                customer_email=validated_data['customer_email'],
                expires_at=timezone.now() + timezone.timedelta(minutes=1),
                status=Reservation.Status.ACTIVE,
                comment=comment,
            )

        return reservation


class ReservationPurchaseSerializer(serializers.Serializer):
    """Сериализатор mock-покупки ранее созданного резервирования."""

    def save(self, **kwargs):
        """Переводит активную бронь в состояние покупки."""
        reservation = self.context['reservation']

        # Перед покупкой освобождаются все уже просроченные резервы.
        release_expired_reservations()

        reservation.refresh_from_db()

        if reservation.status != Reservation.Status.ACTIVE:
            raise serializers.ValidationError('Покупка доступна только для активного резервирования.')

        if reservation.expires_at <= timezone.now():
            raise serializers.ValidationError('Срок действия брони истек.')

        with transaction.atomic():
            updated_reservations = Reservation.objects.filter(
                pk=reservation.pk,
                status=Reservation.Status.ACTIVE,
            ).update(
                status=Reservation.Status.PURCHASED,
                purchased_at=timezone.now(),
            )

            updated_tickets = Ticket.objects.filter(
                pk=reservation.ticket_id,
                status=Ticket.Status.RESERVED,
            ).update(status=Ticket.Status.SOLD)

            if updated_reservations == 0 or updated_tickets == 0:
                raise serializers.ValidationError('Не удалось завершить покупку выбранного билета.')

        reservation.refresh_from_db()
        return reservation
