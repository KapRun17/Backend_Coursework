from django.contrib import admin

from .models import Event, Reservation, Ticket


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """Настройки отображения событий в административной панели."""

    list_display = ('title', 'venue', 'start_at', 'is_published')
    list_filter = ('is_published', 'start_at')
    search_fields = ('title', 'venue')


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    """Настройки отображения билетов в административной панели."""

    list_display = ('event', 'seat_number', 'price', 'status')
    list_filter = ('status', 'event')
    search_fields = ('event__title', 'seat_number')


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Настройки отображения резервирований в административной панели."""

    list_display = ('ticket', 'customer_name', 'customer_email', 'status', 'expires_at')
    list_filter = ('status', 'expires_at')
    search_fields = ('customer_name', 'customer_email', 'ticket__seat_number')
