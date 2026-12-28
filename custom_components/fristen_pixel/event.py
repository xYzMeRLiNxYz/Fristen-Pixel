"""Meldungen, zum Beispiel für einen Push."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MELDUNGEN
from .entity import BereichEntity
from .zentrale import FristEntry


async def async_setup_entry(hass: HomeAssistant, entry: FristEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for b in z.bereiche:
        hinzu([Meldung(z, b, "meldung")], config_subentry_id=b)


class Meldung(BereichEntity, EventEntity):
    """Eine Frist steht an."""

    plattform = "event"
    _attr_icon = "mdi:bell-ring-outline"
    _attr_event_types = MELDUNGEN

    @callback
    def _los(self, art: str | None, daten: dict[str, Any]) -> None:
        if art is not None:
            self._trigger_event(art, daten)
            self.async_write_ha_state()
