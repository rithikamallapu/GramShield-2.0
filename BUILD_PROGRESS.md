# Implementation checklist
- [x] T1 Python environment and layout
- [x] T2–4 transition, recognition and index with analytical tests
- [x] T5–7 validated fixture, matched evaluation and audit
- [x] Three-station ingestion, behaviour and optional serial
- [x] T8–9 dashboard, reports and reproducible CLI
- [x] P0 test gate
- [x] T10–13 treatments, sensitivity, site card and feedback template
- [x] End-to-end verification, documentation and distribution

## Verification record

P0 gate passed with 32 tests before optional work. The expanded suite covers analytical values, invalid inputs, visibility, class sampling, matched policies, repeated hashes, unavailable and test-only IRC tables, disconnected and emulated serial, incomplete records, treatment flags, printable cards, app navigation, fog and mix sweeps.

Initial failures included test collection during dependency installation, an exact-equality discrepancy after converting a target to SI and back, and a widget selector targeting the wrong radio group. All were fixed. Browser checks found an external icon request and clipped axis labels. Removed the icon and reserved axis margins. Headless Chromium traversed seven sections with external requests blocked and downloaded the three audit formats and archive.

Two 125-group runs on Linux x86_64, Python 3.12.14, 3 logical CPUs took 5.443 s and 5.707 s. Both produced identical SHA-256 digests.
19c2eb6e7c219ec24af22e9fc8280ab19ef219b68443ee068e5082a57095786e  results/SUMMARY.md
7793fc4e7264cd910b019fd69a433048bc5e220064f1340715672cf0d8e211e3  results/evaluation.csv

## Decisions and pending work

Use the five synthetic sites only. Keep the separate ODbL sample out of audit statistics. Report finite distance metrics alongside infeasibility rates. No-warning lead and deficit are undefined. Use an independent reading-time check and a frozen design quantile. Treatment sufficiency additionally requires no infeasible draws.

Field validation, licensed baseline data, physical hardware, native-language review and optional P2 utilities remain pending. The optional serial reader receives newline JSON at 115200 baud from an enumerated port. Install requirements-hardware.txt locally, synchronise timestamps, assign one ID per run, and verify gate spacing before selecting Hardware. See README for the schema and bench procedure. No firmware is bundled.

The previous suite passed 41 tests on Python 3.12.14. Physical USB and live road operation remain untested.

## Screening workspace

The five primary views now share scenario settings. Station tools are optional. The original sign inventory remains unchanged. The site diagram uses the current scenario, with unavailable measurements identified separately. Expanded checks cover reset, context retention, invalid inputs, unknown recognition, seed equality and report parity. All 51 tests passed. Chromium rendered all five cards in dry and fog conditions as single A4 pages. The mobile control panel and offline navigation were checked separately.

## GramShield 2.0 · NH 65 release

- [x] Retained the branded landing page, Explore button, four workspace modules and shared scenario inputs. Scenario Lab, Comparative Simulation, Treatments & Sensitivity and Audit Report are available within their respective modules.
- [x] Road Intelligence now opens in Telangana. The active map shows 26 connected eastbound NH 65 ways and 130 searchable places. It supports offline place and road search, zoom, pan, route fit, fullscreen, popups, selection, a survey legend and an optional station layer.
- [x] Bundled OSM vectors and Sentinel-2 imagery work offline. Street loads online OSM tiles on demand and returns to local roads on failure. DATA_SOURCES.md records the source files, dates, licences and reproducible extraction steps.
- [x] Kept international source datasets, the five synthetic study records, existing tests, physics, simulation, audit and sensor code unchanged. Mapped geography never supplies invented observations or sign distances to the calculations.
- [x] Automated verification with `python -m pytest -q` passed 56 tests including the existing 54 and two additional geographic checks. Tested all four module cards and subviews, scenario controls, both local layers, live street tiles, blocked network fallback, fullscreen, place search, desktop and phone layouts, simulated readings, CSV import, disconnected hardware mode and project download.
- [x] Exercised PySerial through a virtual terminal at 115200 baud with generated records for three stations. USB port enumeration was mocked. The six IR sensors are expected to be paired by the ESP32 firmware into three speed readings per run.
- [ ] Physical ESP32, gate spacing, clock accuracy, timing calibration and field verification are pending. No authorised IRC baseline or verified NH 65 safety results are included. Proximity is a survey filter only.

## Virtual sensors for the hackathon

- [x] Added a local Streamlit component in Speed Monitoring. Start, pause, resume, reset, fullscreen, single car and seeded batches run without an ESP32. The existing sample dataset, CSV import and hardware controls remain accessible.
- [x] Added core/virtual.py for deterministic trajectories using the existing recognition, entry speed and required distance functions. Each crossing produces one synthetic ESP32-schema record. Existing core/sensors.py validates and evaluates readings. Partial runs retain pending outcomes.
- [x] Added the advisory, measured profile at three virtual gates, timestamped log, per-run audit, compliance counts, rebound flags and downloads for readings CSV, serial JSONL and audit CSV. See docs/VIRTUAL_DEMO.md for the two-minute sequence and assumptions.
- [x] All 75 automated tests passed. The 19 new cases cover partial records, stale and duplicate events, invalid settings, kinematic agreement, seed reproducibility and analysis parity. Chromium checks included fullscreen, phone layout, pause, mid-run reset, all three behaviours, fog, a mixed batch and downloads. A virtual terminal replay of exported JSONL matched CSV ingestion and audit findings with port enumeration mocked.
- [ ] Hardware is disconnected in this demonstration. The program simulates passage speeds, not pulse-level electronics. No physical sensor calibration, road observations or field safety outcomes are claimed.

## Speed Monitoring · automatic and mobile demonstration

- [x] The two visible modes are Automatic Simulation and Mobile Remote Control. The existing sample, CSV and PySerial code remains available in the project. The four workspace modules, map data, Monte Carlo models and site reporting remain in place.
- [x] Synchronized vehicle, conditions, speed, target, grade, reaction, braking, warning distance, count and driving behaviour. Added adjustable acceleration, five vehicle drawings, four visual environments, an advanced settings panel, partial reduction and a full-screen presentation view. Configuration changes invalidate previous runs.
- [x] Integrated ideal virtual station messages with the shared sensor validator and behaviour engine. Added a diagnostic distinction for persistent excessive speed without previous slowing. The live panel and local session report show speed changes, target compliance, denominators, incomplete journeys, station means and engineering review suggestions.
- [x] Added private link pairing over Streamlit WebSockets, a touch controller, laptop pedals, keyboard input, controller heartbeats and stale-input release. Two separate Chromium browser contexts exercised pairing, start, braking, pause, resume, acceleration, all three gates, reset and disconnect. The phone layout used a touch-enabled browser viewport.
- [x] Ran `python -m pytest -q` with 86 passing tests, including all previous tests. Browser checks included the five SVG vehicle selections, all four weather settings, fullscreen, pause and resume, a seeded three-vehicle run with nine readings, reset, a narrow viewport and an HTML session report download.
- [ ] Physical phone, venue network latency, ESP32, field data and the proposed acceleration assumptions remain unverified. The virtual roadway is schematic. The demo guide in docs/VIRTUAL_DEMO.md describes pairing, the two-minute walkthrough and model limits.

## Manual driving responsiveness and phone pairing

- [x] Replaced delayed position interpolation with frame-by-frame vehicle rendering and bounded correction from the Python engine. Local accelerator and brake input take effect on the next frame. The display stops projecting after a connection stall.
- [x] Preserved short phone pedal taps between host updates. Server-side integration splits intervals at presses, releases and stale input timeouts. Confirmed station speeds and timestamps still come from the original crossing physics.
- [x] Added a private, locally generated QR code and guidance for localhost users. The copyable link remains available.
- [x] All 89 Python tests passed. The standalone motion test passed with irregular update timing. In Chromium the laptop acceleration test showed continuous forward movement. Decoded the displayed QR and used its link in a separate touch-enabled browser session to start, brake, pause, resume, accelerate, cross all three stations, reset and disconnect.
- [ ] Physical phone and venue networking remain untested. Phone commands depend on the connection to the same running Streamlit server.

## Phone access and local Wi-Fi launch

- [x] Clarified the private preview's same-account sign-in requirement and the possible 404 when signed in under another account. The controller link is built on the app origin.
- [x] Added Download Wi-Fi ZIP to the hosted Mobile Remote Control mode. Start_WiFi.cmd and start_wifi.py can start an independent local session on a selected private IPv4 interface. Launch instructions and access limits are in docs/VIRTUAL_DEMO.md.
- [x] Ran 95 Python tests. Started the Wi-Fi launcher on a private interface, decoded its QR code and used a second browser context with no ChatGPT session to pair and drive the simulated car.
- [ ] The browser check used a touch-enabled Chromium session on Linux. Actual phone scanning, Windows and macOS startup, firewall settings and venue network policy have not been verified.

## Speed Monitoring linked to the safety views

- [x] Linked automatic and mobile drives to Scenario Lab, Comparative Simulation, Treatments & Sensitivity and Audit Report. Each virtual crossing updates the same session. The laptop can continue receiving mobile inputs on the two safety modules.
- [x] Separated approach-based model estimates, timestamped virtual speeds, drive-specific review notes, and study inventory. Restored independent screening via a toggle. Included a drive CSV and synthetic review section in the HTML report.
- [x] Ran 101 Python tests and the JavaScript manual motion checks. Verified an automatic rebound run, linked pages, HTML download, and unlinking in Chromium. Paired a second touch-enabled browser, used both pedals, switched modules while moving, checked sustained speeding and reset from the controller.
- [ ] The phone test used browser emulation. Physical phones, network conditions, driver behaviour, ESP32 and field calibration remain unverified. Treatment trials estimate entry conditions only. See docs/VIRTUAL_DEMO.md.

## Safety workspace layout

- [x] Combined the module heading with its view selector and condensed the linked journey to the three speeds, target and finding. Drive details retains timestamps and assumptions.
- [x] Grouped the road and speed profile in Scenario Lab. Comparative Simulation focuses on one labelled comparison chart. Full calculations, trial data, distributions and traffic mix controls expand on demand.
- [x] Moved the drive recommendation and village entry treatment comparison above sensitivity analysis. Retained the screening criteria, hazard notice, cost controls, exports and site cards. Added narrow-screen layouts for the approach diagram and treatment rows.
- [x] Ran 101 Python tests and checked desktop and phone-width layouts in Chromium. No changes to the engineering engines or hardware interfaces.

## Speed Monitoring mode changes

- Replaced competing automatic and mobile fragments with one panel, ignored outdated commands and ticks, and restored missing pairing state when entering remote mode. Reset to defaults closes the old controller room.
- Added regression tests for late messages, repeated mode changes and lost pairing state.

## Recommended treatments

- Added six conditional checks in Safety Analysis using the selected model or linked virtual journeys. In batches the panel shows the latest matching example per trigger. The cost tiers are assumptions.
- Updated the README and added slide copy and a timed walkthrough in docs/PITCH.md. Checked the level-road night bus case at 197.02 m. No surveyed sign data, cost quotes or enforcement capability implied.

## Speed Monitoring display recovery

- Kept the driver and vehicle inputs mounted across mode switches and reserved a stable page position for the road display. The automatic driver choice stays hidden during mobile driving.
- Added startup retry for interrupted loading and a Reload simulator action to recover the display from confirmed station records. A mode change still starts a fresh drive.

## Village speed warning

- Shared the station 3 outcome across the simulator, phone controller and linked safety pages. Highlighted speeding and rebound with a labelled warning and showed a separate green result for compliance.
- Added pending, compliant, above-target, rebound, and batch checks. Documented single-process WebSocket deployment and pairing limitations in docs/VIRTUAL_DEMO.md.
