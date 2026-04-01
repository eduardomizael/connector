from connector.protocol.common import unwrap_message, wrap_command
from connector.types import CommandResult, Operation, PriceResult


def build_get_unit_price_command(nozzle: str, extended: bool = False) -> str:
    mode = "u" if extended else "U"
    return wrap_command(f"&T{nozzle}{mode}")


def build_set_unit_price_command(nozzle: str, price: int | str, level: int = 0) -> str:
    if level not in (0, 1):
        raise ValueError("level deve ser 0 ou 1 para alteracao de preco padrao")
    return wrap_command(f"&U{nozzle}{level}0{str(price).zfill(4)}")


def build_set_unit_price_extended_command(nozzle: str, price: int | str, level: int = 0) -> str:
    if level not in (0, 1, 2):
        raise ValueError("level deve ser 0, 1 ou 2 para alteracao de preco estendida")
    return wrap_command(f"&U{nozzle}{level}0{str(price).zfill(6)}")


def parse_unit_price_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> PriceResult:
    result = PriceResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    if normalized == "T?m":
        result.success = False
        result.error = normalized
        return result

    if len(normalized) == 14 and normalized.startswith("TU"):
        result.nozzle = normalized[2:4]
        result.price_credit = normalized[4:8]
        result.price_cash = normalized[8:12]
        return result

    if len(normalized) == 18 and normalized.startswith("TU"):
        result.nozzle = normalized[2:4]
        result.price_credit = normalized[4:8]
        result.price_cash = normalized[8:12]
        result.price_debit = normalized[12:16]
        return result

    result.success = False
    result.error = "Resposta de preco invalida"
    return result


def parse_set_unit_price_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> CommandResult:
    result = CommandResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    if len(normalized) == 3 and normalized.startswith("U"):
        return result

    if normalized in {"M?t", "M?b", "M?r", "M?m"}:
        result.success = False
        result.error = normalized
        return result

    result.success = False
    result.error = "Resposta de alteracao de preco invalida"
    return result


GET_UNIT_PRICE = Operation(build=build_get_unit_price_command, parse=parse_unit_price_response)
SET_UNIT_PRICE = Operation(build=build_set_unit_price_command, parse=parse_set_unit_price_response)
SET_UNIT_PRICE_EXTENDED = Operation(build=build_set_unit_price_extended_command, parse=parse_set_unit_price_response)
