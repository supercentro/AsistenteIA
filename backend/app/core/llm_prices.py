"""Configured model prices (`LLM_USAGE_PRICES`), shared by the report and the API settings."""

import json
import math
from dataclasses import dataclass

_PRICE_ERROR = (
    'LLM_USAGE_PRICES must be JSON: {"model": {"input_per_million": 0.1, '
    '"output_per_million": 0.4}} with numbers of zero or more'
)


@dataclass(frozen=True)
class Price:
    input_per_million: float
    output_per_million: float


def parse_prices(raw: str | None) -> dict[str, Price]:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        prices = {}
        for model, entry in data.items():
            values = (entry["input_per_million"], entry["output_per_million"])
            if any(
                isinstance(v, bool)
                or not isinstance(v, int | float)
                or v < 0
                or not math.isfinite(v)
                for v in values
            ):
                raise ValueError(_PRICE_ERROR)
            prices[str(model)] = Price(float(values[0]), float(values[1]))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        raise ValueError(_PRICE_ERROR) from None
    return prices
