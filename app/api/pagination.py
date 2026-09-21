from typing import Final

from ninja import Field, Schema

DEFAULT_LIMIT: Final[int] = 20
MAX_LIMIT: Final[int] = 100


class PageQuery(Schema):
    page: int = Field(1, ge=1, description="One-based page number.")
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description="Rows per page.")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit
