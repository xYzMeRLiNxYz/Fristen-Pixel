"""Rechnen ohne Home Assistant: Fristen nach Datum und Kilometern."""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

RANG = ["offen", "gut", "bald", "faellig", "ueberfaellig"]


def weiter(von: date, abstand: int, zeit: str) -> date:
    """Nächstes Datum. Der 31. rutscht in kurzen Monaten auf den letzten Tag."""
    if zeit in ("tage", "wochen"):
        return von + timedelta(days=abstand * (7 if zeit == "wochen" else 1))
    m = von.year * 12 + von.month - 1 + abstand * (12 if zeit == "jahre" else 1)
    jahr, monat = m // 12, m % 12 + 1
    return date(jahr, monat, min(von.day, monthrange(jahr, monat)[1]))


def _stufe(rest: float | None, vorher: float) -> str:
    return "offen" if rest is None else "ueberfaellig" if rest < 0 else "faellig" if rest == 0 else "bald" if rest <= vorher else "gut"


@dataclass
class Frist:
    """Fällig wird sie, sobald Datum oder Kilometer erreicht sind."""

    abstand: int | None = None
    zeit: str = "jahre"
    abstand_km: float | None = None
    monatsende: bool = False
    vorher: int = 30
    vorher_km: float = 500
    zuletzt: date | None = None
    zuletzt_km: float | None = None
    fest: date | None = None  # vorgegeben, gilt bis „Erledigt“
    fest_km: float | None = None
    gemeldet: int = 0
    km_seit: date | None = None  # seit wann die Kilometer erreicht sind
    fertig: bool = False  # einmalige Frist ist erledigt

    @property
    def faellig(self) -> date | None:
        """Bis wann?"""
        if self.fest or self.fertig:
            return None if self.fertig else self.fest
        if not (self.zuletzt and self.abstand):
            return None
        d = weiter(self.zuletzt, self.abstand, self.zeit)
        return d.replace(day=monthrange(d.year, d.month)[1]) if self.monatsende else d

    @property
    def faellig_km(self) -> float | None:
        """Bei welchem Stand?"""
        if self.fest_km is not None or self.fertig:
            return None if self.fertig else self.fest_km
        return self.zuletzt_km + self.abstand_km if self.abstand_km and self.zuletzt_km is not None else None

    def tage(self, heute: date) -> int | None:
        """Tage bis dahin, negativ wenn drüber."""
        return (f - heute).days if (f := self.faellig) else None

    def rest_km(self, km: float | None) -> float | None:
        """Kilometer bis dahin, negativ wenn drüber."""
        return round(f - km) if km is not None and (f := self.faellig_km) is not None else None

    def status(self, heute: date, km: float | None) -> str:
        """Das Dringendere zählt."""
        if self.fertig:
            return "erledigt"
        return max(_stufe(self.tage(heute), self.vorher), _stufe(self.rest_km(km), self.vorher_km), key=RANG.index)

    def erledigt(self, am: date, km: float | None) -> None:
        """Abhaken. Ohne Abstand war es einmalig."""
        self.zuletzt, self.fest, self.fest_km, self.gemeldet, self.km_seit = am, None, None, 0, None
        if km is not None:
            self.zuletzt_km = km
        self.fertig = not (self.abstand or self.abstand_km)

    def datum_aendern(self, am: date) -> None:
        """Nur das Datum nachtragen, die Kilometer bleiben."""
        self.zuletzt, self.gemeldet = am, 0
        if self.abstand:
            self.fest = None

    def melden(self, heute: date, km: float | None) -> str | None:
        """Jede Stufe einmal: bald, fällig, danach jede Woche."""
        s, r = self.status(heute, km), self.rest_km(km)
        self.km_seit = (self.km_seit or heute) if r is not None and r <= 0 else None
        stufe = {"bald": 1, "faellig": 2}.get(s, 0)
        if s == "ueberfaellig":
            drueber = max(-(self.tage(heute) or 0), (heute - self.km_seit).days if self.km_seit else 0)
            stufe = 2 + drueber // 7
        if stufe <= self.gemeldet:
            if stufe == 0:
                self.gemeldet = 0
            return None
        self.gemeldet = stufe
        return f"frist_{s}"


def tag(x: Any) -> date | None:
    """Datum aus Text."""
    try:
        return date.fromisoformat(str(x)[:10]) if x else None
    except ValueError:
        return None


LAUFEND = ("zuletzt", "zuletzt_km", "fest", "fest_km", "gemeldet", "km_seit", "fertig")
TAGE = ("zuletzt", "fest", "km_seit")


def speichern(f: Frist) -> dict[str, Any]:
    """Nur was sich im Betrieb ändert."""
    return {k: (v.isoformat() if isinstance(v := getattr(f, k), date) else v) for k in LAUFEND}


def laden(f: Frist, d: dict[str, Any]) -> None:
    """Gespeicherten Stand übernehmen."""
    for k in LAUFEND:
        setattr(f, k, tag(d[k]) if k in TAGE else d[k])
