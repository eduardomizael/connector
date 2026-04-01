from connector.types import CommandResult, NozzleLocation


def checksum(message: str) -> str:
    total = 0
    for char in message:
        total += ord(char)
    return hex(total)[-2:].upper()


def unwrap_message(raw_message: str) -> str:
    return (raw_message or "").strip().strip("(").strip(")")


def wrap_command(payload: str, calc_checksum: bool = True) -> str:
    payload = unwrap_message(payload)
    if calc_checksum:
        payload = f"{payload}{checksum(payload)}"
    return f"({payload})"


def build_nozzle_code(channel: int, position: int, address: int) -> str:
    if channel not in range(1, 13):
        raise ValueError("channel deve ser um valor entre 1 e 12")
    if position not in range(0, 4):
        raise ValueError("position deve ser um valor entre 0 e 3")
    if address not in range(1, 5):
        raise ValueError("address deve ser um valor entre 1 e 4")

    code = 0x04 + ((channel - 1) * 0x04) + (position * 0x40) + (address - 1)
    return f"{code:02X}"


def list_nozzle_codes(max_channels: int = 12) -> list[str]:
    if max_channels not in range(1, 13):
        raise ValueError("max_channels deve ser um valor entre 1 e 12")

    return [
        build_nozzle_code(channel, position, address)
        for channel in range(1, max_channels + 1)
        for position in range(0, 4)
        for address in range(1, 5)
    ]


def parse_nozzle_code(code: str) -> NozzleLocation:
    normalized = str(code).strip().upper()
    if len(normalized) != 2:
        raise ValueError("code deve ter exatamente 2 caracteres hexadecimais")

    try:
        value = int(normalized, 16)
    except ValueError as exc:
        raise ValueError("code deve ser um valor hexadecimal valido") from exc

    position = value // 0x40
    low_bits = value % 0x40
    if position not in range(0, 4) or low_bits < 0x04:
        raise ValueError("code nao corresponde a um codigo de bico valido")

    offset = low_bits - 0x04
    channel, address_offset = divmod(offset, 0x04)
    channel += 1
    address = address_offset + 1

    if channel not in range(1, 13) or address not in range(1, 5):
        raise ValueError("code nao corresponde a um codigo de bico valido")

    expected_code = build_nozzle_code(channel, position, address)
    if expected_code != normalized:
        raise ValueError("code nao corresponde a um codigo de bico valido")

    return NozzleLocation(
        channel=channel,
        position=position,
        address=address,
        code=normalized,
    )


def parse_basic_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> CommandResult:
    return CommandResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
