"""Führt Buch über die Fristen."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from math import isfinite
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfLength
from homeassistant.core import CoreState, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import DistanceConverter

from . import const as c
from .rechnen import Frist, laden, speichern, tag

BIS_UHR = 21
WARTEN = 15

type FristEntry = ConfigEntry[Zentrale]


def ablage(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Wo der Stand liegt."""
    return Store(hass, 1, f"{c.DOMAIN}.{entry_id}", private=True)


def kilometer(s: State | None) -> float | None:
    """Kilometerstand, None wenn gerade nichts Brauchbares da ist."""
    try:
        wert = float(s.state)  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        return None
    if not isfinite(wert) or wert <= 0:
        return None
    einheit = s.attributes.get("unit_of_measurement")  # type: ignore[union-attr]
    return DistanceConverter.convert(wert, einheit, UnitOfLength.KILOMETERS) if einheit in DistanceConverter.VALID_UNITS else wert


class Zentrale:
    """Eine je Einrichtung."""

    def __init__(self, hass: HomeAssistant, entry: FristEntry) -> None:
        """Bereiche und Fristen aus den Formularen."""
        self.hass, self.entry = hass, entry
        self._ablage = ablage(hass, entry.entry_id)
        self.bereiche = {k: dict(s.data) | {c.CONF_NAME: s.title} for k, s in entry.subentries.items() if s.subentry_type == c.BEREICH}
        self.plan = {
            k: dict(s.data) for k, s in entry.subentries.items() if s.subentry_type == c.FRIST and s.data[c.CONF_BEREICH] in self.bereiche
        }
        self.fristen: dict[str, Frist] = {}
        self.km: dict[str, float | None] = {}
        self._hoerer: dict[str, list[Callable[[str | None, dict[str, Any]], None]]] = {}

    @property
    def heute(self) -> date:
        """Heute hier."""
        return dt_util.now().date()

    def km_von_hand(self, b: str) -> bool:
        """Fahrzeug ohne Sensor: Der Stand wird eingetragen."""
        d = self.bereiche[b]
        return d[c.CONF_ART] in c.MIT_KM and not d.get(c.CONF_KM_QUELLE)

    async def starten(self) -> None:
        """Alten Stand holen und zuhören."""
        alt = await self._ablage.async_load() or {}
        for k, d in self.bereiche.items():
            a = alt.get("km", {}).get(k, {})
            von_hand = self.km_von_hand(k)
            if von_hand and a.get("stand") != d[c.CONF_STAND]:
                self.km[k] = d.get(c.CONF_KM_STAND)
            else:
                # Beim Sensor überbrückt der letzte Wert, bis er wieder da ist
                self.km[k] = a.get("km") if von_hand else kilometer(self._quelle(k)) or a.get("km")
        for k, d in self.plan.items():
            f = Frist(
                int(d[c.CONF_ABSTAND]) if d.get(c.CONF_ABSTAND) else None, d[c.CONF_ZEIT], d.get(c.CONF_ABSTAND_KM) or None,
                d[c.CONF_MONATSENDE], int(d[c.CONF_VORHER]), d[c.CONF_VORHER_KM],
                tag(d.get(c.CONF_ZULETZT)), d.get(c.CONF_ZULETZT_KM), tag(d.get(c.CONF_FAELLIG)), d.get(c.CONF_FAELLIG_KM) or None,
            )
            if (a := alt.get("fristen", {}).get(k)) and a["stand"] == d[c.CONF_STAND]:
                laden(f, a)
            self.fristen[k] = f
        quellen = {d[c.CONF_KM_QUELLE] for d in self.bereiche.values() if d.get(c.CONF_KM_QUELLE)}
        ab = self.entry.async_on_unload
        ab(async_track_state_change_event(self.hass, list(quellen), self._gefahren))
        ab(async_track_time_change(self.hass, self._stunde, minute=0, second=5))
        await self.sichern()

    @callback
    def melden(self) -> None:
        """Kurz nach dem Start zum ersten Mal, danach stündlich."""
        self.entry.async_on_unload(async_at_started(self.hass, self._nach_start))

    @callback
    def _nach_start(self, hass: HomeAssistant) -> None:
        # HA legt die Entitäten erst nach dem Einrichten an, so lange hört noch niemand zu
        self.entry.async_on_unload(async_call_later(hass, WARTEN, self._stunde))

    async def sichern(self) -> None:
        """Stand ablegen."""
        await self._ablage.async_save({
            "fristen": {k: speichern(f) | {"stand": self.plan[k][c.CONF_STAND]} for k, f in self.fristen.items()},
            "km": {k: {"km": v, "stand": self.bereiche[k][c.CONF_STAND]} for k, v in self.km.items()},
        })

    def _quelle(self, b: str) -> State | None:
        return self.hass.states.get(e) if (e := self.bereiche[b].get(c.CONF_KM_QUELLE)) else None

    # ---- Zuhören

    @callback
    def zuhoeren(self, b: str, wer: Callable[[str | None, dict[str, Any]], None]) -> Callable[[], None]:
        """Bei Änderungen (None) und Meldungen Bescheid bekommen."""
        self._hoerer.setdefault(b, []).append(wer)
        return lambda: self._hoerer[b].remove(wer)

    @callback
    def _bescheid(self, b: str, art: str | None = None, daten: dict[str, Any] | None = None) -> None:
        for wer in list(self._hoerer.get(b, [])):
            wer(art, daten or {})

    @callback
    def _geaendert(self, b: str) -> None:
        self.entry.async_create_task(self.hass, self.sichern(), "sichern")
        self._bescheid(b)

    @callback
    def _gefahren(self, ereignis: Event[EventStateChangedData]) -> None:
        if (km := kilometer(ereignis.data["new_state"])) is None:
            return
        for b, d in self.bereiche.items():
            if d.get(c.CONF_KM_QUELLE) == ereignis.data["entity_id"] and self.km[b] != km:
                self.km[b] = km
                self._geaendert(b)

    @callback
    def _stunde(self, jetzt: datetime) -> None:
        """Stündlich, damit nach einem Neustart nichts verloren geht. Nachts ist Ruhe."""
        melden = int(self.entry.data.get(c.CONF_UHR, 10)) <= dt_util.now().hour < BIS_UHR and self.hass.state is CoreState.running
        for k, f in self.fristen.items():
            b = self.plan[k][c.CONF_BEREICH]
            # Beim Neuladen hört kurz niemand zu, dann erst beim nächsten Mal abhaken
            if melden and self._hoerer.get(b) and (art := f.melden(self.heute, self.km[b])):
                self._bescheid(b, art, {"bereich": self.bereiche[b][c.CONF_NAME], "frist": self.plan[k][c.CONF_WAS]} | self._daten(k))
        for b in self.bereiche:
            self._bescheid(b)
        self.entry.async_create_task(self.hass, self.sichern(), "sichern")

    # ---- Bedienen

    @callback
    def erledigt(self, k: str) -> None:
        """Heute abhaken."""
        b = self.plan[k][c.CONF_BEREICH]
        self.fristen[k].erledigt(self.heute, self.km[b])
        self._geaendert(b)

    @callback
    def datum_aendern(self, k: str, am: date) -> None:
        """Datum nachtragen."""
        self.fristen[k].datum_aendern(am)
        self._geaendert(self.plan[k][c.CONF_BEREICH])

    @callback
    def km_setzen(self, b: str, km: float) -> None:
        """Von Hand."""
        self.km[b] = km
        self._geaendert(b)

    # ---- Anzeigen

    def status_von(self, k: str) -> str:
        """Einer Frist."""
        return self.fristen[k].status(self.heute, self.km[self.plan[k][c.CONF_BEREICH]])

    def _daten(self, k: str) -> dict[str, Any]:
        f, km = self.fristen[k], self.km[self.plan[k][c.CONF_BEREICH]]
        return {
            "status": self.status_von(k), "faellig": f.faellig and f.faellig.isoformat(), "tage": f.tage(self.heute),
            "faellig_km": f.faellig_km, "rest_km": f.rest_km(km),
            "knopf": er.async_get(self.hass).async_get_entity_id("button", c.DOMAIN, f"{k}_erledigt"),
        }

    def status(self, b: str) -> str:
        """Das Dringendste zählt."""
        alle = {self.status_von(k) for k, p in self.plan.items() if p[c.CONF_BEREICH] == b}
        return "faellig" if alle & {"faellig", "ueberfaellig"} else "bald" if "bald" in alle else "gut"

    def bild(self, b: str) -> dict[str, Any]:
        """Alles für die Kachel, Dringendes zuerst."""
        d = self.bereiche[b]
        rang = {"ueberfaellig": 0, "faellig": 1, "bald": 2, "gut": 3, "offen": 4, "erledigt": 5}
        liste = [{"name": p[c.CONF_WAS]} | self._daten(k) for k, p in self.plan.items() if p[c.CONF_BEREICH] == b]
        km_id = d.get(c.CONF_KM_QUELLE) or er.async_get(self.hass).async_get_entity_id("number", c.DOMAIN, f"{b}_km")
        return {
            "art": d[c.CONF_ART], "name": d[c.CONF_NAME], "km": self.km[b], "km_id": km_id, "km_von_hand": self.km_von_hand(b),
            "fristen": sorted(liste, key=lambda x: (rang[x["status"]], x["tage"] is None, x["tage"] or 0, x["name"])),
        }
