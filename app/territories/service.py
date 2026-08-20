from territories.models import Region


class TerritoryService:
    @staticmethod
    async def get_region(code: str) -> Region | None:
        try:
            return await Region.objects.aget(code=code)
        except Region.DoesNotExist:
            return None

    @staticmethod
    async def get_regions_for_country(country: str) -> list[Region]:
        return [region async for region in Region.objects.filter(countries__contains=country)]

    @staticmethod
    async def does_region_have_country(country: str) -> bool:
        return await Region.objects.filter(countries__contains=country).aexists()

    @staticmethod
    async def get_countries_in_region(region_code: str) -> list[str]:
        if region := await TerritoryService.get_region(region_code):
            return sorted([country.code for country in region.countries])

        return []
