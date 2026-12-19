# GramShield virtual road safety simulation

Go to **Explore GramShield → Speed Monitoring**. The animated road, vehicles, advisories, station readings and reports are synthetic. The road is an illustrative approach with assumed inputs. It has no geographical identity. No hardware is required.

## Two-minute walkthrough

1. **0–30 seconds.** Choose **Automatic Simulation**, keep the default car and choose **Fullscreen**. Start the run. Point out the three stations. At 3× playback the 80 km/h approach, 30 km/h entrance and 50 km/h interior illustrate why checking only the entrance can miss rebound.
2. **30–60 seconds.** Exit fullscreen. Open **Scenario inputs**. Choose a truck or switch to rain. Check the braking assumption in **Advanced Settings**, close inputs and start again. Compare required distance and actual simulated entry speed.
3. **60–90 seconds.** Reset to defaults in the input drawer. Choose **Random mixed traffic**, three vehicles and 6× playback. Show the vehicle IDs, complete journeys, concern counts and candidate measures. Download the session report.
4. **90–120 seconds.** Choose **Mobile Remote Control**. Use the controller link on a second device or the laptop pedals. Start and hold Brake, then release and use Accelerator. The findings depend on actual simulated crossings. A stopped vehicle needs acceleration to continue.

**Reset** clears a run but keeps inputs. **Reset to defaults** restores the scenario. Changing the operating mode or an input clears the current run. Download results first. Changing playback rate does not change simulated time at a gate or the recorded speeds. Switching pages during automatic playback can restore the last acknowledged crossing paused. Closing a session can lose its results.

## Linked safety views

Pair the phone in **Mobile Remote Control**. Keep the same laptop browser tab open and switch directly to **Safety Simulation** or **Safety Analysis** using the app navigation. The phone still controls the virtual car in those views. A new tab or refreshed page can start a separate session. A lost connection or extended delay can pause a drive.

1. **Approach** sets the speed used to model warning distance, recognition and predicted entry. This is the speed at the first virtual station, which can differ from the starting speed. The virtual warning distance and road settings apply. Reaction time and braking capacity remain assumptions.
2. **Village entry** compares your driven speed with the model and the configured target. A short warning and an entry above target despite adequate modelled distance prompt different checks.
3. **Inside village** checks the change over the next 120 m. For example, entering at the target and accelerating above it prompts a review of measures inside the village. Findings describe a synthetic run and cannot establish a cause or verify a real site.

Only confirmed crossings enter the review. The latest vehicle with a crossing sets the scenario. Earlier journeys remain in the report. A missing station stays pending. Comparative Simulation and treatment trials hold approach speed fixed, then vary reaction, braking and compliance with the study assumptions and seeds. They screen entry conditions only. A visibility limit can lower the model target while station compliance still uses the configured drive target. The sensitivity chart uses the linked journey as its reference.

**Audit Report** includes a separate synthetic drive section in the HTML and a drive analysis CSV with timestamps, speeds, differences and review notes. The site inventory, ranking and printable site cards remain independent. Turn off **Use Speed Monitoring readings** to work with the study alone. New drives link automatically. Reset, changing the site, or editing drive inputs clears the old run. Download it first.

## Phone setup

**Private preview** uses two codes. Open the first in Safari or Chrome with the same ChatGPT account as the laptop. Once the app opens, click **Show controller QR** on the laptop and scan again in that browser. If you are already signed in you can go directly to the second code. If the first page returns 404, check the account in that browser or use the Wi-Fi launcher below. The private preview cannot grant access to another account. A laptop refresh requires a fresh controller link.

**Local Wi-Fi** uses one controller QR, with no account required.


### Private Wi-Fi demo without a ChatGPT login

1. On the laptop in **Speed Monitoring → Mobile Remote Control**, select **Download Wi-Fi ZIP**. Extract the full folder. Use Python 3.12. The launcher installs any missing requirements into a project virtual environment on first use, which can require internet access.
2. Connect both devices to a trusted private Wi-Fi network or personal hotspot. Other devices on the network may reach the app. A guest or campus network can isolate devices. Never forward a port to the internet.
3. On Windows, double-click **Start_WiFi.cmd**. On macOS or Linux, run `python3.12 start_wifi.py` from the extracted folder. If prompted, select the laptop’s Wi-Fi IPv4 address. If necessary, specify it using `--address`. Allow the app through the firewall only on trusted private networks.
4. Use the laptop page opened by the launcher or open the printed address. Keep the terminal running. In this local app, choose **Speed Monitoring → Mobile Remote Control → Show QR code**. Scan this new code. A previous hosted code still opens the private preview. The new address starts with the laptop’s private IP and does not require ChatGPT. Do not use localhost or 127.0.0.1 on a phone.
5. Wait for **Connected**, then tap **Start**. Hold **Accelerator** to speed up or **Brake** to slow down. Release to coast. **Pause** freezes the run and **Reset** restores the starting point. Keep both screens active. Press Ctrl+C in the laptop terminal to stop the local server.

Treat the link as a secret. Switch to automatic mode to close the current pairing. Generate a new code if the laptop session is reloaded or restarted.

- Each browser communicates over its Streamlit WebSocket with the same Python process. One active remote may control a room. The server accepts a heartbeat from the controller before showing a connection. Stale pedal inputs expire. Losing the active controller pauses a running journey after a timeout. Browser throttling or poor networks may delay controls. The laptop buttons and up/down keys with the road panel focused also work. There is no motion-sensor control. QR codes are generated locally using the bundled qrcode-generator 2.0.4 library under its MIT license in virtual_panel/vendor.
- Sessions are in memory, intended for a single Streamlit server. Use a trusted network. Do not expose the local server directly on the public internet.

## Model and limitations

- Scenario inputs use the existing five classes and their assumed central reaction and dry/wet comfort braking values from `config/vehicle_classes.json`. The adjustable net acceleration defaults in m/s² are 1.0 for a car, 1.8 for a motorcycle, 0.7 for a bus, 0.6 for a loaded truck and 0.4 for a tractor. These are demonstration assumptions with no field calibration. Choose realistic starting speeds for each vehicle.
- The virtual warning distance defaults to 200 m for demonstration and can inherit an explicit site distance edit. It can be adjusted independently without writing synthetic geometry to the survey inventory. Grade affects effective braking. Automatic driving uses the shared sign recognition and slowing-distance functions. Clear, rain, fog and night default to 100, 50, 20 and 50 m sight respectively. Rain uses wet braking. Night and fog retain dry friction. A warning can remain readable at night. The sight bound is advisory.
- Station 1 is the warning location, station 2 is the entrance and station 3 lies 120 m farther inside. Start and finish are 40 m before and 30 m after the gates. Each leg is drawn to fit a fixed area. Symbols and spacing are schematic. The crossing reference is the vehicle centre. The synthetic UTC epoch is 1 January 2026.
- Responsible drivers brake after reacting to a recognised warning. Non-responders coast. Partial reduction aims halfway from approach speed to target. Rebound drivers accelerate after entry up to the lower of approach speed and target plus 20 km/h, subject to the remaining distance. A selected behaviour cannot guarantee a finding. Mixed batches shuffle the three original behaviours in groups of three. Batches contain 1–30 sequential, independently identified vehicles. For automatic multi-vehicle runs the seed controls uniform variations of up to 5 km/h and 0.25 s within valid bounds.
- Manual control uses the configured start speed, acceleration and grade-adjusted braking with a 0–200 km/h operating range. Pedals directly control the vehicle. Reaction time and sign recognition inform the advisory only. Manual runs depend on user timing. Coasting holds speed. The browser animates between server updates and responds to local pedal presses immediately. The Python engine times presses and releases on receipt and calculates each gate crossing. On a slow connection the display may briefly differ from the confirmed state. The display stops projecting after one second without a fresh update. Stale pedal inputs expire after 0.85 seconds. There is no interaction between vehicles.
- The validator and speed behaviour engine are shared with CSV and serial ingestion. Ideal crossing messages carry source synthetic, quality assumed and scale full. No raw IR pulse timing, sensor noise, missed triggers, calibration or real serial communication is simulated. The existing CSV, sample and optional PySerial paths remain in the project outside the two visible modes. No field or ESP32 testing is implied.
- The live entry metric uses vehicles reaching station 2. Session report rates and means exclude incomplete journeys. The report shows monitored, complete and incomplete counts separately. The existing rebound flag detects a rise above the entrance reading and the target. Persistent excess means all three readings exceed target. In the virtual diagnostics, a vehicle already over target that never slowed before accelerating farther is classified as persistent excess alone. A partial reduction followed by a rise can meet both criteria. A reduction is approach speed minus entry speed. The HTML session report, CSV audit, CSV readings and newline JSON are local downloads. No report changes the corridor audit or estimates safety impact.

## Station 3 and deployment

The station 3 result appears when the vehicle crosses the inside sensor, 120 m beyond the entry. It uses the two village readings and the drive target. A red warning identifies rebound, persistent excessive speed or an entry above target. Green confirms both village readings met the target. In a batch the latest flagged vehicle stays visible, with its ID and the number flagged among completed journeys. Pending trips do not count. Reset clears the notice.

Use a single running Streamlit process for the laptop and phone. Both connections must reach that same process because the controller relay is in memory. Configure the host to support WebSockets and avoid sleep during a demo. Use HTTPS for an internet deployment. Keep the pairing link private. Test the final host on both devices. Restarting the server loses in-memory sessions and requires a fresh pairing. Keep the laptop tab active when switching between Speed Monitoring, Safety Simulation and Safety Analysis, and leave the drive link enabled for updates. A connection interruption or long delay can pause the drive.
