"""Formulare: einmal die Uhrzeit, dann je Bereich und je Frist eins."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, ConfigSubentryFlow, SubentryFlowResult
from homeassistant.core import callback
from homeassistant.helpers import selector as sel
from homeassistant.util import dt as dt_util
import voluptuous as vol

from . import const as c


def _wahl(werte: list[str], schluessel: str | None = None, frei: bool = False) -> sel.SelectSelector:
    d = sel.SelectSelectorConfig(options=werte, mode=sel.SelectSelectorMode.DROPDOWN, custom_value=frei)
    if schluessel:
        d["translation_key"] = schluessel
    return sel.SelectSelector(d)


def _zahl(von: float, bis: float, einheit: str | None = None) -> sel.NumberSelector:
    d = sel.NumberSelectorConfig(min=von, max=bis, step=1, mode=sel.NumberSelectorMode.BOX)
    if einheit:
        d["unit_of_measurement"] = einheit
    return sel.NumberSelector(d)


KM = _zahl(0, 2000000, "km")
ALLGEMEIN = vol.Schema({vol.Required(c.CONF_UHR, default=10): _zahl(6, 20, "Uhr")})
BEREICH = vol.Schema({
    vol.Required(c.CONF_NAME): str,
    vol.Required(c.CONF_ART, default="auto"): _wahl(list(c.ARTEN), "art"),
    vol.Optional(c.CONF_KM_QUELLE): sel.EntitySelector(sel.EntitySelectorConfig(filter=[
        sel.EntityFilterSelectorConfig(domain="sensor", device_class="distance"), sel.EntityFilterSelectorConfig(domain=["input_number", "number"]),
    ])),
    vol.Optional(c.CONF_KM_STAND): KM,
})


def _frist(bereiche: dict[str, str]) -> vol.Schema:
    return vol.Schema({
        vol.Required(c.CONF_BEREICH): sel.SelectSelector(sel.SelectSelectorConfig(
            options=[sel.SelectOptionDict(value=k, label=n) for k, n in bereiche.items()], mode=sel.SelectSelectorMode.DROPDOWN
        )),
        vol.Required(c.CONF_WAS): _wahl(list(c.WAS), frei=True),
        vol.Optional(c.CONF_FAELLIG): sel.DateSelector(),
        vol.Optional(c.CONF_FAELLIG_KM): KM,
        vol.Optional(c.CONF_ABSTAND): _zahl(0, 1000),
        vol.Required(c.CONF_ZEIT, default="jahre"): _wahl(c.ZEITEN, "zeitraum"),
        vol.Optional(c.CONF_ABSTAND_KM): KM,
        vol.Required(c.CONF_MONATSENDE, default=False): sel.BooleanSelector(),
        vol.Optional(c.CONF_ZULETZT): sel.DateSelector(),
        vol.Optional(c.CONF_ZULETZT_KM): KM,
        vol.Required(c.CONF_VORHER, default=30): _zahl(0, 365, "Tage"),
        vol.Required(c.CONF_VORHER_KM, default=500): KM,
    })


def _bereich_pruefen(d: dict[str, Any]) -> dict[str, str]:
    d[c.CONF_NAME] = d[c.CONF_NAME].strip()
    return {} if d[c.CONF_NAME] else {c.CONF_NAME: "name"}


def _frist_pruefen(d: dict[str, Any], arten: dict[str, dict[str, Any]]) -> dict[str, str]:
    d[c.CONF_WAS] = d[c.CONF_WAS].strip()
    if not d[c.CONF_WAS]:
        return {c.CONF_WAS: "name"}
    if (z := d.get(c.CONF_ZULETZT)) and date.fromisoformat(z) > dt_util.now().date():
        return {c.CONF_ZULETZT: "zukunft"}
    b = arten[d[c.CONF_BEREICH]]
    if (d.get(c.CONF_FAELLIG_KM) or d.get(c.CONF_ABSTAND_KM)) and b[c.CONF_ART] not in c.MIT_KM and not b.get(c.CONF_KM_QUELLE):
        return {c.CONF_FAELLIG_KM if d.get(c.CONF_FAELLIG_KM) else c.CONF_ABSTAND_KM: "kein_km"}
    if not any(d.get(k) for k in (c.CONF_FAELLIG, c.CONF_FAELLIG_KM, c.CONF_ABSTAND, c.CONF_ABSTAND_KM)):
        return {"base": "leer"}
    return {}


def _stand(d: dict[str, Any]) -> dict[str, Any]:
    return d | {c.CONF_STAND: dt_util.utcnow().isoformat()}


class FristenFlow(ConfigFlow, domain=c.DOMAIN):
    """Uhrzeit."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Nur eine Frage."""
        if user_input is not None:
            return self.async_create_entry(title=c.NAME, data=user_input)
        return self.async_show_form(step_id="user", data_schema=ALLGEMEIN)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Andere Uhrzeit."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_and_abort(entry, data=user_input)
        return self.async_show_form(step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(ALLGEMEIN, entry.data))

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """Bereiche und Fristen."""
        return {c.BEREICH: BereichFlow, c.FRIST: FristFlow}


class BereichFlow(ConfigSubentryFlow):
    """Einen Bereich anlegen oder ändern."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Alles auf einer Seite."""
        fehler: dict[str, str] = {}
        if user_input is not None and not (fehler := _bereich_pruefen(user_input)):
            return self.async_create_entry(title=user_input[c.CONF_NAME], data=_stand(user_input))
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(BEREICH, user_input), errors=fehler)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Mit dem Kilometerstand von jetzt."""
        entry, sub, fehler = self._get_entry(), self._get_reconfigure_subentry(), {}
        if user_input is not None and not (fehler := _bereich_pruefen(user_input)):
            return self.async_update_and_abort(entry, sub, title=user_input[c.CONF_NAME], data=_stand(user_input))
        vor = user_input or dict(sub.data) | {c.CONF_NAME: sub.title}
        if user_input is None and (z := getattr(entry, "runtime_data", None)) and z.km.get(sub.subentry_id) is not None:
            vor[c.CONF_KM_STAND] = z.km[sub.subentry_id]
        return self.async_show_form(step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(BEREICH, vor), errors=fehler)


class FristFlow(ConfigSubentryFlow):
    """Eine Frist anlegen oder ändern."""

    def _bereiche(self) -> dict[str, str]:
        return {k: s.title for k, s in self._get_entry().subentries.items() if s.subentry_type == c.BEREICH}

    def _pruefen(self, d: dict[str, Any]) -> dict[str, str]:
        return _frist_pruefen(d, {k: dict(s.data) for k, s in self._get_entry().subentries.items() if s.subentry_type == c.BEREICH})

    def _titel(self, d: dict[str, Any]) -> str:
        return f"{self._bereiche()[d[c.CONF_BEREICH]]}: {d[c.CONF_WAS]}"

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Erst wenn es einen Bereich gibt."""
        if not (bereiche := self._bereiche()):
            return self.async_abort(reason="kein_bereich")
        fehler: dict[str, str] = {}
        if user_input is not None and not (fehler := self._pruefen(user_input)):
            return self.async_create_entry(title=self._titel(user_input), data=_stand(user_input))
        vor = user_input or ({c.CONF_BEREICH: next(iter(bereiche))} if len(bereiche) == 1 else {})
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(_frist(bereiche), vor), errors=fehler)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Mit dem Stand von jetzt."""
        entry, sub, fehler = self._get_entry(), self._get_reconfigure_subentry(), {}
        if user_input is not None and not (fehler := self._pruefen(user_input)):
            return self.async_update_and_abort(entry, sub, title=self._titel(user_input), data=_stand(user_input))
        vor = user_input or dict(sub.data)
        if user_input is None and (z := getattr(entry, "runtime_data", None)) and (f := z.fristen.get(sub.subentry_id)):
            vor |= {
                c.CONF_ZULETZT: f.zuletzt and f.zuletzt.isoformat(), c.CONF_ZULETZT_KM: f.zuletzt_km,
                c.CONF_FAELLIG: f.fest and f.fest.isoformat(), c.CONF_FAELLIG_KM: f.fest_km,
            }
        return self.async_show_form(
            step_id="reconfigure", errors=fehler,
            data_schema=self.add_suggested_values_to_schema(_frist(self._bereiche()), {k: v for k, v in vor.items() if v is not None}),
        )
