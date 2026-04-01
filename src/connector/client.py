from datetime import datetime
import time
from typing import TypeVar

from connector.protocol import (
    ADVANCE_SALE_POINTER,
    BLACKLIST_IDENTIFIER,
    CLEAR_IDENTIFIERS,
    DELETE_IDENTIFIER,
    GET_CLOCK,
    GET_IDENTIFIER,
    GET_REFUELLING_PAF1,
    GET_UNIT_PRICE,
    GET_STATUS,
    SET_CLOCK,
    SET_IDENTIFIER,
    SET_UNIT_PRICE,
    SET_UNIT_PRICE_EXTENDED,
    list_nozzle_codes,
)
from connector.transport import TcpTransport
from connector.types import BatchCommandResult, BatchIdentifierResult, BatchPriceResult, BlacklistResult, ClockResult, CommandResult, IdentifierDeletionResult, IdentifierResult, Operation, PriceResult, RefuellingPaf1Result

TResult = TypeVar("TResult", bound=CommandResult)


class AutomationClient:
    def __init__(self, transport: TcpTransport):
        self.transport = transport

    def __str__(self) -> str:
        status = "connected" if self.is_connected() else "closed"
        return f"AutomationClient({self.transport.host}:{self.transport.port}, {status})"

    def __repr__(self) -> str:
        return str(self)

    def is_connected(self) -> bool:
        return self.transport.is_connected()

    def connect(self) -> None:
        self.transport.connect()

    def reconnect(self) -> None:
        self.transport.reconnect()

    def close(self) -> None:
        self.transport.close()

    def execute(self, operation: Operation[TResult], *args, **kwargs) -> TResult:
        request = operation.build(*args, **kwargs)
        try:
            response = self.transport.send_receive(request)
        except Exception as exc:
            return operation.parse(request, None, success=False, error=str(exc))
        return operation.parse(request, response, success=True)

    def get_status(self) -> CommandResult:
        return self.execute(GET_STATUS)

    def get_refuelling_paf1(self) -> RefuellingPaf1Result:
        return self.execute(GET_REFUELLING_PAF1)

    def advance_sale_pointer(self) -> CommandResult:
        return self.execute(ADVANCE_SALE_POINTER)

    def get_clock(self) -> ClockResult:
        return self.execute(GET_CLOCK)

    def set_clock(self, date_time: datetime | None = None) -> ClockResult:
        return self.execute(SET_CLOCK, date_time)

    def get_unit_price(self, nozzle: str, extended: bool = False) -> PriceResult:
        return self.execute(GET_UNIT_PRICE, nozzle, extended=extended)

    def get_unit_prices(
        self,
        nozzles: list[str] | tuple[str, ...] | None = None,
        extended: bool = False,
        sleep_between: float = 0.05,
        stop_on_error: bool = False,
        max_channels: int = 12,
    ) -> BatchPriceResult:
        nozzles = list(nozzles) if nozzles is not None else list_nozzle_codes(max_channels=max_channels)
        results: dict[str, PriceResult] = {}
        succeeded = 0
        failed = 0

        for nozzle in nozzles:
            result = self.get_unit_price(nozzle, extended=extended)
            results[nozzle] = result

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchPriceResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

            if sleep_between > 0:
                time.sleep(sleep_between)

        total = succeeded + failed
        return BatchPriceResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def get_all_unit_prices(
        self,
        extended: bool = False,
        sleep_between: float = 0.05,
        stop_on_error: bool = False,
        max_channels: int = 12,
    ) -> BatchPriceResult:
        return self.get_unit_prices(
            nozzles=None,
            extended=extended,
            sleep_between=sleep_between,
            stop_on_error=stop_on_error,
            max_channels=max_channels,
        )

    def set_unit_price(self, nozzle: str, price: int | str, level: int = 0) -> CommandResult:
        return self.execute(SET_UNIT_PRICE, nozzle, price, level)

    def set_unit_price_extended(self, nozzle: str, price: int | str, level: int = 0) -> CommandResult:
        return self.execute(SET_UNIT_PRICE_EXTENDED, nozzle, price, level)

    def set_identifier(
        self,
        tag: str,
        control: str,
        shifta_init: str = "0000",
        shifta_end: str = "0000",
        shiftb_init: str = "0000",
        shiftb_end: str = "0000",
    ) -> IdentifierResult:
        return self.execute(
            SET_IDENTIFIER,
            tag,
            control,
            shifta_init=shifta_init,
            shifta_end=shifta_end,
            shiftb_init=shiftb_init,
            shiftb_end=shiftb_end,
        )

    def delete_identifier(
        self,
        tag: str,
        control: str,
        position: int | str,
    ) -> IdentifierDeletionResult:
        return self.execute(
            DELETE_IDENTIFIER,
            tag,
            control,
            position,
        )

    def clear_identifiers(self) -> CommandResult:
        return self.execute(CLEAR_IDENTIFIERS)

    def get_identifier(self, position: int | str) -> IdentifierResult:
        return self.execute(GET_IDENTIFIER, position)

    def get_identifiers(
        self,
        start: int = 0,
        count: int | None = None,
        sleep_between: float = 0.05,
        stop_on_error: bool = False,
    ) -> BatchIdentifierResult:
        results: dict[str, IdentifierResult] = {}
        succeeded = 0
        failed = 0

        first_result = self.get_identifier(start)
        position_key = str(start).zfill(6)
        results[position_key] = first_result

        if first_result.success:
            succeeded += 1
        else:
            failed += 1
            total = succeeded + failed
            return BatchIdentifierResult(
                success=False,
                total=total,
                succeeded=succeeded,
                failed=failed,
                results=results,
            )

        total_identifiers = int(first_result.total or "0")
        if count is None:
            if start == 0:
                positions = range(1, total_identifiers + 1)
            else:
                positions = range(start + 1, total_identifiers + 1)
        else:
            end = start + count
            positions = range(start + 1, end)

        for position in positions:
            if sleep_between > 0:
                time.sleep(sleep_between)

            result = self.get_identifier(position)
            position_key = str(position).zfill(6)
            results[position_key] = result

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchIdentifierResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

        total = succeeded + failed
        return BatchIdentifierResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def blacklist_identifier(self, tag: str) -> BlacklistResult:
        return self.execute(BLACKLIST_IDENTIFIER, tag, mode="b")

    def blacklist_identifiers(
        self,
        tags: list[str] | tuple[str, ...],
        sleep_between: float = 1.0,
        stop_on_error: bool = False,
    ) -> BatchCommandResult:
        results: dict[str, list[CommandResult]] = {}
        succeeded = 0
        failed = 0

        for tag in tags:
            result = self.blacklist_identifier(tag)
            results[tag] = [result]

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchCommandResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

            if sleep_between > 0:
                time.sleep(sleep_between)

        total = succeeded + failed
        return BatchCommandResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def unblacklist_identifier(self, tag: str) -> BlacklistResult:
        return self.execute(BLACKLIST_IDENTIFIER, tag, mode="l")

    def unblacklist_identifiers(
        self,
        tags: list[str] | tuple[str, ...],
        sleep_between: float = 1.0,
        stop_on_error: bool = False,
    ) -> BatchCommandResult:
        results: dict[str, list[CommandResult]] = {}
        succeeded = 0
        failed = 0

        for tag in tags:
            result = self.unblacklist_identifier(tag)
            results[tag] = [result]

            if result.success:
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    total = succeeded + failed
                    return BatchCommandResult(
                        success=False,
                        total=total,
                        succeeded=succeeded,
                        failed=failed,
                        results=results,
                    )

            if sleep_between > 0:
                time.sleep(sleep_between)

        total = succeeded + failed
        return BatchCommandResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )

    def clear_blacklist(self) -> BlacklistResult:
        return self.execute(BLACKLIST_IDENTIFIER, None, mode="c")

    @staticmethod
    def _normalize_price_levels(levels: list[int | str | None] | tuple[int | str | None, ...]) -> dict[int, int | str]:
        normalized: dict[int, int | str] = {}
        for index, value in enumerate(levels):
            if value is None:
                continue
            normalized[index] = value
        return normalized

    def set_unit_prices(
        self,
        prices_by_nozzle: dict[str, list[int | str | None] | tuple[int | str | None, ...]],
        sleep_between: float = 1.0,
        stop_on_error: bool = False,
    ) -> BatchCommandResult:
        results: dict[str, list[CommandResult]] = {}
        succeeded = 0
        failed = 0

        for nozzle, levels in prices_by_nozzle.items():
            if not isinstance(levels, (list, tuple)):
                raise ValueError("Os niveis de preco devem ser informados como lista ou tupla")

            normalized_levels = self._normalize_price_levels(levels)
            nozzle_results: list[CommandResult] = []

            for level, value in normalized_levels.items():
                if level in (0, 1):
                    result = self.set_unit_price(nozzle, value, level=level)
                elif level == 2:
                    result = self.set_unit_price_extended(nozzle, value, level=level)
                else:
                    raise ValueError("Somente os niveis 0, 1 e 2 sao suportados")

                nozzle_results.append(result)
                if result.success:
                    succeeded += 1
                else:
                    failed += 1
                    if stop_on_error:
                        results[nozzle] = nozzle_results
                        total = succeeded + failed
                        return BatchCommandResult(
                            success=False,
                            total=total,
                            succeeded=succeeded,
                            failed=failed,
                            results=results,
                        )

                if sleep_between > 0:
                    time.sleep(sleep_between)

            results[nozzle] = nozzle_results

        total = succeeded + failed
        return BatchCommandResult(
            success=failed == 0,
            total=total,
            succeeded=succeeded,
            failed=failed,
            results=results,
        )


def build_tcp_client(host: str, port: int, timeout: float = 2.0) -> AutomationClient:
    return AutomationClient(TcpTransport(host, port, timeout=timeout))
