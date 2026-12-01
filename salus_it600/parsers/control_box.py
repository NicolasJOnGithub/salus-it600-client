"""Altech/Salus air-to-air heat-pump control box (ALTHRCU800) parsers.

The control box is a UG800 device that reports no ``sIT600TH``, ``sTherS`` or
``sOnOffS`` block, so it is recognised through its own ``sCtrBox`` /
``sIntCtr`` / ``sComm`` blocks (or its ``ALTH`` model identifier).

Only read-only sensors are exposed for now. The field that switches the
system on and off has not been identified yet; use the state changes of these
sensors (and ``IT600Gateway.write_control_box_property``) to find it.
"""

from __future__ import annotations

from typing import Any

from ..device_models import MODEL_ALTH_PREFIX, model_identifier
from ..models import SensorDevice
from .common import _child_sensor_device, _common_device_args, _device_name

_CONTROL_BOX_BLOCKS = ("sCtrBox", "sIntCtr")


def is_control_box_summary(device_status: dict[str, Any]) -> bool:
    """Return whether a readall/deviceid item describes a control box."""
    if any(isinstance(device_status.get(block), dict) for block in _CONTROL_BOX_BLOCKS):
        return True
    model = model_identifier(device_status)
    if model is None:
        model = device_status.get("sBasicS", {}).get("ModelIdentifier")
    return isinstance(model, str) and model.startswith(MODEL_ALTH_PREFIX)


# (id suffix, name, block, payload field, unit, entity category)
_SENSOR_SPECS: tuple[tuple[str, str, str, str, str | None, str | None], ...] = (
    ("master_mode", "Master mode", "sCtrBox", "MasterMode", None, None),
    ("master_fan", "Master fan", "sCtrBox", "MasterFan", None, None),
    ("running_time", "Heat pump running time", "sCtrBox", "HeatPumpRunningTime", None, "diagnostic"),
    ("running_status", "Running status", "sIntCtr", "RunningStatus", None, None),
    ("error_status", "Error status", "sIntCtr", "ErrorStatus", None, "diagnostic"),
    ("zone_output", "Zone output", "sComm", "ZoneOutputPercentage", "%", None),
    ("onoff_switch_disabled", "On/off switch disabled", "sComm", "DisableOnOffSwitch", None, "diagnostic"),
    ("device_error_code", "Device error code", "sComm", "DeviceErrorCode", None, "diagnostic"),
)


def parse_control_box_sensor_devices(
    device_status: dict[str, Any],
) -> list[SensorDevice]:
    """Parse sensors for one ALTHRCU800 control box.

    The master mode is the primary sensor: it is keyed by the bare UniID and
    carries the control box's own name, which makes Home Assistant create the
    parent device. Every other value is a child sensor named
    ``<control box name> <label>``.
    """
    base_unique_id = device_status.get("data", {}).get("UniID")
    if base_unique_id is None:
        return []

    parent_name = _device_name(device_status, base_unique_id)
    sensors: list[SensorDevice] = []
    for suffix, name, block, field, unit, category in _SENSOR_SPECS:
        section = device_status.get(block)
        if not isinstance(section, dict) or field not in section:
            continue
        if suffix == "master_mode":
            sensors.append(
                SensorDevice(
                    **_common_device_args(device_status, base_unique_id),
                    state=section[field],
                    unit_of_measurement=None,
                    device_class=None,
                )
            )
            continue
        sensors.append(
            _child_sensor_device(
                device_status,
                f"{base_unique_id}_{suffix}",
                f"{parent_name} {name}",
                state=section[field],
                unit_of_measurement=unit,
                device_class=None,
                parent_unique_id=base_unique_id,
                entity_category=category,
            )
        )
    return sensors
