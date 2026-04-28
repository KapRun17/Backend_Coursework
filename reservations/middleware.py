from .services import release_expired_reservations


class ExpiredReservationCleanupMiddleware:
    """Освобождает просроченные брони при обращении к приложению."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Очистка запускается перед обработкой запроса, чтобы клиент видел актуальные статусы.
        if request.path.startswith('/api/') or request.path.startswith('/admin/'):
            release_expired_reservations()

        return self.get_response(request)
