from django.urls import path

from . import views


app_name = 'reservations'

urlpatterns = [
    # Технический endpoint для первичной проверки работоспособности API.
    path('health/', views.health_check, name='health-check'),
    # Публичный список событий используется как стартовая точка выбора билетов.
    path('events/', views.EventListView.as_view(), name='event-list'),
]
