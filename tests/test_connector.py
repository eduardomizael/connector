from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from connector.client import AutomationClient
from connector.protocol import (
    build_advance_sale_pointer_command,
    build_blacklist_identifier_command,
    build_clear_identifiers_command,
    build_delete_identifier_command,
    build_get_clock_command,
    build_get_identifier_command,
    build_get_refuelling_paf1_command,
    build_get_status_command,
    build_get_unit_price_command,
    build_nozzle_code,
    build_identifier_control,
    list_nozzle_codes,
    build_set_clock_command,
    build_set_identifier_command,
    build_set_unit_price_command,
    build_set_unit_price_extended_command,
    checksum,
    parse_basic_response,
    parse_blacklist_identifier_response,
    parse_delete_identifier_response,
    parse_get_clock_response,
    parse_get_identifier_response,
    parse_get_refuelling_paf1_response,
    parse_nozzle_code,
    parse_set_clock_response,
    parse_set_identifier_response,
    parse_set_unit_price_response,
    parse_unit_price_response,
    unwrap_message,
    wrap_command,
)
from connector.transport import TcpTransport
from connector.types import (
    BatchCommandResult,
    BatchIdentifierResult,
    BatchPriceResult,
    BlacklistResult,
    ClockResult,
    CommandResult,
    IdentifierDeletionResult,
    IdentifierKind,
    IdentifierPermission,
    IdentifierResult,
    NozzleLocation,
    ParsedRefuellingPaf1,
    PriceResult,
    RefuellingPaf1Result,
)
from connector.usecase import get_existing_unit_prices


def build_sample_paf1_response() -> str:
    payload = (
        "a2"
        "H"
        "12345678"
        "001234"
        "000567"
        "0456"
        "B8"
        "001E"
        "01"
        "31"
        "10"
        "05"
        "03"
        "26"
        "000007"
        "0000010000"
        "0000009433"
        "01"
        "02"
        "03"
        "00054321"
        "00000000000000AA"
        "00000000000000BB"
        "00"
        "CD"
    )
    return f"({payload})"


class TcpTransportTests(TestCase):
    @patch("connector.transport.socket.socket")
    def test_connect_now_connects_socket(self, socket_ctor):
        socket_instance = Mock()
        socket_instance.getpeername.side_effect = OSError()
        socket_ctor.return_value = socket_instance

        transport = TcpTransport("127.0.0.1", 1771, connect_now=True)

        self.assertEqual(transport.destination, ("127.0.0.1", 1771))
        socket_instance.connect.assert_called_once_with(("127.0.0.1", 1771))
        socket_instance.settimeout.assert_called_once_with(2.0)

    @patch("connector.transport.socket.socket")
    def test_send_receive_and_reconnect(self, socket_ctor):
        first_socket = Mock()
        first_socket.getpeername.side_effect = [OSError(), None]
        first_socket.recv.return_value = b"ACK"
        second_socket = Mock()
        second_socket.getpeername.side_effect = [OSError(), None]
        socket_ctor.side_effect = [first_socket, second_socket]

        transport = TcpTransport("127.0.0.1", 1771, connect_now=True)
        response = transport.send_receive("PING")

        self.assertEqual(response, "ACK")
        first_socket.send.assert_called_once_with(b"PING")

        transport.reconnect()

        first_socket.close.assert_called()
        second_socket.connect.assert_called_once_with(("127.0.0.1", 1771))


class ConnectorTypesTests(TestCase):
    def test_type_dataclasses_and_enums_are_serializable(self):
        parsed = ParsedRefuellingPaf1(
            raw_data="(a2TEST)",
            serial_number="12345678",
            total_price=Decimal("12.34"),
            volume=Decimal("0.567"),
            unit_price=Decimal("4.56"),
            comma_code="B8",
            refuelling_time=30,
            nozzle_id="01",
            date_time=datetime(2026, 3, 31, 10, 5, 0),
            refuelling_index=7,
            pumping_final=Decimal("100.00"),
            pumping_initial=Decimal("94.33"),
            nozzle_number="01",
            fuel_code="02",
            tank_id="03",
            tank_volume=Decimal("543.21"),
            employee_identifier="00000000000000AA",
            client_identifier="00000000000000BB",
            memory_integrity="00",
            checksum="CD",
            gathered_at=datetime(2026, 3, 31, 10, 6, 0),
        )
        result = RefuellingPaf1Result(success=True, has_refuelling=True, refuelling=parsed)

        serialized = asdict(result)

        self.assertEqual(serialized["refuelling"]["serial_number"], "12345678")
        self.assertEqual(IdentifierPermission.UNLOCK_PUMP, "2")
        self.assertEqual(IdentifierKind.EMPLOYEE_LEVEL_1, "7")


class ConnectorNozzleHelpersTests(TestCase):
    def test_build_nozzle_code_matches_manual_examples(self):
        self.assertEqual(build_nozzle_code(1, 0, 1), "04")
        self.assertEqual(build_nozzle_code(1, 0, 2), "05")
        self.assertEqual(build_nozzle_code(1, 1, 1), "44")
        self.assertEqual(build_nozzle_code(1, 1, 2), "45")
        self.assertEqual(build_nozzle_code(2, 0, 1), "08")
        self.assertEqual(build_nozzle_code(3, 0, 1), "0C")
        self.assertEqual(build_nozzle_code(8, 3, 4), "E3")
        self.assertEqual(build_nozzle_code(9, 0, 1), "24")
        self.assertEqual(build_nozzle_code(12, 3, 4), "F3")

    def test_parse_nozzle_code_matches_manual_examples(self):
        self.assertEqual(
            parse_nozzle_code("04"),
            NozzleLocation(channel=1, position=0, address=1, code="04"),
        )
        self.assertEqual(
            parse_nozzle_code("45"),
            NozzleLocation(channel=1, position=1, address=2, code="45"),
        )
        self.assertEqual(
            parse_nozzle_code("8C"),
            NozzleLocation(channel=3, position=2, address=1, code="8C"),
        )
        self.assertEqual(
            parse_nozzle_code("E3"),
            NozzleLocation(channel=8, position=3, address=4, code="E3"),
        )
        self.assertEqual(
            parse_nozzle_code("24"),
            NozzleLocation(channel=9, position=0, address=1, code="24"),
        )
        self.assertEqual(
            parse_nozzle_code("F3"),
            NozzleLocation(channel=12, position=3, address=4, code="F3"),
        )

    def test_list_nozzle_codes_follows_manual_order(self):
        codes = list_nozzle_codes(max_channels=2)
        self.assertEqual(
            codes,
            [
                "04", "05", "06", "07",
                "44", "45", "46", "47",
                "84", "85", "86", "87",
                "C4", "C5", "C6", "C7",
                "08", "09", "0A", "0B",
                "48", "49", "4A", "4B",
                "88", "89", "8A", "8B",
                "C8", "C9", "CA", "CB",
            ],
        )

    def test_nozzle_helpers_reject_invalid_values(self):
        with self.assertRaises(ValueError):
            build_nozzle_code(0, 0, 1)
        with self.assertRaises(ValueError):
            build_nozzle_code(1, 4, 1)
        with self.assertRaises(ValueError):
            build_nozzle_code(1, 0, 5)
        with self.assertRaises(ValueError):
            parse_nozzle_code("00")
        with self.assertRaises(ValueError):
            parse_nozzle_code("GG")


class ConnectorProtocolTests(TestCase):
    def test_common_helpers_build_expected_wire_format(self):
        self.assertEqual(checksum("&U04001234"), "09")
        self.assertEqual(unwrap_message("(&A299)"), "&A299")
        self.assertEqual(wrap_command("&A299", calc_checksum=False), "(&A299)")
        self.assertEqual(parse_basic_response("(X)", "(Y)", True).success, True)

    def test_clock_builders_and_parsers(self):
        clock = datetime(2026, 3, 31, 10, 5, 6)
        request = build_set_clock_command(clock)
        read_response = "(KR1260331031917449A)"
        set_request = "(&KW126033103191732A0)"
        set_response = "(KW1260331031917329C)"

        self.assertEqual(build_get_clock_command(), "(&KR1F4)")
        self.assertEqual(request, "(&KW126033103100506B7)")

        read_result = parse_get_clock_response("(&KR1F4)", read_response, True)
        self.assertEqual(read_result.clock, datetime(2026, 3, 31, 19, 17, 44))

        set_result = parse_set_clock_response(set_request, set_response, True)
        self.assertTrue(set_result.success)
        self.assertEqual(set_result.clock, datetime(2026, 3, 31, 19, 17, 32))

        mismatch = parse_set_clock_response(set_request, "(KW1260331031917339D)", True)
        self.assertFalse(mismatch.success)

    def test_price_builders_and_parsers(self):
        self.assertEqual(build_get_unit_price_command("04"), "(&T04U33)")
        self.assertEqual(build_set_unit_price_command("04", 1234, level=1), "(&U041012340A)")
        self.assertEqual(build_set_unit_price_extended_command("04", 123456, level=2), "(&U042012345676)")

        normal = parse_unit_price_response("", "(TU0463806380AF)", True)
        self.assertEqual(normal.nozzle, "04")
        self.assertEqual(normal.price_credit, "6380")
        self.assertEqual(normal.price_cash, "6380")

        extended = parse_unit_price_response("", "(TU0822221111333369)", True)
        self.assertEqual(extended.nozzle, "08")
        self.assertEqual(extended.price_credit, "2222")
        self.assertEqual(extended.price_cash, "1111")
        self.assertEqual(extended.price_debit, "3333")

        unsupported = parse_unit_price_response("", "(T?m)", True)
        self.assertFalse(unsupported.success)
        self.assertEqual(unsupported.error, "T?m")

        ack = parse_set_unit_price_response("", "(U04)", True)
        self.assertTrue(ack.success)

        failed = parse_set_unit_price_response("", "(M?r)", True)
        self.assertFalse(failed.success)

    def test_identifier_builders_and_parsers(self):
        control = build_identifier_control(IdentifierPermission.UNLOCK_PUMP, IdentifierKind.EMPLOYEE_LEVEL_1)
        self.assertEqual(control, "27")
        self.assertEqual(
            build_set_identifier_command("AA", control),
            "(?F27G00000000000000AA000000000000000057)",
        )
        self.assertEqual(
            build_delete_identifier_command("AA", control, 5),
            "(?F27A00000000000000AA000000050000000056)",
        )
        self.assertEqual(build_clear_identifiers_command(), "(?F00L0000000000000000000000010000000032)")
        self.assertEqual(build_get_identifier_command(5), "(?LF000005F6)")
        self.assertEqual(build_blacklist_identifier_command("AA", mode="b"), "(&M99b00000000000000AA69)")

        set_response = "(" + "FG" + "000005" + "000010" + "00000000000000AA" + "0000" + "0000" + "0000" + "0000" + "27" + "ZZ" + ")"
        set_result = parse_set_identifier_response("", set_response, True)
        self.assertEqual(set_result.position, "000005")
        self.assertEqual(set_result.control, "27")

        get_response = "(" + "LF" + "000005" + "000010" + "00000000000000AA" + "0000" + "0000" + "0000" + "0000" + "27" + "ZZ" + ")"
        get_result = parse_get_identifier_response("", get_response, True)
        self.assertEqual(get_result.tag, "00000000000000AA")

        delete_failed = parse_delete_identifier_response("", "(FA00000000000500000000000000AA00000000000027)", True)
        self.assertFalse(delete_failed.success)

        blacklist_ok = parse_blacklist_identifier_response("", "(M99)", True)
        self.assertTrue(blacklist_ok.success)

        blacklist_failed = parse_blacklist_identifier_response("", "(M?f)", True)
        self.assertFalse(blacklist_failed.success)

    def test_sales_builder_and_parser_follow_paf1_contract(self):
        response = build_sample_paf1_response()

        self.assertEqual(build_get_refuelling_paf1_command(), "(&A299)")
        self.assertEqual(build_advance_sale_pointer_command(), "(&I)")

        empty_result = parse_get_refuelling_paf1_response("", "(0)", True)
        self.assertTrue(empty_result.success)
        self.assertFalse(empty_result.has_refuelling)

        result = parse_get_refuelling_paf1_response("", response, True)

        self.assertTrue(result.success)
        self.assertTrue(result.has_refuelling)
        self.assertEqual(result.refuelling.serial_number, "12345678")
        self.assertEqual(result.refuelling.total_price, Decimal("12.34"))
        self.assertEqual(result.refuelling.volume, Decimal("0.567"))
        self.assertEqual(result.refuelling.unit_price, Decimal("4.56"))
        self.assertEqual(result.refuelling.refuelling_time, 30)
        self.assertEqual(result.refuelling.date_time, datetime(2026, 3, 31, 10, 5, 0))
        self.assertEqual(result.refuelling.employee_identifier, "00000000000000AA")

        invalid = parse_get_refuelling_paf1_response("", "(a2SHORT)", True)
        self.assertFalse(invalid.success)


class AutomationClientTests(TestCase):
    def test_client_string_shows_connection_status(self):
        transport = Mock()
        transport.host = "127.0.0.1"
        transport.port = 1771
        transport.is_connected.side_effect = [True, False]
        client = AutomationClient(transport)

        self.assertEqual(str(client), "AutomationClient(127.0.0.1:1771, connected)")
        self.assertEqual(repr(client), "AutomationClient(127.0.0.1:1771, closed)")

    def test_execute_uses_transport_and_returns_parsed_result(self):
        transport = Mock()
        transport.send_receive.return_value = "(S)"
        client = AutomationClient(transport)

        result = client.get_status()

        self.assertTrue(result.success)
        transport.send_receive.assert_called_once()

    def test_execute_returns_failed_parse_when_transport_raises(self):
        transport = Mock()
        transport.send_receive.side_effect = TimeoutError("timeout")
        client = AutomationClient(transport)

        result = client.get_status()

        self.assertFalse(result.success)
        self.assertIn("timeout", result.error)

    @patch("connector.client.time.sleep")
    def test_get_unit_prices_returns_batch_result(self, sleep_mock):
        transport = Mock()
        client = AutomationClient(transport)
        client.get_unit_price = Mock(
            side_effect=[
                PriceResult(success=True, nozzle="01"),
                PriceResult(success=False, nozzle="02", error="fail"),
            ]
        )

        result = client.get_unit_prices(["01", "02"], sleep_between=1.0)

        self.assertIsInstance(result, BatchPriceResult)
        self.assertFalse(result.success)
        self.assertEqual(result.succeeded, 1)
        self.assertEqual(result.failed, 1)
        self.assertEqual(sleep_mock.call_count, 2)


class ConnectorUseCaseTests(TestCase):
    def test_get_existing_unit_prices_filters_failed_and_zero_prices(self):
        client = Mock()
        client.get_all_unit_prices.return_value = BatchPriceResult(
            success=False,
            total=4,
            succeeded=2,
            failed=2,
            results={
                "04": PriceResult(success=True, nozzle="04", price_cash="6380", price_credit="6380"),
                "05": PriceResult(success=True, nozzle="05", price_cash="0000", price_credit="0000"),
                "06": PriceResult(success=False, nozzle="06", error="fail"),
                "07": PriceResult(success=True, nozzle="07", price_cash="0000", price_credit="1234"),
            },
        )

        result = get_existing_unit_prices(client, max_channels=8)

        client.get_all_unit_prices.assert_called_once_with(
            extended=False,
            max_channels=8,
            sleep_between=0.05,
            stop_on_error=False,
        )
        self.assertEqual(
            result,
            [
                {"nozzle": "04", "credit": "6380", "debit": None, "cash": "6380"},
                {"nozzle": "07", "credit": "1234", "debit": None, "cash": "0000"},
            ],
        )

    @patch("connector.client.time.sleep")
    def test_get_unit_prices_without_codes_uses_all_known_nozzles(self, sleep_mock):
        transport = Mock()
        client = AutomationClient(transport)
        client.get_unit_price = Mock(
            side_effect=[PriceResult(success=True) for _ in range(16)]
        )

        result = client.get_unit_prices(nozzles=None, max_channels=1, sleep_between=1.0)

        self.assertTrue(result.success)
        self.assertEqual(result.total, 16)
        self.assertEqual(client.get_unit_price.call_args_list[0].args[0], "04")
        self.assertEqual(client.get_unit_price.call_args_list[-1].args[0], "C7")
        self.assertEqual(sleep_mock.call_count, 16)

    @patch("connector.client.time.sleep")
    def test_get_identifiers_collects_from_start_and_total(self, sleep_mock):
        transport = Mock()
        client = AutomationClient(transport)
        client.get_identifier = Mock(
            side_effect=[
                IdentifierResult(success=True, total="000002", position="000000"),
                IdentifierResult(success=True, total="000002", position="000001"),
                IdentifierResult(success=True, total="000002", position="000002"),
            ]
        )

        result = client.get_identifiers(start=0, count=None, sleep_between=1.0)

        self.assertIsInstance(result, BatchIdentifierResult)
        self.assertTrue(result.success)
        self.assertEqual(result.total, 3)
        self.assertIn("000002", result.results)
        self.assertEqual(sleep_mock.call_count, 2)

    @patch("connector.client.time.sleep")
    def test_set_unit_prices_dispatches_normal_and_extended_levels(self, sleep_mock):
        transport = Mock()
        client = AutomationClient(transport)
        client.set_unit_price = Mock(return_value=CommandResult(success=True))
        client.set_unit_price_extended = Mock(return_value=CommandResult(success=True))

        result = client.set_unit_prices(
            {
                "04": [1234, None, 123456],
            },
            sleep_between=1.0,
        )

        self.assertIsInstance(result, BatchCommandResult)
        client.set_unit_price.assert_called_once_with("04", 1234, level=0)
        client.set_unit_price_extended.assert_called_once_with("04", 123456, level=2)
        self.assertEqual(sleep_mock.call_count, 2)

    @patch("connector.client.time.sleep")
    def test_blacklist_identifiers_returns_aggregated_result(self, sleep_mock):
        transport = Mock()
        client = AutomationClient(transport)
        client.blacklist_identifier = Mock(
            side_effect=[
                BlacklistResult(success=True),
                BlacklistResult(success=False, error="full"),
            ]
        )

        result = client.blacklist_identifiers(["A", "B"], sleep_between=1.0)

        self.assertIsInstance(result, BatchCommandResult)
        self.assertFalse(result.success)
        self.assertEqual(result.failed, 1)
        self.assertEqual(sleep_mock.call_count, 2)
