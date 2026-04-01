from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from unittest import TestCase

from connector.types import (
    IdentifierKind,
    IdentifierPermission,
    ParsedRefuellingPaf1,
    RefuellingPaf1Result,
)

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
