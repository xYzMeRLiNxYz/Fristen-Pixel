"""Gemeinsames aller Entitäten."""

from __future__ import annotations

from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.util import slugify

from .const import CONF_ART, CONF_BEREICH, CONF_NAME, CONF_WAS, DOMAIN, NAME, WAS
from .zentrale import Zentrale


class BereichEntity(Entity):
    """Hängt an einem Bereich."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    plattform: str

    def __init__(self, z: Zentrale, b: str, schluessel: str) -> None:
        """Name und Kennung."""
        self.z, self.b = z, b
        d = z.bereiche[b]
        self.entity_id = f"{self.plattform}.frist_{slugify(d[CONF_NAME])}_{schluessel}"
        self._attr_translation_key = schluessel
        self._attr_unique_id = f"{b}_{schluessel}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, b)}, name=d[CONF_NAME], manufacturer=NAME, model=d[CONF_ART].capitalize())

    async def async_added_to_hass(self) -> None:
        """Zuhören."""
        await super().async_added_to_hass()
        self.async_on_remove(self.z.zuhoeren(self.b, self._los))

    @callback
    def _los(self, art: str | None, daten: dict[str, Any]) -> None:
        if art is None:
            self.async_write_ha_state()


class FristEntity(BereichEntity):
    """Eine Frist, hängt am Gerät ihres Bereichs."""

    def __init__(self, z: Zentrale, k: str, schluessel: str) -> None:
        """Name kommt von der Frist."""
        p = z.plan[k]
        super().__init__(z, p[CONF_BEREICH], schluessel)
        self.k = k
        self.entity_id = f"{self.plattform}.frist_{slugify(z.bereiche[self.b][CONF_NAME])}_{slugify(p[CONF_WAS])}_{schluessel}"
        self._attr_unique_id = f"{k}_{schluessel}"
        self._attr_translation_placeholders = {"frist": p[CONF_WAS]}
        self._attr_icon = WAS.get(p[CONF_WAS], "mdi:calendar-clock")
