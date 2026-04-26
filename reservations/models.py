from django.db import models


class Event(models.Model):
    """Событие, для которого доступны билеты."""

    title = models.CharField(max_length=255, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    venue = models.CharField(max_length=255, verbose_name='Место проведения')
    start_at = models.DateTimeField(verbose_name='Дата и время начала')
    is_published = models.BooleanField(default=True, verbose_name='Опубликовано')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        verbose_name = 'Событие'
        verbose_name_plural = 'События'
        ordering = ['start_at', 'title']

    def __str__(self):
        return self.title


class Ticket(models.Model):
    """Билет, который может быть зарезервирован пользователем."""

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Доступен'
        RESERVED = 'reserved', 'Зарезервирован'
        SOLD = 'sold', 'Продан'

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='tickets',
        verbose_name='Событие',
    )
    seat_number = models.CharField(max_length=32, verbose_name='Номер места')
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Стоимость',
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.AVAILABLE,
        verbose_name='Статус',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        verbose_name = 'Билет'
        verbose_name_plural = 'Билеты'
        ordering = ['event', 'seat_number']
        constraints = [
            # Ограничение защищает от дублирования одного места в рамках события.
            models.UniqueConstraint(
                fields=['event', 'seat_number'],
                name='unique_ticket_seat_per_event',
            ),
        ]

    def __str__(self):
        return f'{self.event.title} - {self.seat_number}'


class Reservation(models.Model):
    """Запись о резервировании конкретного билета пользователем."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Активно'
        CANCELED = 'canceled', 'Отменено'
        EXPIRED = 'expired', 'Истекло'

    ticket = models.OneToOneField(
        Ticket,
        on_delete=models.CASCADE,
        related_name='reservation',
        verbose_name='Билет',
    )
    customer_name = models.CharField(max_length=255, verbose_name='Имя клиента')
    customer_email = models.EmailField(verbose_name='Электронная почта')
    reserved_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата резервирования')
    expires_at = models.DateTimeField(verbose_name='Срок действия резерва')
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name='Статус',
    )
    comment = models.TextField(blank=True, verbose_name='Комментарий')

    class Meta:
        verbose_name = 'Резервирование'
        verbose_name_plural = 'Резервирования'
        ordering = ['-reserved_at']

    def __str__(self):
        return f'{self.customer_name} - {self.ticket}'
