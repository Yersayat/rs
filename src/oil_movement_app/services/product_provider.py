from __future__ import annotations

from typing import Protocol


class ProductProvider(Protocol):
    def product_for_tank(self, tank_name: str) -> str:
        """Return current product for the selected tank."""


class StubProductProvider:
    def product_for_tank(self, tank_name: str) -> str:
        return "Гудрон"
