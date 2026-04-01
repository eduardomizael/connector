from connector.client import AutomationClient
from connector.types import PriceResult


def _has_existing_price(result: PriceResult) -> bool:
    price_values = [result.price_cash, result.price_credit, result.price_debit]
    return any(value not in {None, "", "0000", "000000"} for value in price_values)


def get_existing_unit_prices(
    client: AutomationClient,
    *,
    extended: bool = False,
    max_channels: int = 12,
    sleep_between: float = 0.05,
    stop_on_error: bool = False,
) -> list[dict[str, str | None]]:
    batch = client.get_all_unit_prices(
        extended=extended,
        max_channels=max_channels,
        sleep_between=sleep_between,
        stop_on_error=stop_on_error,
    )

    return [
        {
            "nozzle": nozzle,
            "credit": result.price_credit,
            "debit": result.price_debit,
            "cash": result.price_cash,
        }
        for nozzle, result in batch.results.items()
        if result.success and _has_existing_price(result)
    ]
