import structlog
from asgiref.sync import sync_to_async
from django.contrib.auth.tokens import default_token_generator
from django.utils import timezone

from partners.models import Partner
from users.exceptions import IdentityCodeAlreadyExistsError, UserAlreadyExistsError
from users.models import User
from users.models.user_address import UserAddress
from users.models.user_agreement import UserAgreement
from users.models.user_credential import PhoneNumberUserCredential, UserCredential
from users.models.user_identity_document import UserIdentityDocument, UserIdentityDocumentType
from users.schemas import (
    AddressResponse,
    AgreementResponse,
    CredentialResponse,
    UserAddressData,
    UserAgreementData,
    UserAgreementResponse,
    UserCreateData,
    UserIdentityDocumentData,
    UserResponse,
    UserUpdateData,
)
from utils.exceptions import InvalidCredentials

logger = structlog.get_logger(__name__)


class UserService:
    @staticmethod
    async def get_user_by_id(user_id: int) -> User | None:
        try:
            return await User.objects.aget(id=user_id)
        except User.DoesNotExist:
            return None

    @staticmethod
    async def get_user_by_email(email: str | None) -> User | None:
        """A blank email resolves to nobody, because Django would otherwise match every anonymous user."""
        if not email:
            return None

        try:
            return await User.objects.aget(email=email)
        except User.DoesNotExist, User.MultipleObjectsReturned:
            return None

    @staticmethod
    async def get_user_address(user: User) -> UserAddress | None:
        try:
            return await UserAddress.objects.aget(user=user)
        except UserAddress.DoesNotExist:
            return None

    @staticmethod
    async def get_user_identity_document(user: User, kind: UserIdentityDocumentType) -> UserIdentityDocument | None:
        try:
            return await UserIdentityDocument.objects.aget(user=user, kind=kind)
        except UserIdentityDocument.DoesNotExist:
            return None

    @staticmethod
    async def update_last_login(user: User) -> None:
        await User.objects.filter(pk=user.pk).aupdate(last_login=timezone.now())

    @staticmethod
    async def get_last_agreements(user: User) -> list[UserAgreementResponse]:
        agreements = UserAgreement.objects.filter(user=user).order_by("kind", "-agreed_at").distinct("kind")

        return [
            UserAgreementResponse(kind=agreement.kind, version=agreement.version, agreed_at=agreement.agreed_at)
            async for agreement in agreements
        ]

    @staticmethod
    async def create_user(request_data: UserCreateData) -> User:
        if await UserService.get_user_by_email(request_data.email):
            raise UserAlreadyExistsError()

        logger.info("Creating user", email=request_data.email)

        return await User.objects.acreate_user(**request_data.model_dump(exclude_none=True))

    @staticmethod
    async def create_anonymous_user() -> User:
        """A user with no email and no usable password, which is what User.is_anonymous keys off."""
        return await User.objects.acreate_user()

    @staticmethod
    async def create_phone_user(msisdn: str, carrier_id: int | None = None, partner: Partner | None = None) -> User:
        """Get or create the account a phone identifier belongs to, resolving across spellings."""
        if credential := await PhoneNumberUserCredential.afind_by_msisdn(msisdn):
            return await sync_to_async(lambda: credential.user)()

        user = await User.objects.acreate_user()
        await sync_to_async(PhoneNumberUserCredential.objects.create)(
            user=user, msisdn=msisdn, carrier_id=carrier_id, partner=partner
        )

        return user

    @staticmethod
    async def delete_user(user: User) -> None:
        """Deactivate rather than delete, so subscription and billing history survive."""
        user.is_active = False
        await user.asave(update_fields=["is_active", "updated_at"])

    @staticmethod
    async def change_password(user: User, old_password: str, new_password: str) -> None:
        if not user.check_password(old_password):
            raise InvalidCredentials()

        await sync_to_async(user.set_password)(new_password)
        await user.asave(update_fields=["password", "updated_at"])

    @staticmethod
    async def change_email(user: User, email: str) -> User:
        if (existing := await UserService.get_user_by_email(email)) and existing.pk != user.pk:
            raise UserAlreadyExistsError()

        user.email = email
        await user.asave(update_fields=["email", "updated_at"])

        return user

    @staticmethod
    async def attach_email_password(user: User, email: str, password: str) -> User:
        """Give a phone-only account an email credential, which also makes it no longer anonymous."""
        if (existing := await UserService.get_user_by_email(email)) and existing.pk != user.pk:
            raise UserAlreadyExistsError()

        user.email = email
        await sync_to_async(user.set_password)(password)
        await user.asave(update_fields=["email", "password", "updated_at"])

        return user

    @staticmethod
    async def set_password(user: User, new_password: str) -> None:
        await sync_to_async(user.set_password)(new_password)
        await user.asave(update_fields=["password", "updated_at"])

    async def update_user(self, user: User, data: UserUpdateData) -> User:
        if data.first_name is not None:
            user.first_name = data.first_name
        if data.last_name is not None:
            user.last_name = data.last_name

        if data.agreements:
            await self._update_agreements(user, data.agreements)
        if data.address:
            await self._update_address(user, data.address)
        if data.identity_document:
            await self._update_identity_document(user, data.identity_document)

        await user.asave()

        return user

    async def _update_agreements(self, user: User, agreements: list[UserAgreementData]) -> None:
        processed_kinds = set()

        for agreement in agreements:
            kind = agreement.kind
            if kind in processed_kinds:
                continue

            version = agreement.version
            exists = await UserAgreement.objects.filter(user=user, kind=kind, version=agreement.version).aexists()
            if not exists:
                await UserAgreement.objects.acreate(user=user, kind=kind, version=version)
                processed_kinds.add(kind)

    async def _update_address(self, user: User, address: UserAddressData) -> None:
        if user_address := await UserService.get_user_address(user):
            user_address.country = address.country
            user_address.state = address.state or ""
            user_address.city = address.city
            user_address.street = address.street
            user_address.number = address.number or ""
            user_address.neighbourhood = address.neighbourhood or ""
            user_address.zip_code = address.zip_code

            await user_address.asave()
        else:
            await UserAddress.objects.acreate(
                user=user,
                country=address.country,
                state=address.state or "",
                city=address.city,
                street=address.street,
                number=address.number or "",
                neighbourhood=address.neighbourhood or "",
                zip_code=address.zip_code,
            )

    async def _update_identity_document(self, user: User, identity_document: UserIdentityDocumentData) -> None:
        new_identity_code = identity_document.identity_code
        new_kind = identity_document.kind

        if user_identity_doc := await UserService.get_user_identity_document(user, new_kind):
            if (
                user_identity_doc.identity_code != new_identity_code
                and await UserIdentityDocument.does_identity_code_exist(new_identity_code)
            ):
                raise IdentityCodeAlreadyExistsError()

            user_identity_doc.identity_code = new_identity_code

            await user_identity_doc.asave()
        else:
            if await UserIdentityDocument.does_identity_code_exist(new_identity_code):
                raise IdentityCodeAlreadyExistsError()

            await UserIdentityDocument.objects.acreate(user=user, kind=new_kind, identity_code=new_identity_code)

    @staticmethod
    async def get_user_credentials(user: User) -> list[CredentialResponse]:
        """Every sign-in method attached to the account, assembled from what actually exists."""
        credentials: list[CredentialResponse] = []
        if user.email and user.has_usable_password():
            credentials.append(CredentialResponse(kind="email_password", identifier=user.email))

        async for credential in UserCredential.objects.filter(user=user):
            credentials.append(CredentialResponse(kind=credential.kind, identifier=credential.value))

        return credentials

    @staticmethod
    async def build_user_response(user: User) -> UserResponse:
        address = await UserService.get_user_address(user)

        return UserResponse(
            id=user.id,
            email=user.email or None,
            first_name=user.first_name,
            last_name=user.last_name,
            is_active=user.is_active,
            is_anonymous=await sync_to_async(lambda: user.is_anonymous)(),
            date_joined=user.date_joined,
            last_login=user.last_login,
            credentials=await UserService.get_user_credentials(user),
            address=AddressResponse(
                country=str(address.country),
                state=address.state,
                city=address.city,
                street=address.street,
                number=address.number,
                neighbourhood=address.neighbourhood,
                zip_code=address.zip_code,
            )
            if address
            else None,
            agreements=[
                AgreementResponse(kind=str(agreement.kind), version=agreement.version, agreed_at=agreement.agreed_at)
                for agreement in await UserService.get_last_agreements(user)
            ],
        )

    @staticmethod
    async def get_phone_credential(user: User) -> PhoneNumberUserCredential | None:
        try:
            return await PhoneNumberUserCredential.objects.aget(user=user)
        except PhoneNumberUserCredential.DoesNotExist:
            return None

    @staticmethod
    async def make_password_reset_token(user: User) -> str:
        """Self-invalidating token: changing the password or last_login makes it unusable."""
        return await sync_to_async(default_token_generator.make_token)(user)

    @staticmethod
    async def reset_password(email: str, token: str, new_password: str) -> None:
        user = await UserService.get_user_by_email(email)
        if user is None or not await sync_to_async(default_token_generator.check_token)(user, token):
            raise InvalidCredentials()

        await UserService.set_password(user, new_password)
