# GramShield 2.0

GramShield shows where drivers may enter a village too fast, why a warning may fall short and which lower-cost fixes to review first, even when drivers slow down at the entrance and speed up again inside.

## Scope and limits

GramShield supports preliminary screening. An approved road safety audit requires qualified review. NH 65 geometry comes from open map data. Village sign inventories, speeds and vehicle parameters remain assumed or synthetic until field surveys are available. Night mode models reduced sight distance only. Retroreflectivity and lighting are planned for future assessment. The phone controls a virtual vehicle in this prototype. Roadside sensors could later supply readings in the same format. Never operate the controller while driving a real vehicle.

**Safety Analysis → Recommended treatments** shows triggered checks in assumed cost order. A batch shows the latest matching vehicle for each check. The comparison table below evaluates entry treatments separately. Local prices and field effectiveness require verification.

[Slide copy and two-minute demonstration script](docs/PITCH.md)

## Phone pairing

The private ChatGPT preview requires the owner's account on both devices. A different account may see a 404. To pair without ChatGPT, extract the ZIP and connect the laptop and phone to the same trusted private Wi-Fi network. With Python 3.12 installed, use **Start_WiFi.cmd** on Windows or run `python3.12 start_wifi.py` on macOS or Linux. First setup may require internet access. Scan a fresh QR code in the locally opened app. See [Phone setup](docs/VIRTUAL_DEMO.md#phone-setup).

## Install with Python 3.12

Extract the ZIP and open a terminal inside GramShield. Installation needs a package source once. All normal app functions work locally after installation. Optional hardware and GIS dependencies are separate.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If activation is blocked, use the interpreter directly.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Linux or macOS

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501. Keep the terminal running. Stop with Ctrl+C. For an offline installation, prepare a wheel folder on a connected machine with the same Python, OS and architecture using `python -m pip download -r requirements.txt -d wheels`. Copy it and install with `python -m pip install --no-index --find-links wheels -r requirements.txt`.

## Find your way around

Choose **Explore GramShield** for the four-module workspace. The landing scene is synthetic. **Scenario inputs** opens shared controls. Select values or commit numbers with Enter or by leaving a field. **Reset to defaults** restores Village A, original site geometry and initial scenario settings.

- **Road Intelligence** opens a 27.63 km section of NH 65 in Telangana, east of Hyderabad. Search locally for villages such as Tupranpet, Malkapur and Choutuppal, roads or configured stations. Pan, zoom, select a marker, use **Fit route** or enter fullscreen. **Offline** draws bundled OSM vectors. **Satellite** displays a local Sentinel-2 image from 6 February 2025 at 10 m source resolution. Both layers have limited geographic coverage. **Street** sends tile coordinates to tile.openstreetmap.org when selected. Request failures restore local roads. Follow the [tile usage policy](https://operations.osmfoundation.org/policies/tiles/) for deployment.
- **Speed Monitoring** opens **Automatic Simulation**. Start the default car for a three-gate rebound demonstration, or switch to **Mobile Remote Control** and select **Show QR code**. Scan the code on your phone, wait for **Connected**, then tap **Start**. Hold a pedal to change speed and release it to coast. Use **Scenario inputs** for vehicle, approach speed, target, weather and warning distance. **Advanced Settings** contains the assumed physics and seed. Download the session report before changing inputs. See the [two-minute guide, pairing instructions and limitations](docs/VIRTUAL_DEMO.md).
- **Safety Simulation** contains Scenario Lab and Comparative Simulation.
- **Safety Analysis** contains Treatments & Sensitivity and Audit Report.

Amber markers show OSM place nodes within 1 km of the highlighted alignment. The distance is a display filter chosen to shortlist surveys. Grey markers are nearby context. Neither colour measures risk. Select a place for its nearest approximate chainage from the west end of this study section and straight-line offset. This local chainage is independent of official highway kilometre posts. A mapped place node may be some distance from an actual village entrance. More names and markers appear as you zoom in.

The map uses the shared approach speed, target, reaction time and braking setting for a **level-road assumption**. It cannot establish observed speed, gradient, sign visibility or a site deficit. The satellite image cannot verify signs. **Sample approach** selects separate synthetic inputs for simulations and exports. No local warning inventory, observations or authorised IRC baseline is included. Earlier international OSM files remain archived with the project for reproducibility.

### Screening details

Driving in **Speed Monitoring** automatically links each new virtual station crossing to **Safety Simulation** and **Safety Analysis**. Use the same laptop tab to switch views while the phone controls the car. Approach speed sets the model input, entry speed checks the prediction, and the inside reading checks for rebound. All three are synthetic. The Audit Report includes the linked review and a separate drive CSV. See [Linked safety views](docs/VIRTUAL_DEMO.md#linked-safety-views).

Turn off **Use Speed Monitoring readings** to return to the independent study described below.

- **Scenario Lab** uses the selected site, grade and driver values. For Village A with 80 → 30 km/h, reaction 2.5 s and comfort 2 m/s², the required distance is 161.65 m. At 100 m, the deficit is 61.65 m and entry is 64.00 km/h. With fog at 20 m, the 0.9 s reading window is too short. Village C needs a survey. Village D has confirmed absence.
- **Comparative Simulation** uses the configured triangular draws, independent of single-vehicle approach, reaction and comfort inputs. Vehicle class, surface, grade, stopping deceleration, sight, target, compliance and reading assumptions apply across the relevant calculations. Proposed signs use their own assumed reading ranges. The optional mix sweep uses each vehicle’s stopping default and normalises weights. A shared installation requires separate design.
- **Treatments & Sensitivity** shows assumed candidate effects, a fixed reference tornado and selected-scenario correlations. Edit the treatment parameters in the input panel.
- **Audit Report** uses the current shared scenario and each site's geometry, including session edits. Changes to site inputs are classified as assumed. Original records are retained in the exported assumptions. CSV uses full precision. HTML and printable A4 cards round for display. Filter by evidence quality and select the site to print.

## Provenance and outstanding checks

The five screening sites are **synthetic** and their values are **assumed**. The OpenStreetMap reference is **mapped** and is separate from screening. **observed** is reserved for documented measurements. **unknown** sign status or reading range means survey required. A verified warning at 0 m is a valid explicit input. Missing distances are never recoded to 0 m. No local measurements, authorised IRC values, intervention effects, real costs, stakeholder responses or calibrated accuracy estimates are supplied.

Placeholder assumptions include the 30 km/h target, 1.5 s minimum reading time, 1 km/h tolerance, 75% compliance, vehicle distributions, 100 m proposed reading ranges, 300 m feasible maximum, 10% treatment threshold and exposure tiers. Confirm these, along with the sign inventory, geometry, posted limits and local feasibility, before relying on the screening results. Costs are optional user entries. A site card shortlists options for review, not installation.

No hardware, PySerial, map service or account is required. Virtual crossings appear separately in audit exports. Site rankings and printable site cards stay independent. The sample, CSV and PySerial adapters are retained outside the two visible simulation modes. Remote control requires two browsers with access to the same Streamlit process. For LAN use open Streamlit’s Network URL on the laptop before copying the private phone link.

## Architecture and evidence

app.py handles presentation. core/physics, visibility and severity implement SI-unit calculations with km/h boundaries. geo reads local files. simulation freezes placements on seed 42, then uses common random numbers on 43. audit ranks by exceedance, deficit and exposure within common class and scenario. countermeasures and sensitivity examine assumptions. report creates offline exports. sensors validates independent measurement streams. See DATA_SOURCES.md for synthetic assumptions and OpenStreetMap attribution (© OpenStreetMap contributors, ODbL). No map tiles, paid services or runtime internet required.

For a verified IRC table, set loaded to true only with an authorised edition, clause and distance_by_speed_kmh in config/irc_baseline.json. Keys are exact modal approach speeds in km/h, values metres. No interpolation. A posted limit only applies with posted_verified true. Replace synthetic locations only after surveying both directions and updating provenance and labels.

## Station location layer

The file `config/station_locations.json` contains an empty JSON array until coordinates are supplied. Each entry requires an integer `station` (1, 2 or 3, unique), numeric WGS84 decimal `lat` and `lon`, `quality` of `mapped` or `observed`, and a documented `source` string. Map markers indicate position only. They cannot establish connectivity, validate a measurement or affect calculations. Use observed only for verified field positions.

## Sensor contract and future USB integration

```csv
run_id,station_id,timestamp,speed,unit,source,scale,quality
D01,1,2026-01-01T00:00:12Z,80,km/h,synthetic,full,assumed
D01,2,2026-01-01T00:00:24Z,28,km/h,synthetic,full,assumed
D01,3,2026-01-01T00:00:36Z,45,km/h,synthetic,full,assumed
```

Stations 1, 2 and 3 represent approach, entrance and inside. Use unique run/station pairs, increasing ISO timestamps with explicit offsets, finite nonnegative speeds and km/h, m/s or cm/s. Sources are synthetic (assumed), road (full), tabletop (toy). Quality is observed, assumed or unknown. Unknown quality suppresses findings. Toy data uses its own cm/s threshold and is never scaled to highway values. Reduction succeeds if a high approach reaches the threshold plus tolerance. A smaller drop is partial. Unchanged or higher speed on a high approach is failure. Both downstream speeds within limit indicate sustained compliance. Rebound requires a rise exceeding tolerance and the inside speed above the tolerated limit. Incomplete pairs stay missing.

On the machine connected to USB, optionally run `python -m pip install -r requirements-hardware.txt`. Open Hardware mode and enter the enumerated local port. The adapter expects 115200 baud, 8N1, one UTF-8 JSON object per newline, same keys as CSV, numeric speed and station_id. Use a complete burst of up to 60 lines, 2048 bytes per line, 0.5 s read timeout. A new capture replaces the previous burst. No pairing by guessed timestamp, firmware or automatic control. Test on a bench before field use. A cloud preview cannot access your laptop's USB ports.

## Reproduce and interpret

```sh
python -m pytest -q
python scripts/run_evaluation.py
```

The script regenerates results/evaluation.csv and SUMMARY.md. Timing and machine details print separately to keep tables deterministic. See BUILD_PROGRESS.md for measured results. Each group uses 10,000 draws. The dry reference matrix crosses five sites, five classes and five compliance settings. Exceedance means entry above the sight-limited target plus 1 km/h. Intervals for proportions use Wilson 95% limits and describe Monte Carlo uncertainty only. SI is a relative speed-severity index (indicative), (entry/target)^n. dSI_4 compares mean indices with no warning. Entry speed is not impact speed and does not predict harm.

## Failures and limitations

Unknown reading ranges block a recorded response estimate. A confirmed absence retains approach speed with undefined warning distance. For infeasible slowing the model retains speed, counts infeasible trials and excludes undefined values from distance summaries. No remaining distance is reported separately from finite braking percentiles. The scenario uses constant grade and braking, no curvature, traffic interaction or road-surface calibration. Stopping b is an independent input. Wet and night defaults require verification. The 300 m comparator may exceed feasible land. On the reference ranges, approach speed has the largest required-distance swing (179.4 m), then comfort (106.1 m), then reaction (66.7 m).

Treatments are conditional scenarios. Two readable signs assume independent response. Strips assume an alert for every non-responder. The entry table imposes an ideal cap with a separate braking check. Neither performance nor local costs have been established. No treatment should be installed from this output alone.

## Roles
## IIT Madras Road Safety Hackathon 2027

**Team:** DATA DOCS

**Theme:** Safer Speeds on Rural Roads and Highways

## Project Overview

GramShield 2.0 is a software-based rural highway safety
screening and decision-support platform designed to
evaluate warning-distance adequacy, vehicle speed
compliance and speed rebound near village entrances.

## Project Links

- [Live Application](https://gramshield.streamlit.app/)
- [Demo Video](https://drive.google.com/file/d/1_t06qM-8E5HweYW8ezQURF0I7WUBsPcn/view?usp=drive_link)
- [Pitch Deck](https://drive.google.com/file/d/1ekLITPl2FQEWRTI2CdfQKP1wmjtb4wkB/view?usp=drive_link)
- [Idea Submission](https://drive.google.com/file/d/1UgYG3uelkpE9FB6JbKMrGLXYBYR7jD3o/view?usp=drive_link)

## Team DATA DOCS

| Name | Designation |
|------|-------------|
| Mallapu Rithika | Team Leader |
| Srishanth Reddy | Team Member |
| GUJJARI VYSHNAVI | Team Member |
| Sanjana Muriki | Team Member |

## Core Modules

- Road Intelligence
- Speed Monitoring
- Safety Simulation
- Safety Analysis

## Project Status

Working software proof of concept with virtual
sensor simulation and mobile remote control.

Physical roadside sensor integration and field
validation are proposed future developments.

A transport engineer verifies standards and geometry, an analyst maintains assumptions and comparisons, a hardware integrator checks timing and scale, and a reviewer signs off on evidence and any field work. These are suggested responsibilities. See docs for the calibration and stakeholder protocols.

The verification suite includes the original 41 tests plus offline screening regression checks. Optional P2 tools and translations remain future work.
