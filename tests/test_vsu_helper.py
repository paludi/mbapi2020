"""Regression tests for VSU preconditioning compatibility handling."""

from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import types


def _load_vsu_helper_module():
    """Load vsu_helper without importing the integration package __init__.py."""
    repo_root = Path(__file__).resolve().parents[1]
    package_root = repo_root / "custom_components" / "mbapi2020"

    sys.modules.setdefault("custom_components", types.ModuleType("custom_components"))
    package = types.ModuleType("custom_components.mbapi2020")
    package.__path__ = [str(package_root)]
    sys.modules["custom_components.mbapi2020"] = package

    for module_name in ("vsu_enums", "vsu_helper"):
        qualified_name = f"custom_components.mbapi2020.{module_name}"
        module_path = package_root / f"{module_name}.py"
        spec = spec_from_file_location(qualified_name, module_path)
        module = module_from_spec(spec)
        sys.modules[qualified_name] = module
        assert spec.loader is not None
        spec.loader.exec_module(module)

    return sys.modules["custom_components.mbapi2020.vsu_helper"]


def test_normalize_vsu_car_sets_inactive_default_for_omitted_precond_now_value() -> None:
    """Proto3-omitted default enum values should still normalize to inactive."""
    vsu_helper = _load_vsu_helper_module()

    normalized = vsu_helper.normalize_vsu_car(
        {
            "fin_or_vin": "W1N9M0CB7TN167268",
            "precond_now": {
                "metadata": {
                    "timestamp": "2026-08-08T15:54:19.078Z",
                }
            },
        }
    )

    assert normalized["attributes"]["precondNow"] == {
        "timestamp": "1786204459",
        "timestamp_in_ms": "1786204459000",
        "value": 0,
        "int_value": "0",
    }


def test_normalize_vsu_car_sets_active_enum_value_for_precond_now() -> None:
    """Enum-style VSU precondNow payloads should map to the legacy active value."""
    vsu_helper = _load_vsu_helper_module()

    normalized = vsu_helper.normalize_vsu_car(
        {
            "fin_or_vin": "W1N9M0CB7TN167268",
            "precond_now": {
                "value": "PRECOND_NOW_ACTIVE",
                "metadata": {
                    "timestamp": "2026-08-09T10:00:00Z",
                },
            },
        }
    )

    assert normalized["attributes"]["precondNow"] == {
        "timestamp": "1786269600",
        "timestamp_in_ms": "1786269600000",
        "value": 1,
        "int_value": "1",
    }


def test_normalize_vsu_car_preserves_precond_state_activation_payload() -> None:
    """Nested precondState payloads should remain available for status synthesis."""
    vsu_helper = _load_vsu_helper_module()

    normalized = vsu_helper.normalize_vsu_car(
        {
            "fin_or_vin": "W1N9M0CB7TN167268",
            "precond_state": {
                "value": {
                    "activation_state": True,
                    "precond_immediate_support": True,
                    "precond_state_types": ["PRECOND_STATE_TYPE_IMMEDIATE"],
                },
                "metadata": {
                    "timestamp": "2026-08-09T10:00:00Z",
                },
            },
        }
    )

    assert normalized["attributes"]["precondState"] == {
        "timestamp": "1786269600",
        "timestamp_in_ms": "1786269600000",
        "value": {
            "activation_state": True,
            "precond_immediate_support": True,
            "precond_state_types": ["PRECOND_STATE_TYPE_IMMEDIATE"],
        },
    }