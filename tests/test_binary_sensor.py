"""Tests for ReefBeat binary sensor entities."""
import pytest
from unittest.mock import MagicMock

from homeassistant.components.binary_sensor import BinarySensorDeviceClass

from custom_components.reefbeat.api.models import (
    AtoDashboard,
    Device,
    DeviceType,
    DoseHeadInfo,
    PumpInfo,
    ReefDoseDashboard,
    ReefRunDashboard,
)
from custom_components.reefbeat.binary_sensor import (
    ReefBeatBinarySensor,
    async_setup_entry,
)


@pytest.fixture
def ato_device():
    """Return an ATO device."""
    return Device(
        hwid="ato-001",
        device_type=DeviceType.ATO,
        name="ATO",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def pump_device():
    """Return a pump device."""
    return Device(
        hwid="pump-001",
        device_type=DeviceType.PUMP,
        name="ReefRun",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def dose_device():
    """Return a dose device."""
    return Device(
        hwid="dose-001",
        device_type=DeviceType.DOSE,
        name="ReefDose",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def ato_dashboard_leak():
    """Return an ATO dashboard with leak detected."""
    return AtoDashboard(
        water_temp=26.5,
        water_level=90,
        leak_detected=True,
        pump_state="running",
        daily_fills=3,
        total_volume=450.0,
    )


@pytest.fixture
def ato_dashboard_no_leak():
    """Return an ATO dashboard with no leak and idle pump."""
    return AtoDashboard(
        water_temp=26.5,
        water_level=90,
        leak_detected=False,
        pump_state="idle",
        daily_fills=3,
        total_volume=450.0,
    )


@pytest.fixture
def pump_dashboard():
    """Return a pump dashboard with two pumps."""
    return ReefRunDashboard(
        pumps=(
            PumpInfo(
                name="Return",
                pump_type="dc",
                state="running",
                intensity=70,
                device_temp=32.0,
            ),
            PumpInfo(
                name="Skimmer",
                pump_type="dc",
                state="idle",
                intensity=0,
                device_temp=34.0,
            ),
        )
    )


@pytest.fixture
def dose_dashboard():
    """Return a dose dashboard with two heads."""
    return ReefDoseDashboard(
        heads=(
            DoseHeadInfo(
                head_number=1,
                supplement_name="Alkalinity",
                daily_volume=25.0,
                total_volume=1500.0,
                running=True,
                container_low=False,
                calibration_factor=1.2,
                next_dose_time="2026-03-05T10:00:00Z",
            ),
            DoseHeadInfo(
                head_number=2,
                supplement_name="Calcium",
                daily_volume=15.0,
                total_volume=800.0,
                running=False,
                container_low=True,
                calibration_factor=0.9,
                next_dose_time="2026-03-05T11:00:00Z",
            ),
        )
    )


def _make_coordinator(data):
    """Create a mock coordinator with given data."""
    coordinator = MagicMock()
    coordinator.data = data
    return coordinator


def _make_entry(devices, critical_data, standard_data):
    """Create a mock config entry with coordinators."""
    entry = MagicMock()
    entry.runtime_data = {
        "devices": devices,
        "critical_coordinator": _make_coordinator(critical_data),
        "standard_coordinator": _make_coordinator(standard_data),
    }
    return entry


def _empty_standard():
    """Return empty standard coordinator data."""
    return {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}


def _empty_critical():
    """Return empty critical coordinator data."""
    return {"ato": {}, "shortcuts": []}


class TestAtoBinarySensors:
    """Tests for ATO binary sensor entities."""

    async def test_leak_detected_true(self, hass, ato_device, ato_dashboard_leak):
        """Test ATO leak detected binary sensor reads True."""
        entry = _make_entry(
            [ato_device],
            {"ato": {"ato-001": ato_dashboard_leak}, "shortcuts": []},
            _empty_standard(),
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        leak_sensor = next(e for e in added if e._key == "leak_detected")
        assert leak_sensor.is_on is True
        assert leak_sensor.device_class == BinarySensorDeviceClass.MOISTURE

    async def test_leak_detected_false(self, hass, ato_device, ato_dashboard_no_leak):
        """Test ATO leak detected binary sensor reads False."""
        entry = _make_entry(
            [ato_device],
            {"ato": {"ato-001": ato_dashboard_no_leak}, "shortcuts": []},
            _empty_standard(),
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        leak_sensor = next(e for e in added if e._key == "leak_detected")
        assert leak_sensor.is_on is False

    async def test_pump_running_true(self, hass, ato_device, ato_dashboard_leak):
        """Test ATO pump running binary sensor reads True when state is running."""
        entry = _make_entry(
            [ato_device],
            {"ato": {"ato-001": ato_dashboard_leak}, "shortcuts": []},
            _empty_standard(),
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        pump_sensor = next(e for e in added if e._key == "pump_running")
        assert pump_sensor.is_on is True
        assert pump_sensor.device_class == BinarySensorDeviceClass.RUNNING

    async def test_pump_running_false(self, hass, ato_device, ato_dashboard_no_leak):
        """Test ATO pump running binary sensor reads False when state is idle."""
        entry = _make_entry(
            [ato_device],
            {"ato": {"ato-001": ato_dashboard_no_leak}, "shortcuts": []},
            _empty_standard(),
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        pump_sensor = next(e for e in added if e._key == "pump_running")
        assert pump_sensor.is_on is False

    async def test_ato_creates_two_binary_sensors(
        self, hass, ato_device, ato_dashboard_leak
    ):
        """Test that ATO creates exactly two binary sensors."""
        entry = _make_entry(
            [ato_device],
            {"ato": {"ato-001": ato_dashboard_leak}, "shortcuts": []},
            _empty_standard(),
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        assert len(added) == 2
        keys = {e._key for e in added}
        assert keys == {"leak_detected", "pump_running"}


class TestPumpBinarySensors:
    """Tests for ReefRun pump binary sensor entities."""

    async def test_per_pump_running_sensors(
        self, hass, pump_device, pump_dashboard
    ):
        """Test per-pump running sensors for ReefRun."""
        entry = _make_entry(
            [pump_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {"pump-001": pump_dashboard},
                "waves": {},
                "mats": {},
                "dosers": {},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        assert len(added) == 2
        keys = {e._key for e in added}
        assert keys == {"pump_0_running", "pump_1_running"}

    async def test_pump_0_running_true(self, hass, pump_device, pump_dashboard):
        """Test pump 0 running is True when state is running."""
        entry = _make_entry(
            [pump_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {"pump-001": pump_dashboard},
                "waves": {},
                "mats": {},
                "dosers": {},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        pump0 = next(e for e in added if e._key == "pump_0_running")
        assert pump0.is_on is True
        assert pump0.device_class == BinarySensorDeviceClass.RUNNING

    async def test_pump_1_running_false(self, hass, pump_device, pump_dashboard):
        """Test pump 1 running is False when state is idle."""
        entry = _make_entry(
            [pump_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {"pump-001": pump_dashboard},
                "waves": {},
                "mats": {},
                "dosers": {},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        pump1 = next(e for e in added if e._key == "pump_1_running")
        assert pump1.is_on is False


class TestDoseBinarySensors:
    """Tests for ReefDose binary sensor entities."""

    async def test_per_head_binary_sensors_created(
        self, hass, dose_device, dose_dashboard
    ):
        """Test per-head running and container_low sensors are created."""
        entry = _make_entry(
            [dose_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        # 2 heads x 2 binary sensors each = 4
        assert len(added) == 4
        keys = {e._key for e in added}
        assert keys == {
            "head_1_running",
            "head_1_container_low",
            "head_2_running",
            "head_2_container_low",
        }

    async def test_head_1_running_true(self, hass, dose_device, dose_dashboard):
        """Test head 1 running is True."""
        entry = _make_entry(
            [dose_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        head1_running = next(e for e in added if e._key == "head_1_running")
        assert head1_running.is_on is True
        assert head1_running.device_class == BinarySensorDeviceClass.RUNNING

    async def test_head_2_running_false(self, hass, dose_device, dose_dashboard):
        """Test head 2 running is False."""
        entry = _make_entry(
            [dose_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        head2_running = next(e for e in added if e._key == "head_2_running")
        assert head2_running.is_on is False

    async def test_head_1_container_low_false(
        self, hass, dose_device, dose_dashboard
    ):
        """Test head 1 container low is False."""
        entry = _make_entry(
            [dose_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        head1_low = next(e for e in added if e._key == "head_1_container_low")
        assert head1_low.is_on is False
        assert head1_low.device_class == BinarySensorDeviceClass.PROBLEM

    async def test_head_2_container_low_true(
        self, hass, dose_device, dose_dashboard
    ):
        """Test head 2 container low is True."""
        entry = _make_entry(
            [dose_device],
            _empty_critical(),
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            },
        )

        added = []
        await async_setup_entry(hass, entry, added.extend)

        head2_low = next(e for e in added if e._key == "head_2_container_low")
        assert head2_low.is_on is True


class TestNoDevices:
    """Test that no binary sensors are created when no matching devices exist."""

    async def test_no_devices_creates_nothing(self, hass):
        """Test setup with no devices creates no binary sensor entities."""
        entry = _make_entry([], _empty_critical(), _empty_standard())

        added = []
        await async_setup_entry(hass, entry, added.extend)

        assert len(added) == 0

    async def test_light_device_creates_no_binary_sensors(self, hass):
        """Test that a light device creates no binary sensors."""
        light_device = Device(
            hwid="led-001",
            device_type=DeviceType.LIGHT,
            name="ReefLED",
            aquarium_uid="aq-001",
        )
        entry = _make_entry([light_device], _empty_critical(), _empty_standard())

        added = []
        await async_setup_entry(hass, entry, added.extend)

        assert len(added) == 0
