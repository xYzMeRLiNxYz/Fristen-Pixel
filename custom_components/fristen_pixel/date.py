"""Wann es zuletzt gemacht wurde, änderbar."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_BEREICH, DOMAIN
from .entity import FristEntity
from .zentrale import FristEntry


async def async_setup_entry(hass: HomeAssistant, entry: FristEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for k, p in z.plan.items():
        hinzu([Zuletzt(z, k, "zuletzt")], config_subentry_id=p[CONF_BEREICH])


class Zuletzt(FristEntity, DateEntity):
    """Falls das Abhaken nicht am selben Tag war."""

    plattform = "date"

    @property
    def native_value(self) -> date | None:
        """Datum."""
        return self.z.fristen[self.k].zuletzt

    async def async_set_value(self, value: date) -> None:
        """Ändern, die nächste Frist rechnet sich daraus."""
        if value > self.z.heute:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="zukunft")
        self.z.datum_aendern(self.k, value)
