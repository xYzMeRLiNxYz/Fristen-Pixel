"""Was man sieht."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ARTEN, CONF_ABSTAND_KM, CONF_ART, CONF_BEREICH, CONF_FAELLIG_KM
from .entity import BereichEntity, FristEntity
from .zentrale import FristEntry


async def async_setup_entry(hass: HomeAssistant, entry: FristEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for b in z.bereiche:
        hinzu([Status(z, b, "status")], config_subentry_id=b)
    for k, p in z.plan.items():
        neu: list[SensorEntity] = [Faellig(z, k, "faellig")]
        if p.get(CONF_ABSTAND_KM) or p.get(CONF_FAELLIG_KM):
            neu.append(RestKm(z, k, "rest_km"))
        hinzu(neu, config_subentry_id=p[CONF_BEREICH])


class Status(BereichEntity, SensorEntity):
    """Das Dringendste, dazu alles für die Kachel."""

    plattform = "sensor"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["gut", "bald", "faellig"]
    _unrecorded_attributes = frozenset({"art", "name", "km", "km_id", "km_von_hand", "fristen"})

    @property
    def icon(self) -> str:
        """Je Art."""
        return ARTEN[self.z.bereiche[self.b][CONF_ART]]

    @property
    def native_value(self) -> str:
        """Stand."""
        return self.z.status(self.b)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Für die Kachel."""
        return self.z.bild(self.b)


class Faellig(FristEntity, SensorEntity):
    """Datum."""

    plattform = "sensor"
    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"tage"})

    @property
    def native_value(self) -> date | None:
        """Bis wann?"""
        return self.z.fristen[self.k].faellig

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Wie dringend?"""
        return {"status": self.z.status_von(self.k), "tage": self.z.fristen[self.k].tage(self.z.heute)}


class RestKm(FristEntity, SensorEntity):
    """Kilometer bis dahin."""

    plattform = "sensor"
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS

    @property
    def native_value(self) -> float | None:
        """Negativ wenn drüber."""
        return self.z.fristen[self.k].rest_km(self.z.km[self.b])
