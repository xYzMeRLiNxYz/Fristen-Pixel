"""Feste Werte."""

DOMAIN = "fristen_pixel"
NAME = "Fristen Pixel"
BEREICH = "bereich"
FRIST = "frist"

CONF_UHR = "melden_ab"
CONF_NAME = "name"
CONF_ART = "art"
CONF_KM_QUELLE = "km_sensor"
CONF_KM_STAND = "km_stand"

CONF_BEREICH = "bereich"
CONF_WAS = "was"
CONF_FAELLIG = "faellig"
CONF_FAELLIG_KM = "faellig_km"
CONF_ABSTAND = "abstand"
CONF_ZEIT = "zeitraum"
CONF_ABSTAND_KM = "abstand_km"
CONF_MONATSENDE = "monatsende"
CONF_ZULETZT = "zuletzt"
CONF_ZULETZT_KM = "zuletzt_km"
CONF_VORHER = "vorher_tage"
CONF_VORHER_KM = "vorher_km"
# Wann das Formular gespeichert wurde. Nur dann gelten die Werte daraus, sonst zählt der laufende Stand.
CONF_STAND = "stand"

ARTEN = {"auto": "mdi:car", "motorrad": "mdi:motorbike", "haushalt": "mdi:home", "dokumente": "mdi:file-document-outline", "sonstiges": "mdi:calendar-check"}
MIT_KM = ("auto", "motorrad")
ZEITEN = ["tage", "wochen", "monate", "jahre"]
WAS = {
    "TÜV": "mdi:shield-check", "Service": "mdi:wrench", "Ölwechsel": "mdi:oil", "Reifen": "mdi:tire", "Kette": "mdi:link-variant",
    "Versicherung": "mdi:umbrella", "Kündigungsfrist": "mdi:file-sign", "Garantie": "mdi:certificate", "Ausweis": "mdi:card-account-details",
    "Rauchmelder": "mdi:smoke-detector",
}
MELDUNGEN = ["frist_bald", "frist_faellig", "frist_ueberfaellig"]
