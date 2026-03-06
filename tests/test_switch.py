"""Tests for ReefBeat switch entities (aquarium shortcuts)."""
import logging
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.reefbeat.api.models import (
    Aquarium,
    Shortcut,
    ShortcutType,
)
from custom_components.reefbeat.switch import (
    ReefBeatShortcutSwitch,
    async_setup_entry,
)


@pytest.fixture
def aquarium():
    """Return a test aquarium."""
    return Aquarium(uid="aq-001", name="My Reef", system_model="Reefer 350")


@pytest.fixture
def shortcuts_all_off():
    """Return shortcuts with all inactive."""
    return [
        Shortcut(shortcut_type=ShortcutType.FEED, enabled=False, code="feeding_1", name="Feed", is_default=True),
        Shortcut(shortcut_type=ShortcutType.MAINTENANCE, enabled=False, code="maintenance_1", name="Maintenance", is_default=True),
        Shortcut(shortcut_type=ShortcutType.EMERGENCY, enabled=False, code="emergency_1", name="Emergency", is_default=True),
    ]


@pytest.fixture
def shortcuts_feed_on():
    """Return shortcuts with feed active."""
    return [
        Shortcut(shortcut_type=ShortcutType.FEED, enabled=True, code="feeding_1", name="Feed", is_default=True),
        Shortcut(shortcut_type=ShortcutType.MAINTENANCE, enabled=False, code="maintenance_1", name="Maintenance", is_default=True),
        Shortcut(shortcut_type=ShortcutType.EMERGENCY, enabled=False, code="emergency_1", name="Emergency", is_default=True),
    ]


def _make_coordinator(shortcuts):
    """Create a mock coordinator with given shortcut data."""
    coordinator = MagicMock()
    coordinator.data = {"ato": {}, "shortcuts": shortcuts}
    coordinator.async_request_refresh = AsyncMock()
    return coordinator


def _make_entry(aquariums, shortcuts):
    """Create a mock config entry with aquariums and critical coordinator."""
    entry = MagicMock()
    coordinator = _make_coordinator(shortcuts)
    entry.runtime_data = {
        "devices": [],
        "aquariums": aquariums,
        "critical_coordinator": coordinator,
        "standard_coordinator": MagicMock(),
    }
    return entry


class TestSwitchCreation:
    """Tests for switch entity creation."""

    async def test_three_switches_created(self, hass, aquarium, shortcuts_all_off):
        """Test that exactly 3 switches are created for shortcuts."""
        entry = _make_entry([aquarium], shortcuts_all_off)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        assert len(added) == 3
        keys = {e._shortcut_type for e in added}
        assert keys == {ShortcutType.FEED, ShortcutType.MAINTENANCE, ShortcutType.EMERGENCY}

    async def test_unique_ids(self, hass, aquarium, shortcuts_all_off):
        """Test that unique IDs follow the expected pattern."""
        entry = _make_entry([aquarium], shortcuts_all_off)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        unique_ids = {e.unique_id for e in added}
        assert unique_ids == {
            "reefbeat_aq-001_feed",
            "reefbeat_aq-001_maintenance",
            "reefbeat_aq-001_emergency",
        }

    async def test_no_aquariums_creates_nothing(self, hass):
        """Test that no switches are created when there are no aquariums."""
        entry = _make_entry([], [])

        added = []
        await async_setup_entry(hass, entry, added.extend)

        assert len(added) == 0


class TestSwitchState:
    """Tests for switch is_on state reading."""

    async def test_is_on_false_when_inactive(self, hass, aquarium, shortcuts_all_off):
        """Test that is_on returns False when shortcut is inactive."""
        entry = _make_entry([aquarium], shortcuts_all_off)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        feed_switch = next(
            e for e in added if e._shortcut_type == ShortcutType.FEED
        )
        assert feed_switch.is_on is False

    async def test_is_on_true_when_active(self, hass, aquarium, shortcuts_feed_on):
        """Test that is_on returns True when shortcut is active."""
        entry = _make_entry([aquarium], shortcuts_feed_on)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        feed_switch = next(
            e for e in added if e._shortcut_type == ShortcutType.FEED
        )
        assert feed_switch.is_on is True

    async def test_maintenance_off(self, hass, aquarium, shortcuts_feed_on):
        """Test maintenance is off when only feed is active."""
        entry = _make_entry([aquarium], shortcuts_feed_on)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        maint_switch = next(
            e for e in added if e._shortcut_type == ShortcutType.MAINTENANCE
        )
        assert maint_switch.is_on is False


class TestSwitchTurnOnOff:
    """Tests for turn_on and turn_off calling real API."""

    async def test_turn_on_calls_start_shortcut(
        self, hass, aquarium, shortcuts_all_off
    ):
        entry = _make_entry([aquarium], shortcuts_all_off)
        coordinator = entry.runtime_data["critical_coordinator"]
        coordinator._client = AsyncMock()
        coordinator._client.start_shortcut = AsyncMock(return_value={"success": True})

        added = []
        await async_setup_entry(hass, entry, added.extend)

        feed_switch = next(e for e in added if e._shortcut_type == ShortcutType.FEED)
        await feed_switch.async_turn_on()

        coordinator._client.start_shortcut.assert_awaited_once_with("aq-001", "feeding_1")
        coordinator.async_request_refresh.assert_awaited()

    async def test_turn_off_calls_stop_shortcut(
        self, hass, aquarium, shortcuts_feed_on
    ):
        entry = _make_entry([aquarium], shortcuts_feed_on)
        coordinator = entry.runtime_data["critical_coordinator"]
        coordinator._client = AsyncMock()
        coordinator._client.stop_shortcut = AsyncMock(return_value={"success": True})

        added = []
        await async_setup_entry(hass, entry, added.extend)

        feed_switch = next(e for e in added if e._shortcut_type == ShortcutType.FEED)
        await feed_switch.async_turn_off()

        coordinator._client.stop_shortcut.assert_awaited_once_with("aq-001", "feeding_1")
        coordinator.async_request_refresh.assert_awaited()

    async def test_turn_on_no_code_logs_warning(
        self, hass, aquarium, caplog
    ):
        """When shortcut code not found, log warning and don't crash."""
        entry = _make_entry([aquarium], [])
        coordinator = entry.runtime_data["critical_coordinator"]
        coordinator.data = {"ato": {}, "shortcuts": []}

        added = []
        await async_setup_entry(hass, entry, added.extend)

        feed_switch = next(e for e in added if e._shortcut_type == ShortcutType.FEED)
        with caplog.at_level(logging.WARNING):
            await feed_switch.async_turn_on()

        assert any("No shortcut code" in msg for msg in caplog.messages)


class TestDeviceInfo:
    """Tests for virtual aquarium device registration."""

    async def test_device_info_identifiers(self, hass, aquarium, shortcuts_all_off):
        """Test that device_info uses aquarium UID as identifier."""
        entry = _make_entry([aquarium], shortcuts_all_off)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        switch = added[0]
        device_info = switch.device_info
        assert ("reefbeat", "aq-001") in device_info["identifiers"]

    async def test_device_info_name(self, hass, aquarium, shortcuts_all_off):
        """Test that device_info uses aquarium name."""
        entry = _make_entry([aquarium], shortcuts_all_off)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        switch = added[0]
        device_info = switch.device_info
        assert device_info["name"] == "My Reef"

    async def test_device_info_model(self, hass, aquarium, shortcuts_all_off):
        """Test that device_info uses aquarium model."""
        entry = _make_entry([aquarium], shortcuts_all_off)

        added = []
        await async_setup_entry(hass, entry, added.extend)

        switch = added[0]
        device_info = switch.device_info
        assert device_info["model"] == "Reefer 350"
