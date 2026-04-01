from datetime import datetime

from connector.protocol.common import unwrap_message, wrap_command
from connector.types import ClockResult, Operation


def _parse_clock_payload(normalized: str, prefix: str) -> datetime:
    if len(normalized) != 19 or not normalized.startswith(prefix):
        raise ValueError("Resposta de relogio invalida")

    year = 2000 + int(normalized[3:5])
    month = int(normalized[5:7])
    day = int(normalized[7:9])
    hour = int(normalized[11:13])
    minute = int(normalized[13:15])
    second = int(normalized[15:17])
    return datetime(year, month, day, hour, minute, second)


def build_get_clock_command() -> str:
    return wrap_command("&KR1F4", calc_checksum=False)


def build_set_clock_command(date_time: datetime | None = None) -> str:
    date_time = date_time or datetime.now()
    date = date_time.strftime("%y%m%d")
    weekday = f"0{int(date_time.strftime('%w')) + 1}"
    current_time = date_time.strftime("%H%M%S")
    return wrap_command(f"&KW1{date}{weekday}{current_time}")


def parse_get_clock_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> ClockResult:
    result = ClockResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    try:
        result.clock = _parse_clock_payload(normalized, "KR1")
    except ValueError:
        result.success = False
        result.error = "Resposta de relogio invalida"

    return result


def parse_set_clock_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> ClockResult:
    result = ClockResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    if not success:
        return result

    response_payload = unwrap_message(raw_response)
    try:
        result.clock = _parse_clock_payload(response_payload, "KW1")
    except ValueError:
        result.success = False
        result.error = "Resposta de ajuste de relogio invalida"
        return result

    request_payload = unwrap_message(raw_request)
    if not request_payload.startswith("&KW1"):
        result.success = False
        result.error = "Comando de ajuste de relogio invalido"
        return result

    if not response_payload.startswith("KW1"):
        result.success = False
        result.error = "Resposta de ajuste de relogio invalida"
        return result

    request_body = request_payload[1:-2]
    response_body = response_payload[:-2]
    if request_body != response_body:
        result.success = False
        result.error = "Automacao nao confirmou o ajuste do relogio"

    return result


GET_CLOCK = Operation(build=build_get_clock_command, parse=parse_get_clock_response)
SET_CLOCK = Operation(build=build_set_clock_command, parse=parse_set_clock_response)
