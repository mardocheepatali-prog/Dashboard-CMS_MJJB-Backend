from rest_framework.authentication import SessionAuthentication


class SessionStricte(SessionAuthentication):
    """Session Django avec contrôle CSRF. Répond 401 (et non 403) à une personne non connectée."""

    def authenticate_header(self, request):
        return "Session"
