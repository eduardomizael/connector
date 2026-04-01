from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from enum import StrEnum
from typing import Callable, Generic, TypeVar


class IdentifierKind(StrEnum):
    VEHICLE_TAG = "1"
    WASHER_TAG = "2"
    RESERVED = "3"
    CLIENT_LEVEL_1 = "4"
    CLIENT_LEVEL_2 = "5"
    CLIENT_LEVEL_3 = "6"
    EMPLOYEE_LEVEL_1 = "7"
    EMPLOYEE_LEVEL_2 = "8"
    EMPLOYEE_LEVEL_3 = "9"
    EMPLOYEE_LEVEL_4 = "A"
    EMPLOYEE_LEVEL_5 = "B"
    EMPLOYEE_LEVEL_6 = "C"
    MANAGER_LEVEL_1 = "D"
    MANAGER_LEVEL_2 = "E"
    FULL_CONTROL = "F"


class IdentifierPermission(StrEnum):
    RESERVED = "1"
    UNLOCK_PUMP = "2"
    RESPECT_SHIFT = "4"
    UNLOCK_PUMP_AND_RESPECT_SHIFT = "6"
    UNLOCK_WASHER = "8"
    UNLOCK_PUMP_AND_WASHER = "A"


@dataclass(slots=True)
class CommandResult:
    success: bool
    raw_request: str | None = None
    raw_response: str | None = None
    error: str | None = None


TResult = TypeVar("TResult", bound=CommandResult)


@dataclass(frozen=True, slots=True)
class Operation(Generic[TResult]):
    build: Callable[..., str]
    parse: Callable[..., TResult]


@dataclass(slots=True)
class ParsedRefuellingPaf1:
    raw_data: str
    serial_number: str
    total_price: Decimal
    volume: Decimal
    unit_price: Decimal
    comma_code: str
    refuelling_time: int
    nozzle_id: str
    date_time: datetime
    refuelling_index: int
    pumping_final: Decimal
    pumping_initial: Decimal
    nozzle_number: str
    fuel_code: str
    tank_id: str
    tank_volume: Decimal
    employee_identifier: str
    client_identifier: str
    memory_integrity: str
    checksum: str
    gathered_at: datetime


@dataclass(slots=True)
class RefuellingPaf1Result(CommandResult):
    has_refuelling: bool = False
    refuelling_raw: str | None = None
    refuelling: ParsedRefuellingPaf1 | None = None


@dataclass(slots=True)
class ClockResult(CommandResult):
    clock: datetime | None = None


@dataclass(slots=True)
class PriceResult(CommandResult):
    nozzle: str | None = None
    price_cash: str | None = None
    price_credit: str | None = None
    price_debit: str | None = None


@dataclass(slots=True)
class IdentifierResult(CommandResult):
    position: str | None = None
    total: str | None = None
    tag: str | None = None
    shifta_init: str | None = None
    shifta_end: str | None = None
    shiftb_init: str | None = None
    shiftb_end: str | None = None
    control: str | None = None


@dataclass(slots=True)
class IdentifierDeletionResult(CommandResult):
    deleted_position: str | None = None
    requested_position: str | None = None
    tag: str | None = None
    shifta_init: str | None = None
    shifta_end: str | None = None
    shiftb_init: str | None = None
    shiftb_end: str | None = None
    control: str | None = None


@dataclass(slots=True)
class BlacklistResult(CommandResult):
    nozzle: str | None = None


@dataclass(slots=True)
class BatchCommandResult:
    success: bool
    total: int
    succeeded: int
    failed: int
    results: dict[str, list[CommandResult]]


@dataclass(slots=True)
class BatchPriceResult:
    success: bool
    total: int
    succeeded: int
    failed: int
    results: dict[str, PriceResult]


@dataclass(slots=True)
class BatchIdentifierResult:
    success: bool
    total: int
    succeeded: int
    failed: int
    results: dict[str, IdentifierResult]


@dataclass(frozen=True, slots=True)
class NozzleLocation:
    channel: int
    position: int
    address: int
    code: str
