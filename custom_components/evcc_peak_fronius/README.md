# evcc Peak Fronius (`evcc_peak_fronius`)

Home-Assistant-Integration für Peak Shaving (Leistungstarif) mit einer
Fronius-GEN24-Batterie (z. B. BYD Battery-Box) über
[fronius_modbus](https://github.com/callifo/fronius_modbus).

> Privates Projekt, Nutzung auf eigene Gefahr: keine Gewähr, keine Haftung, siehe [LICENSE](../../LICENSE) (MIT).

Der evcc-Fork gibt die Peak-Werte vor (an/aus, erlaubte Netzleistung, SoC-Schwelle,
Netzladeleistung). Die Anforderung (normal, Netzladen, Entladesperre) setzen die
Home-Assistant-Skripte der evcc-Batteriemodi, wie im evcc-Standard. Diese Integration regelt die Batterie innerhalb
von Sekunden. Fronius regelt den Eigenverbrauch weiter selbst: die Integration
setzt nur Speichermodus, Entladegrenze und Netzladeleistung.

## Was sie tut

| Lage | Speichermodus | Entladegrenze |
|---|---|---|
| SoC über der Schwelle | `Discharge Limit` | Maximum |
| SoC unter der Schwelle | `Discharge Limit` | `Netz + Batterie − Limit`, auf 10 W aufgerundet, nie unter 0 |
| Anforderung Netzladen | `Charge from Grid` | – (Netzladeleistung, auf 10 W abgerundet) |
| Anforderung Entladesperre, Peak Shaving an | `Discharge Limit` | nur `Netz + Batterie − Limit` (Spitzen), egal welcher SoC |
| Anforderung Entladesperre, Peak Shaving aus | `Block Discharging` | – |
| Peak Shaving aus | `Auto` (nur wenn die Integration den Modus hält) | – |

- Unter der Schwelle bleibt sie, bis der SoC 2 % darüber liegt.
- Eine höhere Entladegrenze wird sofort geschrieben (bei weniger als 50 W mehr
  mit 40 W Reserve obendrauf, damit die nächsten kleinen Erhöhungen schon
  abgedeckt sind), eine niedrigere höchstens
  alle 10 s und erst ab 50 W Unterschied; insgesamt höchstens ein Schreibvorgang
  je 2 s. Nach einem eigenen Moduswechsel wird die Grenze einmal neu geschrieben.
  Ein Anzeigewert weniger als 10 W neben dem Maximum gilt als das Maximum.
  Ein fehlgeschlagener Schreibvorgang wird nach 4, 8, 16 … s (höchstens 5 min)
  wiederholt.
- Neue Messwerte werden 250 ms gesammelt und dann gemeinsam ausgewertet
  (Netz- und Batterieleistung treffen nacheinander ein).
- **Messausfall** (Netzleistung über 30 s alt oder nicht verfügbar; `nan`/`inf`
  zählen als nicht verfügbar):
  Entladegrenze auf Maximum. **Ausnahme Halten** (Anforderung Entladesperre
  oder SoC-Schwelle 100 %, so hält der Optimizer von evcc):
  dann wird nichts geändert, die Batterie bleibt wie zuletzt gesetzt, bis wieder
  gemessen wird (nur Netzladen wird beendet, `Block Discharging`). Fehlt dabei
  das Lebenszeichen von evcc, wird trotzdem freigegeben.
- **15-min-Fenster selbst rechnen** (Schalter, Standard aus): die Integration
  summiert den Bezug je Viertelstunde (:00/:15/:30/:45, Einspeisung zählt 0) und
  regelt gegen das restliche Budget statt gegen das Limit:
  `(Limit × 900 s − Bezug) / Restzeit`, nie unter 0. In den ersten und letzten 30 s
  höchstens das Limit. Nach einer Messlücke über 30 s, einem Messausfall oder einem
  Neustart gilt bis zur nächsten Viertelgrenze das Limit. evcc schreibt dann die
  Peak-Grenze statt seines Fensterwerts (Einstellung „15-min-Messung: Home Assistant“),
  sonst zählte das Fenster doppelt. Gezählt wird auch bei ausgeschaltetem
  Schalter, damit sich das Fenster vorher loggen und mit evcc vergleichen lässt.
  Sensoren der laufenden Viertelstunde (unbekannt, solange sie nicht vollständig
  gemessen ist): `window_import` (schon bezogen, kWh), `window_open` (noch offen
  bis Limit × 15 min, kWh), `window_allowed` (erlaubte Leistung für den Rest, W)
  und `window_mean` (bisheriger Mittelwert, W). Der Status-Sensor zeigt dazu
  `window_enabled`, `window_valid`, `window_start`, `window_remaining_s`,
  `window_limit_w`, `window_budget_kwh`, `window_import_kwh`, `window_open_kwh`,
  `window_mean_w`, `window_cap_w` (was das Fenster erlauben würde) und
  `window_allowed_w` (was gerade gilt, nur mit Schalter an).
- **Lebenszeichen von evcc:** evcc schreibt das Limit mindestens einmal je
  Viertelstunde (:00/:15/:30/:45), auch mit gleichem Wert; das Limit zeigt immer
  den zuletzt geschriebenen Wert. Kommt bis 2 min nach Viertelbeginn nichts,
  gibt die Integration die Batterie frei (Modus `Auto`, Status `no_evcc`). Fehlt
  der Schreibvorgang nach 1 min noch, zeigt das Limit 0, damit ältere evcc-Versionen
  neu schreiben. Beim Stopp schreibt evcc 0, dann gibt die Integration sofort
  frei. Nach einem Neustart steht das Limit auf 0, bis evcc schreibt. Der
  Status-Sensor zeigt im Attribut `limit_written_at` den letzten Schreibzeitpunkt.
  Ohne evcc gibt es kein Peak Shaving.
- Zeigt der Speichermodus nach dem Schreiben nicht den gewollten Wert, schreibt
  sie ihn alle 10 s neu und drückt nach 3 Versuchen „Reset Modbus API Control“
  (wenn ausgewählt).
- Muss derselbe Modus 6-mal geschrieben werden, ohne 2 min stehen zu bleiben
  (etwas anderes stellt ihn um, oder er wird nie angenommen), erscheint unter
  *Reparaturen* ein Hinweis, und die Abstände wachsen (20, 40, 80 … s, höchstens
  5 min). Ein anderer gewollter Modus wird weiter sofort geschrieben. Bleibt der
  Modus stehen, verschwindet der Hinweis.
- Bei jeder Freigabe steht zuerst die Entladegrenze auf Maximum (Netzladen auf 0),
  dann der Modus auf `Auto`: bleibt der Modus hängen, ist die Batterie trotzdem frei.
  Beim Stoppen wird `Auto` auch dann versucht, wenn das Freigeben der Grenze
  scheitert.
  Ein von Hand auf 0 gesetztes Limit gibt sofort frei.
- Beim Deaktivieren, Entfernen oder Stoppen von Home Assistant geht der Modus
  auf `Auto` zurück, wenn die Integration ihn hält. Das gilt auch nach einem
  Neustart.
  Beim Entfernen wird auch die gespeicherte Datei der Integration gelöscht.

## Entitäten (evcc schreibt sie)

Neue Einrichtungen bekommen die festen IDs unten (ab der Version nach 0.4.0).
Bereits vorhandene Entitäten behalten ihre ID. Wurde unter deutschem Home
Assistant eingerichtet, können sie aus den deutschen Namen gebildet sein
(z. B. `…_anforderung` statt `…_request`). Die eigenen IDs stehen unter
*Einstellungen → Geräte & Dienste → evcc Peak Fronius → Gerät*; dort in Skripten
und in evcc genau diese verwenden.

| Entität | Bedeutung |
|---|---|
| `switch.evcc_peak_fronius_peak_shaving` | Peak Shaving an/aus |
| `switch.evcc_peak_fronius_window` | 15-min-Fenster selbst rechnen (Standard aus), evcc kann ihn passend zu „15-min-Messung“ schalten |
| `sensor.evcc_peak_fronius_window_import` / `_window_open` | Fenster: schon bezogen / noch offen (kWh) |
| `sensor.evcc_peak_fronius_window_allowed` / `_window_mean` | Fenster: erlaubte Leistung für den Rest / bisheriger Mittelwert (W) |
| `number.evcc_peak_fronius_limit` | erlaubte Netzleistung im laufenden 15-min-Fenster (W), zugleich Lebenszeichen |
| `number.evcc_peak_fronius_soc_threshold` | SoC-Schwelle (Reserve, %) |
| `select.evcc_peak_fronius_request` | `normal` / `grid_charge` / `hold`, gesetzt von den Skripten der Batteriemodi |
| `number.evcc_peak_fronius_grid_charge_power` | Netzladeleistung (W) |
| `sensor.evcc_peak_fronius_status` | was gerade passiert, mit Entladeziel und Schreibvorgängen des Tages |

## Einrichtung

1. fronius_modbus einrichten, mit Web-API (lokale Rolle `customer` genügt; nötig
   für „Laden aus dem Netz“ und den Reset-Knopf), Scan-Intervall 5 s. Fronius
   empfiehlt Firmware 1.40.0 oder neuer. In der Fronius-Weboberfläche die zeitbasierte
   Batteriesteuerung ausschalten. Nicht zugleich die offizielle
   Fronius-Integration mit Modbus betreiben (nur ein Modbus-Client).
2. Diese Integration installieren: HACS → ⋮ → *Benutzerdefinierte Repositories* →
   `https://github.com/SolarPower2024/evcc-addon`, Kategorie *Integration*; oder
   `custom_components/evcc_peak_fronius` dieses Repositorys nach
   `/config/custom_components/` kopieren. Danach Home Assistant neu starten.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen →
   evcc Peak Fronius*: Netzleistung (Zähler „Power“, Bezug positiv), Batterie-
   Entladeleistung („Storage discharge power“) und Batterie-Ladeleistung („Storage
   charge power“, wird abgezogen; bei einem einzigen Sensor mit Vorzeichen leer
   lassen), SoC, Speichermodus („Storage Control Mode“), Entladegrenze,
   Netzladeleistung und optional den Knopf „Reset Modbus API Control“ wählen.
4. Die Skripte der evcc-Batteriemodi setzen nur die Anforderung, z. B. das Skript
   des Modus Halten: `select.select_option` auf
   `select.evcc_peak_fronius_request` mit `hold` (Normal: `normal`, Netzladen:
   `grid_charge`). Den Speichermodus von fronius_modbus schalten sie nicht mehr.

Hinweise zu fronius_modbus: Entladegrenze und Netzladeleistung sind dort nur im
passenden Speichermodus verfügbar; die Integration schreibt sie erst, wenn der Modus
steht. Nach einem Neustart von Home Assistant zeigt fronius_modbus „Discharge Limit“
mit 0 W als „Block Discharging“; die Integration setzt den Modus dann einmal neu.
Ab fronius_modbus 1.4 heißen die Modi intern `auto`, `discharge_limit` usw. (in der
Oberfläche übersetzt); die Integration erkennt beide Benennungen.

Bei jedem Wechsel auf `Charge from Grid` schaltet fronius_modbus über die Web-API
die Ladequellen und baut Modbus neu auf; bis zu 30 s wiederholen seine Sensoren
die letzten Werte. Die Integration behandelt diese 30 s als Messausfall: wird in
dieser Zeit gekappt, ist die Batterie frei (bei Entladesperre bleibt sie, wie sie
ist). Netzladen erreicht laut fronius_modbus
nur etwa die Hälfte der eingestellten Leistung (Grenze der Hardware).

Grenzen: Fronius kennt keinen Rückfall-Timer für die Batteriewerte. Stirbt Home
Assistant mitten in einer Kappung, bleibt die letzte Entladegrenze stehen, bis
Home Assistant wieder läuft.

## Tests

Im Wurzelordner des Repositorys (im Ordner der Integration selbst würde `select.py`
das gleichnamige Python-Modul verdecken):

```bash
pip install -r custom_components/evcc_peak_fronius/requirements-test.txt
pytest -c custom_components/evcc_peak_fronius/pyproject.toml
```

`tests/test_regelung.py` prüft die Regeln ohne Home Assistant,
`tests/test_controller.py` die Integration gegen ein nachgebautes fronius_modbus.
