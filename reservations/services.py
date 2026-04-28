from django.db import transaction
from django.utils import timezone

from .models import Reservation, Ticket


def release_expired_reservations():
    """Освобождает билеты по резервированиям, срок которых уже истек."""
    expired_reservations = list(
        Reservation.objects.filter(
            status=Reservation.Status.ACTIVE,
            expires_at__lte=timezone.now(),
            ticket__status=Ticket.Status.RESERVED,
        ).values_list('id', 'ticket_id')
    )

    if not expired_reservations:
        return 0

    reservation_ids = [reservation_id for reservation_id, _ in expired_reservations]
    ticket_ids = [ticket_id for _, ticket_id in expired_reservations]

    with transaction.atomic():
        # Просроченные резервирования помечаются как истекшие.
        Reservation.objects.filter(id__in=reservation_ids).update(
            status=Reservation.Status.EXPIRED,
        )
        # Билеты снова становятся доступными для выбора и покупки.
        Ticket.objects.filter(id__in=ticket_ids).update(
            status=Ticket.Status.AVAILABLE,
        )

    return len(reservation_ids)
