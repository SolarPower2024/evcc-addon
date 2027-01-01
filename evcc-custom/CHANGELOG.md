# Changelog

## 0.322.0-lm1

Nothing to set up after the update, unless something reads the solar forecast
directly from evcc (first point).

- **Solar forecast in the API and MQTT:** `forecast.solar` is now the plain list
  of values. The energy per day moved to `forecast.solarDetails.days` (today is
  the first entry). Adapt Home Assistant sensors or scripts that read it. The
  export forecast sensor of this addon does not change.
- **Solar forecast adjustment:** the switch on the forecast page no longer needs
  the experimental features. When it is on, the values in the API and MQTT are
  adjusted too.
- **Grid meter failure:** running loads stay within the limits of their circuit,
  new ones do not start until the meter is back.
- **Battery grid charging:** the start also counts the load the battery covers at
  that moment, so the main circuit is not overloaded when it switches over.
- **evcc 0.322.0:** soc limits are read from more batteries (SunSpec, SMA,
  FoxESS), 7-day price forecast from spotforecast.eu, and a warning for devices
  with an outdated template. evcc no longer writes the soc limits of FoxESS
  batteries, and Deye three-phase hybrids charge from the grid through their
  time-of-use programs: check these two after the update.

## 0.321.1-lm3

Nothing to set up after the update.

- **Peak shaving, main circuit meter:** when its power stands still for 2 minutes
  while the battery moves by more than 500 W, peak shaving uses the grid meter
  until it recovers, with a warning in the log.
- **Peak shaving, soc threshold:** when its entity cannot be read or written, the
  limit still reaches the battery control. The error stays visible.
- **Grid charging:** the dialog says when the grid charge power is below 500 W.
  With a charge power entity the battery never charges then.
- **Gaps after a restart** are always filled automatically. *Lücken berechnen* in
  the Debug dialog is gone.

## 0.321.1-lm2

- **Before the update: database folder.** The addon no longer sees the Home
  Assistant folder. Check under *Configuration* that `sqlite_file` and
  `config_file` start with `/data` or `/config`. With `/homeassistant`, evcc
  would start with an empty database: move the files first.
- **Before the update, Marstek only:** the fields *Anforderung* and
  *Netzladeleistung* below Peak Shaving are gone. Let the three Home Assistant
  scripts of the battery modes set the request (`select.omnibattery_evcc_request`:
  `normal`, `hold`, `grid_charge`) and enter
  `number.omnibattery_evcc_grid_charge_power` as charge power entity below
  Batterie → Netzladen. Otherwise the battery neither holds nor charges from the grid.
- **evcc's changes up to 26 December:** the charging efficiency is learned per
  vehicle, the charging plan starts with a small margin, and failed battery
  commands are repeated. When a tariff cannot be read, the last prices stay in
  use as long as they reach. With overlapping tariff zones the last one entered
  counts. Curtailment only works with devices set up for it, no longer through
  the solar meters.
- **Heater in stages** now runs on evcc's own multi-stage heater, without
  setting it up again. A higher stage follows 1 minute after the last change at
  the earliest. The power and temperature sensor, standby power and own delay
  are gone; if you measure the heater, assign a meter to the loadpoint. A stage
  needs at least 500 W, and each switch may be used only once.
- **Grid charging** pauses when the battery reports no soc for 5 minutes. A
  battery that has to wait shows as waiting, not as charging.
- **Schnell:** the loadpoint says when it lifts the peak limit.
- **Optimizer:** soc-based grid charging also works with several charging goals.
- **Switch devices** in circuits without a meter no longer switch back and forth.
- **Energy page:** all EEG import is blue in the overview, also the part into the
  battery, and the EEG share survives an outage. The daily values are worked out
  once in the background after the first start.
- **Removed:** the capacity tariff costs (the monthly peaks stay), and in Debug
  "Ereignisliste leeren" and "Abwurfsperren aufheben".

## 0.321.1-lm1

- **To do once: grid charge power.** "Erwartete Netzladeleistung" below
  Batterie → Netzladen is gone, its value is **not** taken over. Note it before
  the update and enter it afterwards at the battery device (Konfiguration →
  battery → "Erweiterte Einstellungen anzeigen" → **Netzladeleistung**). Empty uses the maximum charge
  power, if the maximum discharge power is set too. With neither, and a meter on
  the main circuit, grid charging does not start; the card shows the reason.
- **evcc 0.321.1** and everything evcc merged up to 19 December: the limit of
  the monthly peak (Netzbezugsspitze) now comes from evcc itself and uses the
  rest of the running quarter hour, the charging plan respects the limits of the
  circuits, fixes for several vehicles and chargers.
- **Marstek:** only the request (Anforderung) is left, the choice *Ansteuerung*
  and the manual control are gone. Nothing to do if you already use *Neu*. With
  *Alt*: enter Anforderung and Netzladeleistung below Netzladen (nur Marstek)
  and switch the manual control off (needs Marstek-Steuerung 2.0.1). A missing
  entity is now logged.
- **Debug:** "Einspeisung neu berechnen" is gone, "Lücken berechnen" stays.

## 0.321.0-lm1

- **evcc 0.321.0.** New time zone setting in the site settings: repeating plans
  and all times in the ui follow it; check it once after the update.
- **Autarkie replaces the green share:** EEG import counts like PV, battery
  energy charged from the grid no longer does. In the api and MQTT
  `greenShareHome`/`greenShareLoadpoints` are now
  `autarkyHome`/`autarkyLoadpoints`; rename them if you use them.
- **Energy overview:** "Eigenverbrauch" is now split into "Direktverbrauch" and
  "Batterieladung".
- **Battery price** comes from evcc, including the EEG share. The Mischpreis
  sensor is optional; if one is entered it still takes precedence.
- **Battery grid charging** is now checked by evcc at the main circuit, which
  needs a meter for that. The battery's own circuit and priority are gone, and
  limits of sub-circuits no longer apply to it. Check the battery's phases under
  Netzladen: single-phase batteries need 1 (default 3).
- **Grid charging card** shows why the battery is not charging right now.
- **Absences and trips** follow the time zone of the instance.

## 0.320.0-lm10

- **Marstek: new setting "Ansteuerung"** below Netzladen (nur Marstek):
  *Alt* (manual control, default = as before) or *Neu* (request like the
  Fronius integration, needs Marstek-Steuerung 2.0.1). With *Neu* evcc writes
  the request (normal / grid_charge / hold) and the grid charge power instead
  of the manual control; enter `select.omnibattery_evcc_request` and
  `number.omnibattery_evcc_grid_charge_power`. Switch back to *Alt* at any time.
- **15-min-Messung: Home Assistant** now writes the peak limit exactly (a limit
  of e.g. 6900 instead of 7000 W no longer stays). Nothing to do.

## 0.320.0-lm9

- **Peak shaving: new setting "15-min-Messung"** (evcc or Home Assistant,
  default evcc = as before). With Home Assistant the battery controller in HA
  computes the quarter-hour window and evcc writes only the limit. Nothing to
  do unless your HA controller computes the window itself.
- **Absences and trips** now have their own window, opened from Mehr ›
  Fahrzeuge (fields "Fahrten" and "km → %") or from the charging plan. The
  optimizer shows the battery charge after the trips. Your entries stay.
- **Debug:** "Einspeisung löschen" is gone; "Einspeisung neu berechnen" and
  "Lücken berechnen" stay. The data exchange of the test version (take over /
  give back) is gone as well.

## 0.320.0-lm8

- **New: absences and trips** per vehicle, in the charging plan dialog and the
  vehicle settings: when the car is away, optionally with a distance in km. The
  car then leaves with enough charge for the trip plus a reserve. Without
  entries nothing changes.
- **Home consumption forecast:** the own choices "Nach Wochentag" and
  "Manuell (Lastprofil)" are gone, evcc forecasts as in the original. An
  uploaded load profile is no longer used. Nothing to do.
- **Energy page:** "Hausverbrauch" in the energy flow is no longer cut off on
  phones; the EEG import shows at once for month and year.

## 0.320.0-lm7

- **Snow on PV:** detection is now on by default and also turns on when the
  plant delivers far less than forecast in frost after snowfall. The choice on
  the forecast page is gone; it only shows a hint while snow is detected. To
  override: Konfiguration → System → Debug → **Schnee auf PV** (buttons
  "Schnee liegt" / "Kein Schnee", switch "Automatische Erkennung").
- **Energy page colours:** tap the colour dot in a legend to change the colour
  of PV, battery, grid, feed-in, grid charging and EEG import. Applies on all
  pages, empty = default.
- **Energy page:** tapping a legend entry shows it alone; small grid-charging
  and feed-in values are hidden; "Verbrauch" is now "Hausverbrauch" (without
  the wallbox); a hint shows if grid-charging or EEG values could not be loaded.
- **Energy flow:** the EEG import is its own blue source.
- **Gap filling:** no longer computes a wrong home consumption after a restart
  when the PV of the day before is missing.

## 0.320.0-lm6

- **Energy page:** charging the home battery from the grid shows as its own
  orange part of the grid import, in the overview, the grid card, "Verwendung"
  and "Energiefluss".
- **Energy page with an EEG import (EEG-Bezug):** the overview splits
  "Eigenverbrauch" into your own PV and the EEG import in blue, as the rings do.
  The rings now show the EEG import also for times before the EEG price was set
  (the savings still use the price only where one is stored). Nothing to do.
- **Statistics gaps:** after a restart the missing quarter hours are filled
  automatically instead of one big bar after a hole. For the past: Konfiguration
  → System → Debug → **Lücken berechnen**. On by default.
- **Snow on PV:** while on, the solar forecast in the energy overview also
  counts as 0.

## 0.320.0-lm5

- **Peak limit and heaters:** a heater (or another integrated device) in mode
  "Fast" no longer lifts the monthly peak limit for the whole house. It runs at
  full power and is throttled stage by stage at a peak, in the order of the load
  management priorities. A vehicle in "Fast" still lifts the limit. Nothing to do.
- **BYD (evcc Peak Fronius):** evcc writes the limit to the integration at least
  once per quarter hour as its sign of life; a higher limit is only written when
  the demand comes close to it. Update the integration evcc Peak Fronius to 0.3.0
  in HACS together with this version.

## 0.320.0-lm4

- **Peak shaving:** the battery limit and the peak statistics use the same
  monthly peak as evcc (completed quarter hours only). The limit now sits at
  most 10 W below the monthly peak instead of up to 100 W, so the battery no
  longer covers quarter hours that save nothing.
- **Statistics:** a one-time correction on the first start sets a known meter
  jump in the grid feed-in statistics to 0 (the log shows "history: repaired"
  once). Other data stays as it is. Nothing to do.

## 0.320.0-lm3

- **EEG card:** the tariff card "Einspeisevergütung EEG" is replaced by the card
  **EEG** with a counter and a price for both EEG export and EEG import. Enter
  the EEG price again after the update.
- **Energy page:** the summary shows the EEG split (EEG export, EEG import,
  own PV only, savings with the EEG import price); the legend dot sits on the
  first line of a wrapped label on phones.
- **EEG prices everywhere:** charging sessions and costs per consumer value EEG
  import at its price; new optional **Hausakku → Mischpreis** in the EEG card
  values energy from the home battery at a price from Home Assistant.
- **Optimizer:** plans the feed-in at a blended price from the EEG share of the
  last 28 days, never above the grid price (also with different price rasters).

## 0.320.0-lm2

- **Energy page:** the EEG figures (EEG revenue, EEG import) now belong to the
  period shown; after paging they showed the previous period.
- **Optimizer with late charging:** the late charging window is capped to the
  circuit limits, and the charging planner no longer counts it as home
  consumption, so plans no longer reckon with too little charging power.
- **Battery mode via the API:** automations that set the battery mode to
  `hold` through the evcc API have to use `holddischarge` since 0.320.
  Mode scripts in Home Assistant are not affected.

## 0.320.0-lm1

- **evcc 0.320:** improved optimizer (holds the battery more selectively, late
  charging, follows PV surplus better), redesigned energy page, notifications
  with a log area, sturdier circuits when a meter hangs. Battery mode "hold" is
  now called "holddischarge"; your Home Assistant scripts keep working.
- **Database:** the first start rebuilds the energy table once and takes a bit
  longer. Keep "Create backup" ticked when updating: going back to an older
  version with the same database is not possible afterwards.
- **MQTT:** evcc now uses MQTT 5; an MQTT broker that only speaks MQTT 3 can no
  longer connect.
- **Fixes:** Debug → Einspeisung löschen / neu berechnen and giving data back
  from the test version now also refresh the month and year views; the EEG
  revenue tile switches the grid chart to feed-in.

## 0.319.1-lm1

- **evcc 0.319.1:** fixes in the device templates for the Open-Meteo tariff
  (empty values) and the Huawei SmartLogger. Nothing to do.

## 0.319.0-lm5

- **Charging plans:** the planner now takes the peak limit, the circuit limits
  and the home consumption into account and starts plans early enough. Before,
  it assumed full charger power and could finish late when the peak limit
  slowed charging down.
- **Battery grid charging by SoC:** a hint appears when the stop SoC lies above
  the peak shaving reserve.
- **Debug → Einspeisung neu berechnen:** quarter hours without stored home
  consumption are now also capped to production plus battery discharge.

## 0.319.0-lm4

- **Debug:** new action **Einspeisung neu berechnen** under Konfiguration →
  System → **Debug**: recalculates the feed-in of past days from production,
  battery, grid import and consumption, for example after a wrong export
  sensor. **Prüfen** shows old and new feed-in and revenue first; quarter hours
  without stored home consumption stay unchanged. Needs the admin password and
  cannot be undone, download a backup first.

## 0.319.0-lm3

- **Debug:** new section under Konfiguration → System → **Debug** to correct
  wrong measurements: reset the peak of the month (the limit starts again from
  the configured value), set the feed-in of past days to 0 kWh (revenue follows,
  with a preview, needs the admin password, cannot be undone - download a
  backup first), clear the load management events and lift the shed guard
  locks.
- **Mehr → Peak Shaving:** **Letzte Eingriffe** also shows when a load shed by
  load management is switched on again.
- **Log file:** the Log-Datei dialog lists the files with date and size and
  downloads each one (today as text, older days as .log.gz).
- The warnings "current mismatch" for a heater in stages and "poll mode" when
  all vehicles come from Home Assistant are gone.

## 0.319.0-lm2

- **Starting loads:** load management keeps the current or power just granted to
  a load reserved for up to 1 minute until it draws it (a car needs up to a
  minute to start). A second load, for example a heater, no longer switches into
  the same gap and overloads the fuse. Also applies when a wallbox is raised.
  Nothing to do; setting the **Abwurfschutz** for heaters and wallboxes is
  recommended.
- **Peak shaving:** a changed peak limit applies to the running quarter hour at
  once.
- Battery grid charging restarts reliably after the circuit stopped it.
- **Removed settings:** Peak Shaving **Energiezähler Netzbezug** (set the energy
  counter on the main circuit's meter instead), the **Leistungstarif** entry,
  **Erweitert → Vorgabe ignoriert nach** (fixed at 3 cycles) and
  **Schreib-Toleranz**. Values set there are dropped. Loadpoints defined in a
  yaml file must not contain `lmpriority` anymore.

## 0.319.0-lm1

- Based on evcc 0.319.0 plus later evcc changes (new chargers and heat pumps,
  tariffs, optimizer improvements).
- **Split grid price:** a new grid tariff starts with **Fester Preis
  (aufgeteilt)**: energy price, grid fee and levies, optional sales tax (empty =
  amounts are gross). Zones change only the grid fee, as a new value or minus a
  percentage, also across midnight. The plain fixed price stays available,
  existing tariffs are unchanged.
- **Mehr → Lastmanagement (Peak)** and its on/off switch are gone. The loads with
  their state and the latest load management actions are now in **Mehr → Peak
  Shaving** (called **Lastmanagement** without peak shaving). Circuits always
  limit with their configured values. A switch left on "off" is removed at start,
  so the configured limits apply again.
- **Erweitert:** "Stromkreis Lastmanagement (Peak)", "Grenze = Peak-Shaving-Grenze"
  and the peak shaving budget cap are gone (cap fixed at 2 × limit). To keep loads
  below the peak limit, set the **Netzbezugsspitze** (Externe Begrenzung →
  Statische Limits).

Older versions: CHANGELOG-archive.md in this folder.
