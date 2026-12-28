# Fristen Pixel 1.1.0

Erinnert an alles mit Ablaufdatum: TÜV, Service, Reifen, Verträge, Garantien, Rauchmelder. Nach Datum, nach Kilometern oder nach beidem.
Läuft komplett lokal und braucht keine Zusatzpakete.

## Einbauen
1. Im Marketplace (früher HACS) `https://github.com/xYzMeRLiNxYz/Fristen-Pixel` als eigenes Repository hinzufügen, Kategorie Integration, und herunterladen.
   Von Hand geht es auch: Ordner `fristen_pixel` nach `/config/custom_components/` kopieren.
2. Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Fristen Pixel“.
4. Erst „Bereich hinzufügen“ (zum Beispiel ein Fahrzeug oder „Verträge“), danach „Frist hinzufügen“.

## Gut zu wissen
- **Abstände:** Es gibt absichtlich keine Vorgaben. Bitte nach Serviceheft, Plakette oder Vertrag eintragen.
- **Einmalig oder wiederkehrend:** Ohne Abstand ist eine Frist nach „Erledigt“ abgeschlossen, mit Abstand rechnet sie sich neu.
- **Datum und Kilometer:** Was zuerst erreicht ist, zählt.
- **Monatsende:** Zum Beispiel für den TÜV, die Plakette gilt bis zum Ende des Monats.
- **Kilometerstand:** Aus einem Sensor oder bei Auto und Motorrad von Hand. Fällt der Sensor aus, gilt der letzte Wert weiter.
- **Bereich gelöscht:** Seine Fristen werden mit gelöscht.

## Für Automationen
`event.frist_<bereich>_meldung` mit `frist_bald`, `frist_faellig` und `frist_ueberfaellig` (danach jede Woche).
Dabei stehen `bereich`, `frist`, `faellig`, `tage`, `faellig_km`, `rest_km` und `knopf` (der Knopf zum Abhaken).

## Fehlersuche
Bei der Integration unter ⋮ „Diagnose herunterladen“. Drin stehen Einstellungen, Kilometer und Stand, aber keine eigenen Namen.

## Lizenz
MIT, siehe `LICENSE`.
