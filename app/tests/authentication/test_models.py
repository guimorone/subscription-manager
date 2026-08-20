import pytest
from django.contrib.auth import get_user_model

from authentication.models import DeviceCodeSession, JWTSession
from partners.models import Partner, PartnerCode

User = get_user_model()


@pytest.mark.django_db
def test_jwt_session_str() -> None:
    user = User.objects.create(username="testuser", password="password")
    session = JWTSession.objects.create(user=user)
    assert str(session) == str(session.uuid)


@pytest.mark.django_db
def test_device_code_session_str() -> None:
    partner = Partner.objects.create(code=PartnerCode.INTERNAL, description="Internal")
    user = User.objects.create(username="testuser", password="password")
    jwt_session = JWTSession.objects.create(user=user)
    session = DeviceCodeSession.objects.create(partner=partner, jwt_session=jwt_session)
    assert str(session) == str(session.code)
