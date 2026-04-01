from datetime import datetime
from decimal import Decimal

from connector.protocol.common import parse_basic_response, unwrap_message, wrap_command
from connector.types import Operation, ParsedRefuellingPaf1, RefuellingPaf1Result


def build_get_refuelling_paf1_command() -> str:
    return wrap_command("&A299", calc_checksum=False)


def build_advance_sale_pointer_command() -> str:
    return wrap_command("&I", calc_checksum=False)


def _insert_decimal(raw_value: str, decimal_places: int) -> Decimal:
    if decimal_places <= 0:
        return Decimal(raw_value)

    normalized = raw_value.zfill(decimal_places + 1)
    return Decimal(f"{normalized[:-decimal_places]}.{normalized[-decimal_places:]}")


def _parse_refuelling_paf1(raw_response: str) -> ParsedRefuellingPaf1:
    normalized = unwrap_message(raw_response)
    if len(normalized) != 121:
        raise ValueError("Resposta PAF1 com tamanho invalido")

    if not normalized.startswith("a2"):
        raise ValueError("Resposta PAF1 sem cabecalho a2")

    serial_number = normalized[3:11]
    total_price_raw = normalized[11:17]
    volume_raw = normalized[17:23]
    unit_price_raw = normalized[23:27]
    comma_code = normalized[27:29]
    refuelling_time_raw = normalized[29:33]
    nozzle_id = normalized[33:35]
    day = normalized[35:37]
    hour = normalized[37:39]
    minute = normalized[39:41]
    month = normalized[41:43]
    year = normalized[43:45]
    refuelling_index_raw = normalized[45:51]
    pumping_final_raw = normalized[51:61]
    pumping_initial_raw = normalized[61:71]
    nozzle_number = normalized[71:73]
    fuel_code = normalized[73:75]
    tank_id = normalized[75:77]
    tank_volume_raw = normalized[77:85]
    employee_identifier = normalized[85:101]
    client_identifier = normalized[101:117]
    memory_integrity = normalized[117:119]
    checksum = normalized[119:121]

    comma_bits = bin(int(comma_code, 16))[2:].zfill(8)
    total_decimal_places = int(comma_bits[4:6], 2)
    volume_decimal_places = int(comma_bits[2:4], 2)
    unit_decimal_places = int(comma_bits[0:2], 2)

    date_time = datetime(
        year=2000 + int(year),
        month=int(month),
        day=int(day),
        hour=int(hour),
        minute=int(minute),
        second=0,
    )
    gathered_at = datetime.now()

    try:
        tank_volume = _insert_decimal(tank_volume_raw, 2)
    except Exception:
        tank_volume = Decimal("0")

    return ParsedRefuellingPaf1(
        raw_data=raw_response,
        serial_number=serial_number,
        total_price=_insert_decimal(total_price_raw, total_decimal_places),
        volume=_insert_decimal(volume_raw, volume_decimal_places),
        unit_price=_insert_decimal(unit_price_raw, unit_decimal_places),
        comma_code=comma_code,
        refuelling_time=int(refuelling_time_raw, 16),
        nozzle_id=nozzle_id,
        date_time=date_time,
        refuelling_index=int(refuelling_index_raw),
        pumping_final=_insert_decimal(pumping_final_raw, 2),
        pumping_initial=_insert_decimal(pumping_initial_raw, 2),
        nozzle_number=nozzle_number,
        fuel_code=fuel_code,
        tank_id=tank_id,
        tank_volume=tank_volume,
        employee_identifier=employee_identifier,
        client_identifier=client_identifier,
        memory_integrity=memory_integrity,
        checksum=checksum,
        gathered_at=gathered_at,
    )


def parse_get_refuelling_paf1_response(
    raw_request: str,
    raw_response: str | None,
    success: bool,
    error: str | None = None,
) -> RefuellingPaf1Result:
    normalized = unwrap_message(raw_response)
    has_refuelling = success and normalized not in {"", "0"}
    result = RefuellingPaf1Result(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
        has_refuelling=has_refuelling,
        refuelling_raw=raw_response if has_refuelling else None,
    )
    if not has_refuelling:
        return result

    try:
        result.refuelling = _parse_refuelling_paf1(raw_response or "")
    except ValueError as exc:
        result.success = False
        result.error = str(exc)

    return result


GET_REFUELLING_PAF1 = Operation(build=build_get_refuelling_paf1_command, parse=parse_get_refuelling_paf1_response)
ADVANCE_SALE_POINTER = Operation(build=build_advance_sale_pointer_command, parse=parse_basic_response)
