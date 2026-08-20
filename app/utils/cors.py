from collections.abc import Iterator, Sequence
from typing import overload


class ConstanceAllowedOrigins(Sequence[str]):
    def _origins(self) -> list[str]:
        from constance import config as constance_config

        raw = constance_config.CORS_ALLOWED_ORIGINS or ""

        return [origin.rstrip("/") for line in raw.splitlines() if (origin := line.strip())]

    @overload
    def __getitem__(self, index: int) -> str: ...

    @overload
    def __getitem__(self, index: slice) -> list[str]: ...

    def __getitem__(self, index: int | slice) -> str | list[str]:
        return self._origins()[index]

    def __len__(self) -> int:
        return len(self._origins())

    def __iter__(self) -> Iterator[str]:
        return iter(self._origins())

    def __contains__(self, value: object) -> bool:
        return value in self._origins()

    def __repr__(self) -> str:
        return repr(self._origins())
