from django.urls import path

from . import views


app_name = 'reservations'

urlpatterns = [
    # Технический endpoint для первичной проверки работоспособности API.
    path('health/', views.health_check, name='health-check'),
    # Каталог мероприятий используется как стартовая точка выбора фильма или спектакля.
    path('events/', views.EventListView.as_view(), name='event-list'),
    # Сеансы по дате поддерживают сценарий, когда пользователь начинает с календаря.
    path('sessions/by-date/', views.SessionByDateListView.as_view(), name='session-by-date'),
    # Сеансы выбранного мероприятия поддерживают сценарий выбора дат после карточки.
    path('events/<int:event_id>/sessions/', views.EventSessionListView.as_view(), name='event-session-list'),
    # Билеты показываются уже после выбора конкретного сеанса.
    path('sessions/<int:session_id>/tickets/', views.TicketListView.as_view(), name='ticket-list'),
    # Создание резервирования фиксирует выбор клиента и меняет статус билета.
    path('reservations/', views.ReservationCreateView.as_view(), name='reservation-create'),
    # Mock-покупка завершает полный пользовательский цикл от выбора до оплаты.
    path(
        'reservations/<int:reservation_id>/purchase/',
        views.ReservationPurchaseView.as_view(),
        name='reservation-purchase',
    ),
]
