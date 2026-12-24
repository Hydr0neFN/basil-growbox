**English** · [繁體中文](README.zh-TW.md)

# Basil grow-box: ebb-and-flow irrigation on an ESP8266

I grow basil indoors with no daylight at all. When the soil probe says dry, one small pump floods the pot's tray from below, switches off, and gravity takes the water back down the same tube. An ESP8266 runs the loop and reports to Home Assistant. The watering was the easy part. Keeping the chip from resetting whenever a second program talked to it was not.

<img src="docs/img/rig-hero.jpg" width="520" alt="The grow-box: four ring lamps on telescopic stalks around a terracotta pot of leggy basil, the pot rim wrapped in foil and sitting in a white plastic bucket that serves as the flood tray. An ESP8266 board with a small OLED and a blue relay module hangs on the left post. Under the shelf, a black whey tub with electronics on its lid is the water tank.">

*2026-09-20. The black tub under the shelf is the tank. The foil was a fungus-gnat barrier. The OLED's `TANK -0.0%` is a real bug, explained in [Known issues](docs/known-issues.md): the sensor had died and the screen printed `-nan%`.*

## One pump, one tube

![Cross-section: the tank below holds the pump and an HC-SR04 on its lid; one tube goes up to the tray. Pump on floods the tray, pump off lets it siphon back.](docs/img/hydraulics.png)

The loop closes on soil moisture. Volume is too coarse to control: one flood moves the probe only about 5% of its range, and the ultrasonic sensor's ~0.3 cm resolution is a big slice of a ~2 cm dose. So it floods a fixed dose, waits, reads, and goes again.

```mermaid
flowchart TD
  C{"every 10 min, 08:00-24:00: soil below 30%, enough water, no fault, lockout over?"} -- yes --> F["flood: stop at dose, 6 cm floor or 120 s"]
  F --> D["drain: pump off, wait 3 min"]
  D --> S["soak 10 min, then read the soil"]
  S --> T{"soil at 45% or above, or 5 cycles done?"}
  T -- no --> F
  T -- yes --> E["check the water came back"]
```

- A 1.8 cm dose setting draws ~1.9 cm (~247 ml) in ~34 s. About 6 s of that is clearing air from the empty siphon tube.
- If the level has not moved after 20 s, the pump has lost its prime. It stops for 3 s and tries again, three times at most.
- The thresholds (`Water below` 30%, `Stop at` 45%, `Lockout` 12 h in the yaml, 5 h on my device) are Home Assistant numbers, so they change without reflashing.

## The box that reset when someone else said hello

The ESP8266 kept resetting, several times an hour in bursts, with 86 to 113 minutes of clean running between them. Ping answered in 1 to 2 ms the whole time while every API handshake failed. The rails measured fine under load (3.29 V on 3V3), so it was not an obvious brownout.

The trigger turned out to be a second client:

```mermaid
sequenceDiagram
  participant HA as Home Assistant
  participant B as basil (ESP8266)
  participant S as second client
  HA->>B: API session held
  S->>B: Noise handshake
  B--xB: Exception reset
  B--xHA: connection gone
```

23 hours and 878 log lines without an exception reset, then I connected a second client and got three in three minutes. Removing `captive_portal:` freed 2008 B of static RAM (48900 → 46892 B) and 40922 B of flash, and the device then ran 12.8 hours straight with Home Assistant alone.

The rule is exactly one API client, ever. Stopping the other one is not enough until the device's own keepalive expires. **The trigger is established; the mechanism is not.** The rejected hypotheses, and one heap claim withdrawn after checking, are in [the stability analysis](docs/stability.md).

## What guards the pump

- A 6 cm floor checked every 2 s, because a submersible pump dies in seconds when dry.
- An independent 130 s watchdog.
- A drain-fault latch: if more than 60% of a dose has not returned after the drain wait, automatic watering stops.
- A tank-empty alert, a 5-cycle cap, and a soil reading that goes "unknown" when the probe is out of the soil.
- Plumbing: the tank sits below the tray, so power off means drained.

The one thing that would catch a welded relay contact, an overflow port from the tray back to the tank, **is not built yet.** Details in [Watering and interlocks](docs/watering.md).

## Gnats, foil, stones

Fungus gnats moved in. I dropped the watering thresholds to starve the larvae of wet topsoil and covered the surface with pin-holed foil (holes of 1 mm or less, so it still breathes). By November the gnats were gone, a stone layer had taken over as the barrier, and the thresholds went back up.

<img src="docs/img/rig-earlier.jpg" width="360" alt="The same rig before the foil: bushy young basil seedlings in bare dark potting soil, with the soil probe connector clipped to the rim.">

*Before the foil. The seedlings are shorter and bushier than in the photo at the top.*

## Light

Four ring lamps draw 6.2 W together, about a tenth of the 60 W on the box, roughly 10.4 mol/m²/day at the current 15.5 h (09:00 to 00:30, set 2026-12-24). That is under the 12 to 16 basil wants, and optimistic. The rings need to sit about 10 cm above the canopy; the leggy stems in the top photo are what happens otherwise. Home Assistant owns the schedule after [two firmware designs failed](docs/grow-light.md).

## Hardware

| Part | Model | Notes |
|---|---|---|
| MCU | NodeMCU v3 (Lolin), ESP8266EX | USB (CH340) once, OTA after |
| Soil moisture | HW-390 capacitive v2.0 | on **3V3**, not 5V |
| Tank level | HC-SR04 | 5V, 1k/2k divider on ECHO |
| Box climate | DHT11 | box air |
| Display | SSD1306 0.96" OLED, I2C 0x3C | mounted portrait |
| Relays | SRD-05VDC-SL-C 4-channel, 2 used | JD-VCC jumper removed |
| Pump | submersible 2.5-6V, ~3W | M7 flyback diode |
| Converters | 2× LM2596S + RY8326 5V/3A | off one 12V supply |
| Tank | ON Gold Standard 900g whey tub | ~130 cm² measured, 1 cm ≈ 130 ml |
| Tray | PP container, ~500 ml | ~200 ml usable around the pot |

Pinout, the wiring mistakes that destroy parts, power and OLED: [hardware notes](docs/hardware.md). Every connection: [`docs/WIRING.txt`](docs/WIRING.txt) (bilingual ASCII; it still quotes the geometric ~143 cm², the firmware uses the measured 130).

Home Assistant gets the sensors, a grow-light switch, five tunable numbers and four buttons. The pump is deliberately not exposed. [Entities and alerts](docs/home-assistant.md).

## Build

```sh
cp secrets.yaml.example secrets.yaml
openssl rand -base64 32    # paste as basil_api_key; the placeholder is rejected
# also set wifi_ssid, wifi_password and fallback_password

esphome run basil.yaml --device COM15        # first flash, over USB
esphome run basil.yaml --device basil.local  # later, over OTA
```

Always pass `--device`; without it ESPHome asks interactively. Set your own timezone and SNTP server in `basil.yaml`. There is no OTA password on purpose: on my LAN, the risk of losing the password outweighs the risk of someone pushing firmware.

OTA and the three Python helpers (`trigger-water.py`, `watch-water.py`, `set-numbers.py`) are API clients too. Block Home Assistant first and wait for the device to let go, or you reset it. A clean upload took 18.34 s after ~80 s plus ~2 minutes of waiting. Longer is safer: one reset still came at three minutes ([procedure](docs/ota.md)).

`basil-bench.yaml` is the old bench build for calibration (sensors, a hold-to-run pump button, a local web page). Do not flash it onto the finished rig.

## Still open

- Why a second handshake crashes it: code fault or failed allocation.
- `pump_min_cm` is still a guess (6).
- The overflow port.

Built in September 2026; the newest measurement in this repo is from 2026-11-20. Outages, including three hours that were one loose connector: [Known issues](docs/known-issues.md). MIT, see [LICENSE](LICENSE).
