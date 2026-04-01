from unittest import TestCase
from unittest.mock import Mock, patch

from connector.client import AutomationClient
from connector.types import (
    BatchCommandResult,
    BatchIdentifierResult,
    BatchPriceResult,
    BlacklistResult,
    CommandResult,
    IdentifierResult,
    PriceResult,
)
from connector.usecase import get_existing_unit_prices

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
