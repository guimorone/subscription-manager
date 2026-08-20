from typing import Any

import pytest

from users.exceptions import IdentityCodeAlreadyExistsError, UserAlreadyExistsError
from users.models import User
from users.models.user_agreement import UserAgreementKind
from users.models.user_identity_document import UserIdentityDocument, UserIdentityDocumentType
from users.schemas import UserAddressData, UserAgreementData, UserCreateData, UserIdentityDocumentData, UserUpdateData
from users.service import UserService


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_id_found(user: User) -> None:
    result = await UserService.get_user_by_id(user.id)
    assert result is not None
    assert result.id == user.id


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_id_not_found() -> None:
    result = await UserService.get_user_by_id(99999)
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_email_found(user: User) -> None:
    result = await UserService.get_user_by_email(user.email)
    assert result is not None
    assert result.email == user.email


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_email_not_found() -> None:
    result = await UserService.get_user_by_email("nonexistent@example.com")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_address_found(user: User, user_address: Any) -> None:
    result = await UserService.get_user_address(user)
    assert result is not None
    assert result.user_id == user.id


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_address_not_found(user: User) -> None:
    result = await UserService.get_user_address(user)
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_last_login(user: User) -> None:
    await UserService.update_last_login(user)
    await user.arefresh_from_db()
    assert user.last_login is not None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_user_duplicate_email_raises(user: User) -> None:
    data = UserCreateData(email=user.email)
    with pytest.raises(UserAlreadyExistsError):
        await UserService.create_user(data)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_user_success() -> None:
    data = UserCreateData(email="newuser@example.com", first_name="New", last_name="User")
    result = await UserService.create_user(data)
    assert result.id is not None
    assert result.email == "newuser@example.com"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_first_last_name(user: User) -> None:
    service = UserService()
    data = UserUpdateData(first_name="Updated", last_name="Name")
    result = await service.update_user(user, data)
    assert result.first_name == "Updated"
    assert result.last_name == "Name"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_identity_document_found(user: User, user_identity_document: Any) -> None:
    result = await UserService.get_user_identity_document(user, UserIdentityDocumentType.BR_CPF)
    assert result is not None
    assert result.identity_code == user_identity_document.identity_code


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_identity_document_not_found(user: User) -> None:
    result = await UserService.get_user_identity_document(user, UserIdentityDocumentType.BR_CPF)
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_last_agreements_empty(user: User) -> None:
    result = await UserService.get_last_agreements(user)
    assert result == []


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_last_agreements_returns_agreements(user: User, user_agreement: Any) -> None:
    result = await UserService.get_last_agreements(user)
    assert len(result) >= 1
    assert any(a.kind == user_agreement.kind for a in result)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_address_creates(user: User) -> None:
    service = UserService()
    data = UserUpdateData(
        address=UserAddressData(
            country="BR",
            state="SP",
            city="São Paulo",
            street="Rua Nova",
            number="42",
            neighbourhood="Centro",
            zip_code="01310100",
        )
    )
    result = await service.update_user(user, data)
    assert result.id == user.id
    address = await UserService.get_user_address(user)
    assert address is not None
    assert address.city == "São Paulo"
    assert address.street == "Rua Nova"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_agreements_creates(user: User) -> None:
    service = UserService()
    data = UserUpdateData(
        agreements=[
            UserAgreementData(kind=UserAgreementKind.PRIVACY_POLICY, version="2.0"),
        ]
    )
    await service.update_user(user, data)
    result = await UserService.get_last_agreements(user)
    assert len(result) >= 1
    assert any(a.kind == UserAgreementKind.PRIVACY_POLICY.value and a.version == "2.0" for a in result)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_agreements_skips_duplicate_kind(user: User) -> None:
    service = UserService()
    data = UserUpdateData(
        agreements=[
            UserAgreementData(kind=UserAgreementKind.TERMS_OF_USE, version="1.0"),
            UserAgreementData(kind=UserAgreementKind.TERMS_OF_USE, version="1.0"),
        ]
    )
    await service.update_user(user, data)
    result = await UserService.get_last_agreements(user)
    terms = [a for a in result if a.kind == UserAgreementKind.TERMS_OF_USE.value]
    assert len(terms) == 1


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_address_updates_existing(user: User, user_address: Any) -> None:
    service = UserService()
    data = UserUpdateData(
        address=UserAddressData(
            country="BR",
            state="RJ",
            city="Rio",
            street="Av Nova",
            number="100",
            neighbourhood="Centro",
            zip_code="20040020",
        )
    )
    await service.update_user(user, data)
    address = await UserService.get_user_address(user)
    assert address is not None
    assert address.city == "Rio"
    assert address.street == "Av Nova"
    assert address.state == "RJ"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_identity_document_updates_existing(user: User, user_identity_document: Any) -> None:
    service = UserService()
    data = UserUpdateData(
        identity_document=UserIdentityDocumentData(
            kind=UserIdentityDocumentType.BR_CPF,
            identity_code="52998224725",
        )
    )
    await service.update_user(user, data)
    doc = await UserService.get_user_identity_document(user, UserIdentityDocumentType.BR_CPF)
    assert doc is not None
    assert doc.identity_code == "52998224725"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_identity_document_creates_new(user: User) -> None:
    service = UserService()
    data = UserUpdateData(
        identity_document=UserIdentityDocumentData(
            kind=UserIdentityDocumentType.BR_CPF,
            identity_code="52998224725",
        )
    )
    await service.update_user(user, data)
    doc = await UserService.get_user_identity_document(user, UserIdentityDocumentType.BR_CPF)
    assert doc is not None
    assert doc.identity_code == "52998224725"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_update_user_with_identity_document_duplicate_code_raises(user: User, user_identity_document: Any) -> None:
    other_user = await User.objects.acreate_user(email=f"other-{user.id}@example.com", password="x", is_active=True)
    await UserIdentityDocument.objects.acreate(
        user=other_user, kind=UserIdentityDocumentType.BR_CPF, identity_code="52998224725"
    )
    service = UserService()
    data = UserUpdateData(
        identity_document=UserIdentityDocumentData(
            kind=UserIdentityDocumentType.BR_CPF,
            identity_code="52998224725",
        )
    )
    with pytest.raises(IdentityCodeAlreadyExistsError):
        await service.update_user(user, data)
