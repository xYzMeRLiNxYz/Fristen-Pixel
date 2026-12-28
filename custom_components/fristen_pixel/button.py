"""Abhaken."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_BEREICH
from .entity import FristEntity
from .zentrale import FristEntry


async def async_setup_entry(hass: HomeAssistant, entry: FristEntry, hinzu: AddConfigEntryEntitiesCallback) -> None:
    """Anlegen."""
    z = entry.runtime_data
    for k, p in z.plan.items():
        hinzu([Erledigt(z, k, "erledigt")], config_subentry_id=p[CONF_BEREICH])


class Erledigt(FristEntity, ButtonEntity):
    """Heute gemacht."""

    plattform = "button"

    async def async_press(self) -> None:
        """Abhaken."""
        self.z.erledigt(self.k)
