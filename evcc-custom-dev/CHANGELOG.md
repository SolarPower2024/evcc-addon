# Changelog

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

## 0.319.1-master-dev1

- **Test version with the current evcc development state** (not yet released by
  evcc) on top of 0.319.1-lm1. Main changes from evcc: redesigned energy page
  (summary, daily calendar view), a single missing quarter hour is filled from
  its neighbors, battery mode "hold" is now called "holddischarge" (same
  number, scripts keep working), new optimizer options.
- Test only: do **not** give data back to evcc custom with this version, the
  database layout differs from the released version.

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

## 0.319.0-lm5-dev1

- **Debug → Testversion:** take over the data of evcc custom (devices, settings,
  history) and give back what was recorded here (charging sessions, energy
  statistics, peak values; devices and settings optional). Only while evcc
  custom is stopped; a backup of its database is made first. The add-on now
  reads the add-on folders and may restart itself.

## 0.319.0-lm4

- First version: the same as evcc custom 0.319.0-lm4, with its own database and
  manual start, for testing new functions before they reach evcc custom.
