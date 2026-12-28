"""Diagnose zum Herunterladen. Namen stehen nicht drin."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import CONF_BEREICH, CONF_KM_QUELLE, CONF_NAME, CONF_WAS, WAS
from .rechnen import speichern
from .zentrale import FristEntry

GEHEIM = {CONF_NAME}

NICHT_GELADEN = {"hinweis": "Die Integration ist gerade nicht geladen."}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: FristEntry) -> dict[str, Any]:
    """Alles, was man zur Fehlersuche braucht."""
    raus: dict[str, Any] = {
        "zeit": dt_util.now().isoformat(),
        "allgemein": dict(entry.data),
        "eintraege": {k: {"typ": s.subentry_type} | async_redact_data(dict(s.data), GEHEIM) for k, s in entry.subentries.items()},
    }
    for e in raus["eintraege"].values():
        if CONF_WAS in e and e[CONF_WAS] not in WAS:
            e[CONF_WAS] = "eigener Name"
    if (z := getattr(entry, "runtime_data", None)) is None:
        return raus | NICHT_GELADEN
    sensoren = {}
    for k, d in z.bereiche.items():
        if q := d.get(CONF_KM_QUELLE):
            s = hass.states.get(q)
            sensoren[k] = {"zustand": s.state, "einheit": s.attributes.get("unit_of_measurement")} if s else None
    return raus | {
        "km": z.km,
        "km_sensoren": sensoren,
        "fristen": {k: speichern(f) | {"bereich": z.plan[k][CONF_BEREICH]} for k, f in z.fristen.items()},
    }
