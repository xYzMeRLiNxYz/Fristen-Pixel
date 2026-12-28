"""Kilometerstand für Fahrzeuge ohne Sensor."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import BereichEntity
from .zentrale import FristEntry


async def async_setup_entry(hass: HomeAssistant, entry: FristEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for b in z.bereiche:
        if z.km_von_hand(b):
            hinzu([Kilometer(z, b, "km")], config_subentry_id=b)


class Kilometer(BereichEntity, NumberEntity):
    """Vom Tacho."""

    plattform = "number"
    _attr_icon = "mdi:counter"
    _attr_mode = NumberMode.BOX
    _attr_device_class = NumberDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS
    _attr_native_min_value = 0
    _attr_native_max_value = 2000000
    _attr_native_step = 1

    @property
    def native_value(self) -> float | None:
        """Stand."""
        return self.z.km[self.b]

    async def async_set_native_value(self, value: float) -> None:
        """Eintragen."""
        self.z.km_setzen(self.b, value)
