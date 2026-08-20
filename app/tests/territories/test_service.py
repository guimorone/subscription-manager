import pytest

from territories.models import Region
from territories.service import TerritoryService


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_region_found(region: Region) -> None:
    result = await TerritoryService.get_region(region.code)
    assert result is not None
    assert result.code == region.code


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_region_not_found() -> None:
    result = await TerritoryService.get_region("XX")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_regions_for_country(region: Region) -> None:
    result = await TerritoryService.get_regions_for_country("BR")
    assert len(result) >= 1
    assert any(r.code == region.code for r in result)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_does_region_have_country_true(region: Region) -> None:
    result = await TerritoryService.does_region_have_country("BR")
    assert result is True


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_does_region_have_country_false(region: Region) -> None:
    result = await TerritoryService.does_region_have_country("US")
    assert result is False


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_countries_in_region(region: Region) -> None:
    result = await TerritoryService.get_countries_in_region(region.code)
    assert "BR" in result


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_countries_in_region_invalid_returns_empty() -> None:
    result = await TerritoryService.get_countries_in_region("XX")
    assert result == []
