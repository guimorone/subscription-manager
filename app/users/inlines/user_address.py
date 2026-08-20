from users.models.user_address import UserAddress
from utils.inlines import BaseStackedInline


class UserAddressInline(BaseStackedInline):
    model = UserAddress
    fields = (
        "country",
        "state",
        "city",
        "street",
        "number",
        "neighbourhood",
        "zip_code",
    )
    max_num = 1
