"""Altech ALTHRCU800 control box: damper sensors of a zone endpoint."""

from __future__ import annotations

import unittest

from salus_it600.parsers.control_box import parse_control_box_zone_sensor_devices

ZONE = {
    "data": {"UniID": "001e5e0902c5be47", "Endpoint": 2},
    "sBindS": {"BindingList1": "8953ca02095e1e00" + "0" * 96},
    "sComm": {"DamMaxP": 90, "DamMinP": 5, "ZoneOutputPercentage": 40, "HVACMaster": 1},
}


class ControlBoxZoneTest(unittest.TestCase):
    def test_damper_angles_are_in_degrees(self) -> None:
        sensors = {
            s.unique_id.split("_zone2_")[1]: s
            for s in parse_control_box_zone_sensor_devices(ZONE, {"001e5e0902ca5389": "Cuisine"})
        }
        self.assertEqual((sensors["output"].state, sensors["output"].unit_of_measurement), (40, "%"))
        self.assertEqual((sensors["damper_max"].state, sensors["damper_max"].unit_of_measurement), (90, "°"))
        self.assertEqual((sensors["damper_min"].state, sensors["damper_min"].unit_of_measurement), (5, "°"))
        self.assertIn("Cuisine damper min", sensors["damper_min"].name)

    def test_unbound_zone_has_no_sensors(self) -> None:
        zone = {**ZONE, "sBindS": {"BindingList1": "0" * 112}}
        self.assertEqual(parse_control_box_zone_sensor_devices(zone), [])


if __name__ == "__main__":
    unittest.main()
