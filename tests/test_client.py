from unittest import TestCase
from unittest.mock import Mock, patch

from connector.client import AutomationClient
from connector.types import (
    BatchPriceResult,
    PriceResult,
)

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
