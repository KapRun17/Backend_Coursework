from django.contrib import admin

from .models import Event, Purchase, Reservation, Session, Ticket


class SessionInline(admin.TabularInline):
    """Встроенное редактирование сеансов внутри карточки мероприятия."""

    model = Session
    extra = 1
    fields = ('start_at', 'is_published')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """Настройки отображения мероприятий в административной панели."""

    list_display = ('title', 'event_type', 'venue', 'is_published')
    list_filter = ('event_type', 'is_published')
    search_fields = ('title', 'venue')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [SessionInline]


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    """Настройки отображения сеансов в административной панели."""

    list_display = ('event', 'start_at', 'is_published')
    list_filter = ('is_published', 'event__event_type')
    search_fields = ('event__title',)
    list_select_related = ('event',)
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'start_at'


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    """Настройки отображения билетов в административной панели."""

    list_display = ('session', 'seat_number', 'price', 'status')
    list_filter = ('status', 'session__event__event_type')
    search_fields = ('session__event__title', 'seat_number')
    list_select_related = ('session__event',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Настройки отображения резервирований в административной панели."""

    list_display = ('ticket', 'user', 'customer_name', 'customer_email', 'status', 'expires_at', 'purchased_at')
    list_filter = ('status', 'expires_at')
    search_fields = ('customer_name', 'customer_email', 'user__username', 'ticket__seat_number')
    list_select_related = ('ticket__session__event', 'user')
    readonly_fields = ('reserved_at', 'expires_at', 'purchased_at')
    date_hierarchy = 'reserved_at'


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    """Настройки отображения покупок в административной панели."""

    list_display = ('ticket', 'user', 'amount', 'status', 'purchased_at', 'canceled_at')
    list_filter = ('status', 'purchased_at')
    search_fields = (
        'ticket__seat_number',
        'user__username',
        'reservation__customer_name',
        'reservation__customer_email',
    )
    list_select_related = ('ticket__session__event', 'user', 'reservation')
    readonly_fields = ('purchased_at', 'canceled_at')
    date_hierarchy = 'purchased_at'
