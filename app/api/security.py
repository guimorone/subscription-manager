from django.http import HttpRequest

from authentication.service import AuthenticationService
from users.models import User


async def jwt_auth(request: HttpRequest) -> User | None:
    auth_value = request.headers.get("Authorization")
    if not auth_value:
        return None

    parts = auth_value.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None

    return await AuthenticationService.get_user_by_token(parts[1])
