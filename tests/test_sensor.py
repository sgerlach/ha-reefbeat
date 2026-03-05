"""Tests for ReefBeat sensor entities."""
import pytest
from unittest.mock import MagicMock

from homeassistant.const import UnitOfTemperature
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass

from custom_components.reefbeat.api.models import (
    AtoDashboard,
    Device,
    DeviceType,
    DoseHeadInfo,
    LightDashboard,
    PumpInfo,
    ReefDoseDashboard,
    ReefMatConfig,
    ReefRunDashboard,
    WaveStatus,
)
from custom_components.reefbeat.sensor import (
    ReefBeatSensor,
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
def light_device():
    """Return a light device."""
    return Device(
        hwid="led-001",
        device_type=DeviceType.LIGHT,
        name="ReefLED",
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
def wave_device():
    """Return a wave device."""
    return Device(
        hwid="wave-001",
        device_type=DeviceType.WAVE,
        name="ReefWave",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def mat_device():
    """Return a mat device."""
    return Device(
        hwid="mat-001",
        device_type=DeviceType.MAT,
        name="ReefMat",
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
def ato_dashboard():
    """Return an ATO dashboard."""
    return AtoDashboard(
        water_temp=26.5,
        water_level=90,
        leak_detected=False,
        pump_state="idle",
        daily_fills=3,
        total_volume=450.0,
    )


@pytest.fixture
def light_dashboard():
    """Return a light dashboard."""
    return LightDashboard(
        white_intensity=80,
        blue_intensity=60,
        moon_intensity=10,
        color_temp=14000,
        fan_speed=50,
        device_temp=35.5,
        acclimation_pct=75,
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
                state="running",
                intensity=85,
                device_temp=34.0,
            ),
        )
    )


@pytest.fixture
def wave_status():
    """Return a wave status."""
    return WaveStatus(
        program_name="Pulse",
        wave_type="pulse",
        forward_intensity=80,
        reverse_intensity=40,
        direction="forward",
    )


@pytest.fixture
def mat_config():
    """Return a mat config."""
    return ReefMatConfig(
        rolls_remaining=3,
        daily_usage=1.5,
        hourly_usage=0.06,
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
                running=False,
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
                container_low=False,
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


class TestAtoSensors:
    """Tests for ATO sensor entities."""

    async def test_setup_creates_ato_sensors(
        self, hass, ato_device, ato_dashboard
    ):
        """Test that async_setup_entry creates ATO sensor entities."""
        critical_coordinator = _make_coordinator(
            {"ato": {"ato-001": ato_dashboard}, "shortcuts": []}
        )
        standard_coordinator = _make_coordinator(
            {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [ato_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        assert len(added_entities) == 4
        keys = {e._key for e in added_entities}
        assert "water_temperature" in keys
        assert "water_level" in keys
        assert "daily_fill_count" in keys
        assert "total_volume_used" in keys

    async def test_ato_water_temp_value(
        self, hass, ato_device, ato_dashboard
    ):
        """Test ATO water temperature sensor reads correct value."""
        critical_coordinator = _make_coordinator(
            {"ato": {"ato-001": ato_dashboard}, "shortcuts": []}
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [ato_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": _make_coordinator(
                {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}
            ),
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        temp_sensor = next(e for e in added_entities if e._key == "water_temperature")
        assert temp_sensor.native_value == 26.5
        assert temp_sensor.device_class == SensorDeviceClass.TEMPERATURE
        assert temp_sensor.native_unit_of_measurement == UnitOfTemperature.CELSIUS
        assert temp_sensor.state_class == SensorStateClass.MEASUREMENT

    async def test_ato_water_level_value(
        self, hass, ato_device, ato_dashboard
    ):
        """Test ATO water level sensor reads correct value."""
        critical_coordinator = _make_coordinator(
            {"ato": {"ato-001": ato_dashboard}, "shortcuts": []}
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [ato_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": _make_coordinator(
                {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}
            ),
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        level_sensor = next(e for e in added_entities if e._key == "water_level")
        assert level_sensor.native_value == 90
        assert level_sensor.native_unit_of_measurement == "%"
        assert level_sensor.state_class == SensorStateClass.MEASUREMENT

    async def test_ato_daily_fills_value(
        self, hass, ato_device, ato_dashboard
    ):
        """Test ATO daily fill count sensor reads correct value."""
        critical_coordinator = _make_coordinator(
            {"ato": {"ato-001": ato_dashboard}, "shortcuts": []}
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [ato_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": _make_coordinator(
                {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}
            ),
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        fills_sensor = next(e for e in added_entities if e._key == "daily_fill_count")
        assert fills_sensor.native_value == 3
        assert fills_sensor.state_class == SensorStateClass.TOTAL_INCREASING

    async def test_ato_total_volume_value(
        self, hass, ato_device, ato_dashboard
    ):
        """Test ATO total volume sensor reads correct value."""
        critical_coordinator = _make_coordinator(
            {"ato": {"ato-001": ato_dashboard}, "shortcuts": []}
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [ato_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": _make_coordinator(
                {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}
            ),
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        vol_sensor = next(e for e in added_entities if e._key == "total_volume_used")
        assert vol_sensor.native_value == 450.0
        assert vol_sensor.device_class == SensorDeviceClass.VOLUME
        assert vol_sensor.state_class == SensorStateClass.TOTAL_INCREASING


class TestLightSensors:
    """Tests for light sensor entities."""

    async def test_setup_creates_light_sensors(
        self, hass, light_device, light_dashboard
    ):
        """Test that async_setup_entry creates light sensor entities."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {"led-001": light_dashboard},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {},
            }
        )
        critical_coordinator = _make_coordinator(
            {"ato": {}, "shortcuts": []}
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [light_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        assert len(added_entities) == 7
        keys = {e._key for e in added_entities}
        assert "white_intensity" in keys
        assert "blue_intensity" in keys
        assert "moon_intensity" in keys
        assert "color_temperature" in keys
        assert "fan_speed" in keys
        assert "device_temperature" in keys
        assert "acclimation_progress" in keys

    async def test_light_white_intensity_value(
        self, hass, light_device, light_dashboard
    ):
        """Test light white intensity reads correct value."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {"led-001": light_dashboard},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [light_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        white_sensor = next(e for e in added_entities if e._key == "white_intensity")
        assert white_sensor.native_value == 80
        assert white_sensor.native_unit_of_measurement == "%"

    async def test_light_device_temp_value(
        self, hass, light_device, light_dashboard
    ):
        """Test light device temperature reads correct value."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {"led-001": light_dashboard},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [light_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        temp_sensor = next(
            e for e in added_entities if e._key == "device_temperature"
        )
        assert temp_sensor.native_value == 35.5
        assert temp_sensor.device_class == SensorDeviceClass.TEMPERATURE


class TestPumpSensors:
    """Tests for pump sensor entities."""

    async def test_setup_creates_per_pump_sensors(
        self, hass, pump_device, pump_dashboard
    ):
        """Test that sensor setup creates per-pump intensity and temp sensors."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {"pump-001": pump_dashboard},
                "waves": {},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [pump_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        # 2 pumps x 2 sensors each = 4
        assert len(added_entities) == 4
        keys = {e._key for e in added_entities}
        assert "pump_0_intensity" in keys
        assert "pump_0_device_temperature" in keys
        assert "pump_1_intensity" in keys
        assert "pump_1_device_temperature" in keys

    async def test_pump_intensity_values(
        self, hass, pump_device, pump_dashboard
    ):
        """Test pump intensity values match coordinator data."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {"pump-001": pump_dashboard},
                "waves": {},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [pump_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        pump0_intensity = next(
            e for e in added_entities if e._key == "pump_0_intensity"
        )
        assert pump0_intensity.native_value == 70

        pump1_intensity = next(
            e for e in added_entities if e._key == "pump_1_intensity"
        )
        assert pump1_intensity.native_value == 85


class TestWaveSensors:
    """Tests for wave sensor entities."""

    async def test_setup_creates_wave_sensors(
        self, hass, wave_device, wave_status
    ):
        """Test that sensor setup creates wave sensor entities."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {},
                "waves": {"wave-001": wave_status},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [wave_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        assert len(added_entities) == 3
        keys = {e._key for e in added_entities}
        assert "forward_intensity" in keys
        assert "reverse_intensity" in keys
        assert "program_name" in keys

    async def test_wave_values(self, hass, wave_device, wave_status):
        """Test wave sensor values match coordinator data."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {},
                "waves": {"wave-001": wave_status},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [wave_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        fwd = next(e for e in added_entities if e._key == "forward_intensity")
        assert fwd.native_value == 80

        rev = next(e for e in added_entities if e._key == "reverse_intensity")
        assert rev.native_value == 40

        prog = next(e for e in added_entities if e._key == "program_name")
        assert prog.native_value == "Pulse"


class TestMatSensors:
    """Tests for mat sensor entities."""

    async def test_setup_creates_mat_sensors(
        self, hass, mat_device, mat_config
    ):
        """Test that sensor setup creates mat sensor entities."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {"mat-001": mat_config},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [mat_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        assert len(added_entities) == 2
        keys = {e._key for e in added_entities}
        assert "rolls_remaining" in keys
        assert "daily_roll_usage" in keys

    async def test_mat_values(self, hass, mat_device, mat_config):
        """Test mat sensor values match coordinator data."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {"mat-001": mat_config},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [mat_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        rolls = next(e for e in added_entities if e._key == "rolls_remaining")
        assert rolls.native_value == 3

        daily = next(e for e in added_entities if e._key == "daily_roll_usage")
        assert daily.native_value == 1.5
        assert daily.state_class == SensorStateClass.TOTAL_INCREASING


class TestDoseSensors:
    """Tests for dose sensor entities."""

    async def test_setup_creates_per_head_sensors(
        self, hass, dose_device, dose_dashboard
    ):
        """Test that sensor setup creates per-head dose sensors."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [dose_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        # 2 heads x 5 sensors each = 10
        assert len(added_entities) == 10
        keys = {e._key for e in added_entities}
        assert "head_1_supplement_name" in keys
        assert "head_1_daily_dose_volume" in keys
        assert "head_1_total_volume_dosed" in keys
        assert "head_1_calibration_factor" in keys
        assert "head_1_next_dose_time" in keys
        assert "head_2_supplement_name" in keys

    async def test_dose_head_values(self, hass, dose_device, dose_dashboard):
        """Test dose head sensor values match coordinator data."""
        standard_coordinator = _make_coordinator(
            {
                "lights": {},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {"dose-001": dose_dashboard},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [dose_device],
            "critical_coordinator": _make_coordinator({"ato": {}, "shortcuts": []}),
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        name_sensor = next(
            e for e in added_entities if e._key == "head_1_supplement_name"
        )
        assert name_sensor.native_value == "Alkalinity"

        daily_sensor = next(
            e for e in added_entities if e._key == "head_1_daily_dose_volume"
        )
        assert daily_sensor.native_value == 25.0
        assert daily_sensor.device_class == SensorDeviceClass.VOLUME

        next_dose = next(
            e for e in added_entities if e._key == "head_1_next_dose_time"
        )
        assert next_dose.native_value == "2026-03-05T10:00:00Z"
        assert next_dose.device_class == SensorDeviceClass.TIMESTAMP


class TestMultipleDeviceTypes:
    """Tests for setups with multiple device types."""

    async def test_mixed_devices(
        self,
        hass,
        ato_device,
        light_device,
        ato_dashboard,
        light_dashboard,
    ):
        """Test setup with both ATO and light devices."""
        critical_coordinator = _make_coordinator(
            {"ato": {"ato-001": ato_dashboard}, "shortcuts": []}
        )
        standard_coordinator = _make_coordinator(
            {
                "lights": {"led-001": light_dashboard},
                "pumps": {},
                "waves": {},
                "mats": {},
                "dosers": {},
            }
        )

        entry = MagicMock()
        entry.runtime_data = {
            "devices": [ato_device, light_device],
            "critical_coordinator": critical_coordinator,
            "standard_coordinator": standard_coordinator,
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        # 4 ATO + 7 light = 11
        assert len(added_entities) == 11

    async def test_no_devices(self, hass):
        """Test setup with no devices creates no entities."""
        entry = MagicMock()
        entry.runtime_data = {
            "devices": [],
            "critical_coordinator": _make_coordinator(
                {"ato": {}, "shortcuts": []}
            ),
            "standard_coordinator": _make_coordinator(
                {"lights": {}, "pumps": {}, "waves": {}, "mats": {}, "dosers": {}}
            ),
        }

        added_entities = []

        def mock_add_entities(entities):
            added_entities.extend(entities)

        await async_setup_entry(hass, entry, mock_add_entities)

        assert len(added_entities) == 0
