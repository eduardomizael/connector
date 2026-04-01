from connector.protocol.common import parse_basic_response, unwrap_message, wrap_command
from connector.types import (
    BlacklistResult,
    IdentifierDeletionResult,
    IdentifierKind,
    IdentifierPermission,
    IdentifierResult,
    Operation,
)


def build_set_identifier_command(
    tag: str,
    control: str,
    shifta_init: str = "0000",
    shifta_end: str = "0000",
    shiftb_init: str = "0000",
    shiftb_end: str = "0000",
) -> str:
    tag = str(tag).upper().zfill(16)
    control = str(control).upper().zfill(2)
    payload = f"?F{control}G{tag}{shifta_init}{shifta_end}{shiftb_init}{shiftb_end}"
    return wrap_command(payload)


def build_identifier_control(permission: IdentifierPermission | str, kind: IdentifierKind | str) -> str:
    permission_value = str(permission).upper()
    kind_value = str(kind).upper()
    return f"{permission_value}{kind_value}"


def build_delete_identifier_command(
    tag: str,
    control: str,
    position: int | str,
) -> str:
    tag = str(tag).upper().zfill(16)
    control = str(control).upper().zfill(2)
    position = str(position).zfill(6)
    payload = f"?F{control}A{tag}00{position}00000000"
    return wrap_command(payload)


def build_clear_identifiers_command() -> str:
    return wrap_command("?F00L00000000000000000000000100000000")


def build_get_identifier_command(position: int | str) -> str:
    position = str(position).zfill(6)
    return wrap_command(f"?LF{position}")


def build_blacklist_identifier_command(tag: str | None = None, mode: str = "b") -> str:
    mode = str(mode).lower()
    if mode not in {"b", "l", "c"}:
        raise ValueError("mode deve ser 'b', 'l' ou 'c'")

    if mode == "c":
        return wrap_command("&M99c")

    if not tag:
        raise ValueError("tag e obrigatoria para adicionar ou remover da lista negra")

    tag = str(tag).upper().zfill(16)
    return wrap_command(f"&M99{mode}{tag}")


def parse_set_identifier_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> IdentifierResult:
    result = IdentifierResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    if len(normalized) != 50 or not normalized.startswith("FG"):
        result.success = False
        result.error = "Resposta de gravacao de identificador invalida"
        return result

    result.position = normalized[2:8]
    result.total = normalized[8:14]
    result.tag = normalized[14:30]
    result.shifta_init = normalized[30:34]
    result.shifta_end = normalized[34:38]
    result.shiftb_init = normalized[38:42]
    result.shiftb_end = normalized[42:46]
    result.control = normalized[46:48]
    return result


def parse_delete_identifier_response(
    raw_request: str,
    raw_response: str | None,
    success: bool,
    error: str | None = None,
) -> IdentifierDeletionResult:
    result = IdentifierDeletionResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    if len(normalized) != 50 or not normalized.startswith("FA"):
        result.success = False
        result.error = "Resposta de exclusao de identificador invalida"
        return result

    result.deleted_position = normalized[2:8]
    result.requested_position = normalized[8:14]
    result.tag = normalized[14:30]
    result.shifta_init = normalized[30:34]
    result.shifta_end = normalized[34:38]
    result.shiftb_init = normalized[38:42]
    result.shiftb_end = normalized[42:46]
    result.control = normalized[46:48]

    if result.deleted_position == "000000":
        result.success = False
        result.error = "Automacao nao confirmou a exclusao do identificador"

    return result


def parse_get_identifier_response(raw_request: str, raw_response: str | None, success: bool, error: str | None = None) -> IdentifierResult:
    result = IdentifierResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    if len(normalized) != 50 or not normalized.startswith("LF"):
        result.success = False
        result.error = "Resposta de leitura de identificador invalida"
        return result

    result.position = normalized[2:8]
    result.total = normalized[8:14]
    result.tag = normalized[14:30]
    result.shifta_init = normalized[30:34]
    result.shifta_end = normalized[34:38]
    result.shiftb_init = normalized[38:42]
    result.shiftb_end = normalized[42:46]
    result.control = normalized[46:48]
    return result


def parse_blacklist_identifier_response(
    raw_request: str,
    raw_response: str | None,
    success: bool,
    error: str | None = None,
) -> BlacklistResult:
    result = BlacklistResult(
        success=success,
        raw_request=raw_request,
        raw_response=raw_response,
        error=error,
    )
    normalized = unwrap_message(raw_response)
    if not success:
        return result

    if normalized == "M99":
        result.nozzle = "99"
        return result

    if normalized == "M?f":
        result.success = False
        result.error = "Lista negra cheia"
        return result

    result.success = False
    result.error = "Resposta de lista negra invalida"
    return result


SET_IDENTIFIER = Operation(build=build_set_identifier_command, parse=parse_set_identifier_response)
DELETE_IDENTIFIER = Operation(build=build_delete_identifier_command, parse=parse_delete_identifier_response)
CLEAR_IDENTIFIERS = Operation(build=build_clear_identifiers_command, parse=parse_basic_response)
GET_IDENTIFIER = Operation(build=build_get_identifier_command, parse=parse_get_identifier_response)
BLACKLIST_IDENTIFIER = Operation(build=build_blacklist_identifier_command, parse=parse_blacklist_identifier_response)
