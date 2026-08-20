from partners.models.partner import Partner, PartnerCode


class PartnerService:
    @staticmethod
    async def get_partner_by_code(code: PartnerCode | str) -> Partner | None:
        try:
            return await Partner.objects.aget(code=code)
        except Partner.DoesNotExist:
            return None
