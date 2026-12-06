# Changelog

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

## 0.318.2-lm4

- **Mehr → Peak Shaving** now shows what peak shaving does with the battery and
  why (Marstek and BYD): a tile with the current situation, the quarter hour, the
  month's peak and the events of the last 7 days. Nothing to do.
- The monthly statistics with the capacity cost (Leistungspreis) are no longer
  shown; evcc keeps recording them.

## 0.318.2-lm3

- Peak shaving: below the reserve the battery is now also held while a vehicle
  fast charges, follows a plan or charges to its min soc, if **Entladesperre**
  (battery discharge control) is on. Your battery mode scripts run as above the
  reserve; peaks are still covered, the reserve is no longer drained into the car.
  Nothing to do. Not with the optimizer in automatic mode.

## 0.318.2-lm2

- Peak shaving has one limit now: the **Netzbezugsspitze** (Externe Begrenzung →
  Statische Limits), which also limits the loads on the main circuit. The value on
  the Hausbatterie page opens that dialog instead of a drop-down.
- **Follow the Peak** and its buffer are gone: above the limit, the month's highest
  quarter hour always counts as the limit, for the battery and for the loads.
- On the first start an existing limit is taken over if no Netzbezugsspitze is set
  and peak shaving is on. An existing Netzbezugsspitze stays: check the value on the
  Hausbatterie page. Without a limit the battery holds no reserve, the page warns.

## 0.318.2-lm1

- Based on evcc 0.318.2 and evcc's development state of 2026-11-06, including
  changes evcc has not released yet.
- New, experimental and off by default: **Netzbezugsspitze** (Externe Begrenzung
  → Statische Limits) keeps loads below the higher of a limit and the month's
  highest quarter hour. This is a preview of a function evcc has not finished; it
  may change or go away. Nothing to do unless you want to use it.
- Peak shaving: uses the energy counter of the main circuit's own meter when it
  has one, which sees the whole import even with an energy community.
- Energy page: the grid chart shows feed-in as evcc does again. New optional EEG
  import counter (EEG card → **EEG-Bezug**), shown as a green bar.
- Load management priorities also apply to the §14a limit.
- Nothing you have to do. The optimizer add-on does not need an update.

## 0.318.1-lm1

- Based on evcc 0.318.1 (includes 0.318.0).
- Optimizer automatic mode now works together with load management, peak
  shaving and soc grid charging: the peak limit and circuits stay hard limits,
  its grid charging passes the same checks as the fork's. Still off until you
  switch it on.
- Peak shaving: one section **Peak-Regelung in Home Assistant** (Lastmanagement-Details
  → Peak Shaving) for both battery types. BYD now runs through the new Home
  Assistant integration **evcc Peak Fronius** (in this repository, install with
  HACS); evcc no longer writes a discharge setpoint, the settings Entladeregler,
  free value and reserve hysteresis are gone. BYD users: install the
  integration and enter its entities, otherwise peak shaving stays off.
- Snow: "automatisch" no longer takes over snow set by hand.
- New add-on logo.
- Marstek: nothing to do for you.

## 0.317.2-lm1

- Based on evcc 0.317.2 (smart meter gateway keeps its device serial; small fixes).
- Nothing to do for you.

## 0.317.1-lm3

- Security: the fork's settings (limits, entities, circuits, profiles, log file)
  now need the evcc login like the rest of the configuration. Operating
  (switches, one-time charging, soc thresholds) stays open. Calls from outside
  (e.g. Home Assistant automations) to these settings need the API key.
- Circuits: a deleted circuit no longer lifts limits; the battery on a deleted
  circuit does not grid charge until the assignment is removed. With a current
  limit (A) on the battery's circuit the **battery phases** (Lastmanagement-Details
  → Erweitert) must be set, otherwise no grid charging (shown in red).
- Stored settings that are unreadable or out of range are reported once and
  fall back to their default; old keys are cleaned up at start. Your current
  values stay as they are.
- Optimizer: respects the current limits of circuits and plans several home
  batteries by their capacity.
- One-time charging keeps the last chosen soc as preset.
- Clearer error messages instead of switches jumping back silently; a warning
  dot on the Mehr button while load management is off.
- No green update dot in evcc any more; updates come with this add-on.
- Fewer repeated log lines; the Home Assistant forecast copes better with
  outages. Stored EEG prices can be deleted and set again through the API.
- Nothing to do for you.

## 0.317.1-lm2

- evcc base: evcc 0.317.1 plus evcc's development state of 16 October (44
  further changes: optimizer plan explanation, welcome charge across charging
  strategies, hourly optimizer slots beyond 48 h also for the self-hosted
  optimizer, circuits power view, new devices, translations). Nothing to do.
- Battery page: one-time grid charging is started and stopped with a switch in
  front of the sentence; the peak shaving card no longer names the circuit.

## 0.317.1-lm1

- evcc base: evcc 0.317.1 plus evcc's development state of 12 October (phase
  switching ends 3p minimum charging sooner when 1p is not sustainable,
  fractional minimum current on circuits, Marstek charges in hold mode, grid
  discharge only offered for batteries that support it, optimizer fixes).
  evcc's new optimizer **automatic mode: leave it off** for now (see DOCS).
- New: Lastmanagement-Details → Erweitert → **Grenze = Peak-Shaving-Grenze**
  (default off): the load management circuit takes the peak limit from the
  battery tab as its power limit.
- Fixed: evcc starts again when a loadpoint's min or max current was set
  below or above its 1p values (restart loop after an update).
- Load management: an overload in a sub-circuit is reduced right away; a full
  loadpoint with high priority no longer makes lower loads cycle; a higher
  priority wallbox starts with what can be freed.
- Peak shaving: a short 0 or jump back of the energy counter (e.g. on a Home
  Assistant restart) no longer spoils the 15 minute window, the monthly peak
  or follow the peak. A frozen or unavailable grid power and an unreadable
  battery power count as meter failure: the battery is released instead of
  draining the reserve.
- Peak shaving: the battery is handed back to Home Assistant when evcc stops
  (update, restart); unavailable entities (e.g. while Home Assistant starts)
  no longer count as released; a hanging Home Assistant delays control by one
  timeout at most. The add-on now waits up to 30 s for this on stop.
- Grid charging starts only once the battery SoC was read; a one-time charge
  whose target time is more than 2 h past ends; controlled grid charging keeps
  to the budget left in the running 15 minute window.
- Heater in stages: keeps switching off with an unreachable Shelly, does not
  catch up a failed switch-on by itself, no longer flutters at a stage limit
  in PV mode, keeps its stages on a restart; circuits count the real current
  per phase.
- Omnibattery: the log explains the limit written.

## 0.317.0-lm4

- Peak shaving with a Marstek (Omnibattery): evcc now drives Omnibattery's own
  peak shaving (Spitzenlastkappung) instead of switching the battery to manual
  below the reserve. It writes the reserve as SOC threshold (from 20 %) and the
  grid power allowed in the 15 minute window as limit, and switches it on with
  peak shaving. Below the reserve the battery keeps charging from PV and only
  covers peaks. Manual control only while grid charging; afterwards the charge
  power is set back to 0. **To do:** under Lastmanagement-Details → Peak Shaving
  enter the three Omnibattery entities (peak shaving switch, limit, SOC
  threshold); the reserve must be at least 20 %. Until then set the reserve
  below the current SoC or turn peak shaving off, otherwise the battery stays
  in manual control.
- Marstek: the SOC threshold is written on every reserve change, even with a
  write tolerance set. The battery page shows the effective reserve (at least
  20 %) and names the three entities when they are missing. No limit is written
  when its entity is unreadable; the warning "grid charging without manual
  switch" comes back if it goes missing again.
- Peak shaving dialog: switching from Marstek to BYD while peak shaving runs
  works in one step.

## 0.317.0-lm3

- Peak shaving: new **battery type Marstek (Omnibattery)** (Lastmanagement-
  Details → Peak Shaving → Batterietyp). evcc switches Omnibattery to manual
  control only while it grid-charges or holds the peak reserve, forces the mode
  (Charge / Discharge / None) and only then writes the power; otherwise
  Omnibattery regulates by itself. To do for a Marstek: choose the type, enter
  the manual control switch and the force mode select, and remove the manual
  mode, force mode and charge power steps from the Home Assistant scripts of
  the evcc battery modes. BYD (default) works as before.
- Peak shaving: evcc only hands back (free value) what it held back itself; an
  entity it never controlled is no longer written at start or while peak
  shaving is off. A rejected write is logged once instead of every cycle, with
  Home Assistant's answer.
- Battery page, battery type Marstek: soc grid charging and the reserve can be
  set from 15 % down to 11 % in 1 % steps.

## 0.317.0-lm2

- Energy page overview: night values (grid import, battery discharge) and
  values from before a newly added PV meter are shown again (fix from evcc
  0.317.1, taken in early). Nothing to do.

## 0.317.0-lm1

- Based on evcc 0.317.0 (see the evcc release notes). Phase switching with
  separate 1p currents: before switching up to 3p the charger drops to the 3p
  minimum current.
- New **export forecast**: the optimizer's planned grid export can be written
  to a Home Assistant sensor (Lastmanagement-Details → Erweitert → Optimizer →
  **Einspeise-Prognose an Home Assistant**). A second evcc custom instance
  reads it as solar forecast with the new forecast **Home Assistant
  Prognose-Entität**. Off by default.
- Lastmanagement-Details → **Erweitert**: the fields sit in four collapsed
  groups (Lastmanagement, Peak Shaving, Batterie-Netzladen, Optimizer).
- Peak shaving statistics: two tiles (highest quarter hour with and without
  the battery side by side; the month's saving with the total and
  interventions) and a clearer month list.
- Load management overview: the battery grid charging tile is gone, the
  battery is listed as "Batterie (Netzladen)" with its power and state.
- **Einmalig laden**: a round power button starts it and, filled while
  running, stops it.
- Energy flow: a heater in stages without a power sensor is no longer listed
  under loadpoints (its assumed power counts in the home consumption).
- Phone layout: on the log page refresh and search get a row each; the battery
  card is titled "Netzladen nach SoC". Leaving the forecast page no longer
  throws an error.
- The add-on is no longer marked experimental.

## 0.316.2-lm5

- Battery grid charging on a circuit now also keeps to the circuit's current
  limit (A, e.g. the main fuse), not only to its power limit. The current is
  the charge power spread over the battery phases (Erweitert, default 3).
- Peak shaving: an entity for the discharge setpoint or the grid charge power
  that is removed or replaced gets the free value or 0 W instead of keeping its
  last setpoint.
- Forecast page: **anpassen**, **Schnee auf PV** and **Schnee automatisch
  erkennen** sit in one row under the chart.
- Phone layout: the start button of **Einmalig laden** sits in its title row.
- Heater in stages: the config page shows "Stufen ein · ein · aus".

## 0.316.2-lm4

- Phone layout: the **Log-Datei** button sits next to the search field instead
  of under it; the assumed power of a heater in stages without a power sensor
  shows in whole kW ("≈ 6 kW") so it is no longer cut off.
- **Einmalig laden** (battery page): the sentence under the title reads
  "Bis 80 % aus dem Netz laden, sofort" (no second "einmalig").
- Forecast page: the help of **Schnee auf PV** and **Schnee automatisch
  erkennen** is a tooltip on the ⓘ next to each switch instead of text under
  the chart, with shorter texts.
- Add-on: the config folder is mapped as `app_config` (new name of
  `addon_config`), which removes the supervisor warning. Path and Samba share
  stay the same.

## 0.316.2-lm3

Includes 0.316.2-lm2, which was not released as an add-on.

- New **Log-Datei** on the log page: writes the log to daily files in
  `/config/logs`, readable through the Samba share under `addon_configs`. Level
  (default debug) and retention (default 14 days) are set in the dialog, at
  most 1 GB together. Off by default.
- New **Schnee auf PV** switch on the forecast page: while snow covers the
  modules the optimizer plans without solar yield. It turns itself off once the
  system delivers 70 % of the forecast for 1 h. Off by default.
- New **Schnee automatisch erkennen** on the forecast page (needs an Open-Meteo
  solar forecast): 1 cm of new snow within 24 h at up to +1 °C, also forecast
  for the coming night, turns **Schnee auf PV** on. Turning off still happens
  by the measurement or by hand. Off by default.
- Peak shaving statistics: the saving counts only above the month's peak limit
  (the highest limit set by hand in the month), so grid charging below it no
  longer shows as extra cost. On a phone the month table is a two-line list.
- **Einmalig laden** (battery page): right away or by a time is now picked in
  the sentence like the soc.
- Heater in stages: the config page shows each stage's switch
  (Stufen an · an · aus) with the loadpoint's values.
- Heater in stages without a power sensor: the assumed power (stages × power
  per stage) is only used for control and load management. The home
  consumption, energy flow and energy history count the heater's real draw
  as part of the house; the heater card shows the assumption as "≈ 6,0 kW".
- To do: turn on the log file via Log page → Log-Datei if you want to keep the
  log for more than an hour or two; turn on Prognose → Solar → Schnee
  automatisch erkennen if you use an Open-Meteo solar forecast.

## 0.316.2-lm1

- evcc master up to 5 October 2026 taken in (29 commits after 0.316.1-lm6,
  includes all fixes of evcc 0.316.2): the new **Energie** page with history,
  analysis and savings replaces the old history page. It is still experimental:
  turn on **Einstellungen → Experimentell** to get the Energie tab. Also: a
  continuous device (e.g. heat pump) charging while disabled is no longer
  reported as an error, heating devices convert current to power with the
  active phases, new tariff and device templates.
- Second feed-in tariff (EEG): the energy page splits the export in its grid
  card: EEG as its own lighter bar, both amounts in the legend, and the revenue
  of the standard feed-in and of EEG as separate tiles. The EEG counter is not
  listed again among the meters. Only with an EEG counter set.
- To do: turn on Einstellungen → Experimentell to see the Energie tab.

## 0.316.1-lm6

- Peak shaving: the setpoint and the grid charge power are fitted to the
  entity's min, max and step (some batteries misbehave on values off the step).
  The entity no longer needs min 0, max 10000 and step 1.
- Peak shaving: a value is only written when the entity holds a different one.
  New **Schreib-Toleranz** under Lastmanagement-Details → Peak Shaving (default
  0 W = every change) skips smaller changes, sparing devices that store each
  write.
- Peak shaving: without meter values for over 2 minutes the battery is released
  (free value) and grid charging pauses until the values are back. Before, the
  last setpoint stayed in the entity.
- Phase switching: if the minimum current on 1 phase ends up above the 1-phase
  maximum (e.g. changed through Home Assistant), it charges at the 1-phase
  maximum with a warning instead of stopping the loadpoint.
- Heater in stages: the mode buttons read Aus / Smart / Ein instead of Schnell.
- Nothing to do for you.

## 0.316.1-lm5

- evcc master up to 3 October 2026 taken in (61 commits after 0.316.1-lm4):
  battery-supported charging ends on grid import, the optimizer re-runs right
  after battery settings change, an unsupported battery mode falls back to the
  closest supported one, local network hosts suggested in device setup, new
  device and tariff templates.
- Phase switching: the 1-phase minimum current now builds on evcc's own
  projection of a pending switch to 1 phase. No change in behaviour.
- The temporary handling of the old `lmpriority` key (0.316.1-lm4) is removed.
  Update from 0.316.1-lm4; coming from an older version, start lm4 once first.

## 0.316.1-lm4

- Fix: 0.316.1-lm3 failed to start with "invalid keys: lmpriority" when a
  loadpoint once moved from `evcc.yaml` to the ui still had the old
  `lmpriority` stored in the database. The key is accepted again and removed
  from the database at the first start; the log shows "old lmpriority removed
  from the stored loadpoint config". Nothing to do for you.

## 0.316.1-lm3

- Load management: switch devices (heaters on a Home Assistant switch) now also
  respect a circuit's current limit (fuse), not only its power limit.
- One-time grid charging ends by itself when the battery is removed.
- The EEG counter stays shown in the ui when Home Assistant cannot be reached
  at startup.
- Nothing of the fork is read from `evcc.yaml` any more, everything is set in
  the ui: `lmpriority` at a loadpoint and `loadmanagement` under `site` are
  gone. An `evcc.yaml` still containing them fails to start; remove them.
- Internal restructuring after a code review (load management and peak shaving
  in packages of their own, fewer changes in evcc's own files). No change in
  behaviour.

## 0.316.1-lm2

- Heater in stages: new heating device template "Home Assistant Heizstab in
  Stufen" for a heater with one switch per stage, e.g. a 3 x 3 kW heating rod
  switched per phase. One loadpoint (3 phases) instead of one switch loadpoint
  per stage: evcc switches on as many whole stages as fit, load management
  steps it down stage by stage instead of switching it off, and all stages are
  set in one cycle. A higher stage waits for a delay (default 1 minute),
  switching down is immediate. With a power sensor (e.g. a Home Assistant sum
  helper of the stages) it shows "bereit" instead of "heizt" while its own
  thermostat has cut out. The existing switch loadpoints keep working.
- Phase switching: loadpoints with 1p/3p switching get optional min/max current
  for 1-phase under Elektrik; the regular range is then the 3-phase one.
  Switching to 3 phases only once 1-phase is at its maximum and the surplus
  reaches the 3-phase minimum, back to 1 phase below it. Plus optional delays
  to 3 phases and to 1 phase; empty = the enable and disable delay. Starting
  and stopping charging keep the enable and disable delay. Without these values
  nothing changes.

## 0.316.1-lm1

- Based on evcc master after 0.316.0 (59 commits, with all fixes of 0.316.1).
  New from evcc among others: circuits can be created in the ui
  (Konfiguration → Lastmanagement), site country setting, confirmation before
  grid discharge, battery limit soc together with the battery mode, loadpoints
  start in their default mode after a restart. Circuits kept in the old yaml
  keep working (shown as "veraltet"). Moving them to the new circuit dialog
  gives them new names: choose the battery circuit and the load management
  (peak) circuit again under Lastmanagement-Details.
- Optimizer: the battery's upper soc bound now comes from evcc (full capacity
  without soc limits) instead of the fork's own fallback. Same plans as before.
- Consumption forecast for the optimizer, under Lastmanagement-Details →
  Erweitert → Verbrauchsprognose: evcc (28 day average), per weekday, or
  manual from an uploaded load profile (csv, W per quarter hour or hour and
  month, working days and weekends apart). The profile is mixed with the last
  8 weeks, recent days counting more, and follows their level; a strong
  deviation of the last 3 hours carries over into the next hours. Without a
  profile evcc's forecast applies.

## 0.316.0-lm9

- Optimizer: grid charging is planned slot by slot as evcc charges, while it
  runs and from where the battery reaches the start soc. The plan charges from
  the first slot with room below the limit, so the suggestion no longer says to
  hold while evcc is charging. During a peak that pauses the charge the battery
  covers the part above the limit (above the reserve it runs freely). Switched
  grid charging without a charge power entity draws its full power, which the
  forecast shows over the limit, as it happens.
- Optimizer: the forecast is planned again right away when grid charging starts
  or stops, and a changed setting arriving during a planning run is planned
  right after it instead of waiting for the next slot.

## 0.316.0-lm8

- Optimizer: the peak shaving reserve covers peaks in the forecast. Where the
  grid would go over the limit while the battery holds the reserve, the battery
  covers the part above the limit below the reserve, down to its own minimum
  soc, as peak shaving does; without peaks it still stops at the reserve. What
  charges below the reserve (pv, grid charging) stays there for peaks.
- Optimizer: grid charging with peak shaving is planned only with the room below
  the limit and pauses while the demand exceeds it (before, the forecast could
  show charging over the limit). A peak running right now no longer hides grid
  charging from the whole forecast.
- Only the forecast changes, nothing is switched. A further planning pass that
  fails keeps the plan before it.

## 0.316.0-lm7

- Optimizer: soc-based grid charging as a second planning pass. The battery
  forecast now discharges to the start soc and then shows the grid charge to
  the stop soc within the charging time at the grid charge power, instead of
  holding at the stop soc. Whether it charges again later is up to the
  optimizer. Only the forecast changes, nothing is switched.

## 0.316.0-lm6

- **OeMAG removed**: the OeMAG market price feed-in tariff with its monthly
  recalculation is gone (kept aside for later). If your feed-in tariff uses
  "OeMAG Marktpreis", switch it to another tariff (e.g. a fixed price) before
  updating. The EEG split stays.
- Optimizer: soc-based grid charging is planned ahead. The battery forecast
  now shows the charge from the start to the stop soc where the battery is
  expected to reach the start soc, instead of staying at the start soc. The
  peak shaving reserve stays a hard minimum; with it above the start soc no
  charging is planned. A floor set this way is no longer shown as "leer".
- Consumption forecast by weekday and a consumption safety margin
  (Lastmanagement-Details → Erweitert).
- Battery identification (Lastmanagement-Details → Batterie-Vermessung):
  usable capacity and efficiency learned from the stored slots, optionally
  used by the optimizer and one-time grid charging.
- Texts: battery page without the peak details (now only in Mehr →
  Lastmanagement (Peak)) and the one-time charging hint; overview with the
  state beside the switch, the shed guard lock only while it holds a load off,
  "dimmen/abschalten von unten nach oben"; shorter peak statistics and
  priority dialogs.

## 0.316.0-lm5

- Load management (peak) circuit (Lastmanagement-Details → Erweitert): the
  circuit holding your peak limit, beside a circuit for the fuse. Only it is
  shown under Mehr → Lastmanagement (Peak), only it is lifted by the switch
  there, and follow the peak raises it. Replaces "Stromkreis-Grenze
  mitziehen", a circuit chosen there is taken over. None = all circuits as
  before.
- An exceeded power limit no longer pops up as a notification, it stays in the
  log. An exceeded current limit (fuse) is still shown.
- Priorities (Lastmanagement-Details → Prioritäten) are sorted by drag, the
  most important on top; a drag numbers all loads from the bottom (0, 1, 2 …).
- Overview: shed guard lock beside the name, no priority column, loads listed
  by priority ("unten wird zuerst abgeworfen").
- Optimizer: solves again right away when its inputs change (peak switch,
  limit, reserve, soc grid charging, follow the peak, circuit limits), instead
  of keeping an old plan for up to 15 minutes.
- Texts: "Batterie-Netzladen" instead of "Netzladen"; Erweitert without the
  default values, the hysteresis and the budget named as peak shaving's;
  shorter peak shaving and capacity tariff descriptions.

## 0.316.0-lm4

- Load management switch (Mehr → Lastmanagement): off lifts the power limits
  of all circuits, so wallboxes, heaters and grid charging are no longer
  throttled for them. Fuses (current limits), §14a and battery peak shaving
  stay active; the configuration is unchanged and on restores it. Survives a
  restart.
- Follow the peak can raise a chosen circuit's power limit along ("Stromkreis-
  Grenze mitziehen"), never below its configured value, back with the next
  month. Only for a circuit that is the peak limit, not the agreed connection
  power.

## 0.316.0-lm3

- Follow the peak (Lastmanagement-Details → Peak Shaving): once the month's
  highest quarter hour is above the peak limit, the limit rises to that peak
  minus a buffer (default 0.5 kW), so the battery no longer shaves below a
  peak that is paid anyway. A new month starts with your own limit again.
- Capacity tariff (new tile Lastmanagement-Details → Leistungstarif): price
  per kW and year, threshold with a higher price above it, agreed power and
  minimum; prefilled with the Austrian draft for 2027. Mehr → Peak Shaving
  shows each month's capacity cost and what the battery saved.
- Optimizer: a price tariff set as planner tariff (Tarife → Vorhersage
  hinzufügen → Planer-Vorhersage) is the grid price the optimizer plans with;
  statistics and costs keep the grid tariff. With a real price close to the
  feed-in price (e.g. 10 ct vs 9 ct) the optimizer never discharges; a
  planning price of at least 1.25 × feed-in (12 ct) lets it.
- Charge once: the duration now includes the charging losses, so the target
  is reached in time and "bis Uhrzeit" picks enough cheap slots; with an
  unknown grid charge power the optimizer plans with the battery's maximum
  charge power.

## 0.316.0-lm2

- One priority: a loadpoint's regular evcc priority now also decides load
  management shedding, so pv surplus, planned charging and load management
  follow one order. The home battery keeps its own value (0-10). The former
  load management priorities of the loadpoints are taken over once on the
  first start (log line per loadpoint) - this also changes the pv surplus
  order accordingly.
- Optimizer: peak limit, peak reserve, soc-based grid charging (start soc
  planned ahead, stop soc as goal within "Netzlade-Ziel erreichen in",
  default 3 h), one-time grid charging, circuit limits and priorities are
  given to the optimizer as inputs, so its plan, the battery forecast and its
  suggestions match what evcc does. Works with a local optimizer (addon
  "evcc optimizer").
- Charge once: battery page, "Einmalig bis … aus dem Netz laden", right away
  or by a time at the cheapest time, with cancel, continues across restarts.
- Second feed-in tariff (EEG): add "Einspeisevergütung EEG" below the
  feed-in tariff (fixed price, 0 allowed) and set the Home Assistant counter
  of the EEG export. The export is recorded split into EEG and standard
  feed-in (GET /api/feedinsplit); the display on the new energy page follows
  with a later evcc version.

## 0.316.0-lm1

- Based on evcc 0.316.0.
- Below the peak reserve a battery mode set from outside through the evcc api
  (e.g. by a Home Assistant automation) is no longer overridden.
- Maintenance: the load management check of a loadpoint now runs inside
  evcc's own calculation instead of a copy of it, so later evcc updates merge
  more easily. No change in behaviour.
- Peak shaving targets can no longer be written through a yaml
  `source: homeassistant` setter; set them in the ui as before.

## 0.315.0-lm12

- Load management no longer counts on a load that ignores its limit. When a
  circuit stays overloaded and a reduced load keeps drawing more than allowed
  (e.g. a battery told to grid-charge at 3 kW that keeps drawing 6.25 kW), the
  next load up the priority order is cut after the set cycles (Erweitert →
  "Vorgabe ignoriert nach", default 3, 0 = off). The overview shows an event,
  the log a warning.
- Lastmanagement-Details are shown as tiles, like the services.

## 0.315.0-lm11

- Peak shaving now limits the **15 minute average** instead of the momentary
  grid power. Energy not drawn earlier in a quarter hour allows more later, so
  short spikes no longer use the battery reserve. The battery page shows the
  grid draw allowed until the end of the quarter hour.
- The quarter hour is metered with an energy counter: the grid meter's import
  counter, else a Home Assistant energy sensor (new field under
  Lastmanagement-Details → Peak Shaving), else the grid power as before.
- New under Erweitert: from which minute the allowed grid draw stops growing
  (default 12) and its cap (default 2 × peak limit).
- New under Mehr → **Peak Shaving**: the highest quarter hour of each month
  with and without the battery, and how often the battery stepped in.
- The profile selection moved to the bottom of the battery page.
- Shorter help texts in the load management settings.

## 0.315.0-lm10

- New under Mehr → **Lastmanagement**: an overview of what load management is
  doing right now. Circuit load, peak shaving (15 minute average, setpoint),
  battery grid charging, every load with its state (running, throttled, shed
  and held off until, waiting with what it needs and what is free, paused) and
  the recent events.
- New **Abwurfschutz** under Lastmanagement-Details: a protected loadpoint
  that load management had to switch off stays off for the set minutes, so a
  heater does not flap with a fluctuating load.
- New **Profile** under Lastmanagement-Details, picked on the battery page:
  named sets of settings (e.g. summer and winter) for soc grid charging,
  battery usage, the discharge lock, peak shaving (incl. limit) and the
  wallboxes' solar share. Values not ticked stay as they are.
- New **Erweitert** under Lastmanagement-Details: reserve hysteresis, free
  value, grid charge hold-off, reservation expiry and battery phases, which
  were yaml only before.
- OeMAG: the feed-in tariff card shows the last finalized month and the next
  recalculation. "Monate anzeigen" lists every finalized month and can
  recalculate one by hand with a corrected price.

## 0.315.0-lm9

- The peak shaving setpoint and the grid charge power are now written to Home
  Assistant in every cycle, not only when they change. A value changed in Home
  Assistant (by hand, an automation or a restart) no longer sticks.
- While peak shaving is off, the free value (10000 W) is written once and then
  nothing more.

## 0.315.0-lm8

- New feed-in tariff "OeMAG Marktpreis (Einspeisung)" under Tarife &
  Vorhersagen → Einspeisevergütung. The latest published market price is used
  as the running feed-in price.
- From the finalize day (default 15th, adjustable 1 to 28) that value becomes
  the final price of the previous month: the stored feed-in rates of that
  month and the prices of its charging sessions (solar share) are recalculated
  once. Each month only once, so a later change at the source does not rewrite
  it again.

## 0.315.0-lm7

- Home Assistant switches (heaters etc.) are now switched on or off as a whole
  by load management. Before, a 3 kW heater could be switched on with only
  1.6 kW to spare and the circuit stayed overloaded.
- New optional field "Leistung" (W) on the Home Assistant switch: the power the
  device draws when on. Load management checks it before switching on and uses
  it while there is no measurement. Without a power sensor it is also shown as
  the device's power.
- An overload is now shed by priority, lowest first, instead of hitting
  whichever loadpoint evcc happens to update first.
- Power that no higher-priority load can use (e.g. 1.6 kW free while every
  waiting heater needs 3 kW) is no longer held back from lower-priority loads.

## 0.315.0-lm6

- The configuration section is now called "Lastmanagement-Details" with four
  entries: Batterie-Stromkreis, Prioritäten, Netzladen and Peak Shaving.
- Shed priorities for all loads, the battery included, are set under
  Prioritäten and apply immediately. The field in the loadpoint dialog is gone;
  a value set there stays in use until you change it on the new page.
- New optional charge power entity under Netzladen: evcc writes the permitted
  grid charge power in W, sized to stay below the peak limit and within the
  circuit, and 0 when not charging. Without it grid charging stays on/off.
- Fix: grid charging was blocked while the battery was below the reserve.
- A demand peak (consumption without the battery above the peak limit) pauses
  grid charging for 5 minutes so the battery can shave it.
- The discharge entity gets 0 instead of 10000 while the battery charges from
  the grid.
- Fix: a higher-priority load that can only switch on in full (battery, heater)
  never got its power from a lower-priority wallbox.
- Fix: charge powers that are not a multiple of 100 W (e.g. 6250) could not be
  saved; the browser blocked it without a message.
- Soc grid charging carries on after a restart, a lost hand-back of the free
  value to Home Assistant is retried, and setpoints are whole watts.

## 0.315.0-lm5

- The grid charge power the peak check assumes is now a setting under
  Lastspitzenmanagement, and the section shows which value is actually in use
  and where it came from.
- Fix: an undeterminable charge power blocked grid charging with nothing but a
  debug line. Note that a battery meter only reports its limits when both
  maxchargepower and maxdischargepower are set.
- Load management now also refuses grid charging when the charge power is
  unknown, instead of waving it through.

## 0.315.0-lm4

- The peak shaving target entity now has its own "Lastspitzenmanagement" section
  in the configuration; no yaml needed when running as this add-on.
- Fix: the card could report "unrestricted" while shaving at full power, when
  the setpoint happened to equal the free-discharge value.
- Fix: grid charging was blocked for as long as the reserve was armed, so the
  reserve could only be refilled from pv and stayed empty overnight. It is now
  blocked only when charging would actually exceed the peak limit.
- Fix: a missing target entity left the "reserve armed" state behind.

## 0.315.0-lm3

- Peak shaving: the battery's lower soc range can be reserved for grid demand
  peaks. Configure the switch, the peak limit (2–20 kW) and the reserve soc
  under Hausbatterie; the output entity goes into `evcc.yaml`, see the docs.
- While the reserve is held, the battery stays in normal mode and grid charging
  is blocked, as charging from the grid would create the peak itself.
- The Home Assistant plugin can now write `number` and `input_number` entities.

## 0.315.0-lm2

- The load shedding priority is now a field in the loadpoint configuration ui,
  shown once a circuit is assigned. It was yaml-only before, which made it
  unusable for loadpoints managed through the ui. Changing it needs a restart.

## 0.315.0-lm1

Based on evcc upstream master `0bd94d01`.

- Load management: `lmpriority` per loadpoint, lower is shed first, separate
  from the pv surplus `priority`
- Load management: the home battery's grid charging counts against a circuit
  and is shed when the budget runs out
- Battery: soc-based grid charging with a switch and a start/stop soc,
  configurable in the ui under Hausbatterie
