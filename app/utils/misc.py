import random
import string
import uuid
from collections.abc import Callable

COUPON_CODE_CHARS = string.ascii_uppercase + string.digits


def generate_unique_string() -> str:
    return str(uuid.uuid4())


def generate_friendly_coupon_code() -> str:
    def segment() -> str:
        return "".join(random.choices(COUPON_CODE_CHARS, k=3))

    return f"{segment()}-{segment()}-{segment()}"


def generate_unique_friendly_coupon_code(exists: Callable[[str], bool]) -> str:
    code = generate_friendly_coupon_code()
    while exists(code):
        code = generate_friendly_coupon_code()

    return code
