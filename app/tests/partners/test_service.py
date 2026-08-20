import pytest

from partners.models import Partner, PartnerCode
from partners.service import PartnerService


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_partner_by_code_str(partner: Partner) -> None:
    result = await PartnerService.get_partner_by_code(partner.code)
    assert result is not None
    assert result.code == partner.code


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_partner_by_code_enum(partner_internal: Partner) -> None:
    result = await PartnerService.get_partner_by_code(PartnerCode.INTERNAL)
    assert result is not None
    assert result.code == PartnerCode.INTERNAL


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_partner_by_code_not_found() -> None:
    result = await PartnerService.get_partner_by_code("nonexistent")
    assert result is None
