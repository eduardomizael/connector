from connector.protocol.common import parse_basic_response, wrap_command
from connector.types import Operation


def build_get_status_command() -> str:
    return wrap_command("&S", calc_checksum=False)


GET_STATUS = Operation(build=build_get_status_command, parse=parse_basic_response)
