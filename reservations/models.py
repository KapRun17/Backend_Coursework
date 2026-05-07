from django.conf import settings
from django.db import models


class Event(models.Model):
    """Карточка мероприятия без привязки к конкретной дате показа."""

    class EventType(models.TextChoices):
        MOVIE = 'movie', 'Кино'
        THEATER = 'theater', 'Театр'

    title = models.CharField(max_length=255, verbose_name='Название')
    event_type = models.CharField(
        max_length=16,
        choices=EventType.choices,
        verbose_name='Тип мероприятия',
    )
    description = models.TextField(blank=True, verbose_name='Описание')
    venue = models.CharField(max_length=255, verbose_name='Место проведения')
    duration_minutes = models.PositiveIntegerField(
        default=120,
        verbose_name='Продолжительность в минутах',
    )
    is_published = models.BooleanField(default=True, verbose_name='Опубликовано')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'
        ordering = ['title']

    def __str__(self):
        return self.title


class Session(models.Model):
    """Конкретный сеанс или показ мероприятия на выбранную дату."""

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name='Мероприятие',
    )
    start_at = models.DateTimeField(verbose_name='Дата и время начала')
    is_published = models.BooleanField(default=True, verbose_name='Опубликовано')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        verbose_name = 'Сеанс'
        verbose_name_plural = 'Сеансы'
        ordering = ['start_at']

    def __str__(self):
        return f'{self.event.title} - {self.start_at:%d.%m.%Y %H:%M}'


class Ticket(models.Model):
    """Билет, который относится к конкретному сеансу."""

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Доступен'
        RESERVED = 'reserved', 'Зарезервирован'
        SOLD = 'sold', 'Продан'

    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name='tickets',
        verbose_name='Сеанс',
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
        ordering = ['session', 'seat_number']
        constraints = [
            # Ограничение защищает от дублирования одного места в рамках сеанса.
            models.UniqueConstraint(
                fields=['session', 'seat_number'],
                name='unique_ticket_seat_per_session',
            ),
        ]

    def __str__(self):
        return f'{self.session.event.title} - {self.seat_number}'


class Reservation(models.Model):
    """Запись о резервировании конкретного билета пользователем."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Активно'
        CANCELED = 'canceled', 'Отменено'
        EXPIRED = 'expired', 'Истекло'
        PURCHASED = 'purchased', 'Выкуплено'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='reservations',
        null=True,
        blank=True,
        verbose_name='Пользователь',
    )
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name='Билет',
    )
    customer_name = models.CharField(max_length=255, verbose_name='Имя клиента')
    customer_email = models.EmailField(verbose_name='Электронная почта')
    reserved_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата резервирования')
    expires_at = models.DateTimeField(verbose_name='Срок действия резерва')
    purchased_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата покупки',
    )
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


class Purchase(models.Model):
    """Запись о покупке билета, выполненной на основе резервирования."""

    class Status(models.TextChoices):
        COMPLETED = 'completed', 'Завершена'
        CANCELED = 'canceled', 'Отменена'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='purchases',
        null=True,
        blank=True,
        verbose_name='Пользователь',
    )
    reservation = models.OneToOneField(
        Reservation,
        on_delete=models.CASCADE,
        related_name='purchase',
        verbose_name='Резервирование',
    )
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='purchases',
        verbose_name='Билет',
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Сумма покупки',
    )
    purchased_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата покупки')
    canceled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата отмены покупки',
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.COMPLETED,
        verbose_name='Статус',
    )

    class Meta:
        verbose_name = 'Покупка'
        verbose_name_plural = 'Покупки'
        ordering = ['-purchased_at']

    def __str__(self):
        return f'Покупка {self.ticket} - {self.amount}'
