import structlog
from django.utils import timezone

from users.exceptions import IdentityCodeAlreadyExistsError, UserAlreadyExistsError
from users.models import User
from users.models.user_address import UserAddress
from users.models.user_agreement import UserAgreement
from users.models.user_identity_document import UserIdentityDocument, UserIdentityDocumentType
from users.schemas import (
    UserAddressData,
    UserAgreementData,
    UserAgreementResponse,
    UserCreateData,
    UserIdentityDocumentData,
    UserUpdateData,
)

logger = structlog.get_logger(__name__)


class UserService:
    @staticmethod
    async def get_user_by_id(user_id: int) -> User | None:
        try:
            return await User.objects.aget(id=user_id)
        except User.DoesNotExist:
            return None

    @staticmethod
    async def get_user_by_email(email: str) -> User | None:
        try:
            return await User.objects.aget(email=email)
        except User.DoesNotExist:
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
