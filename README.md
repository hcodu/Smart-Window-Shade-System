# Smart Window Shade System

A motorized window shade controller built on a Raspberry Pi 4 that drives a NEMA 17 stepper motor via an A4988 driver to raise and lower a curtain hung from a wooden dowel rod. Features soft start/stop ramping, persistent step tracking, and an interactive speed control interface.

---

## Table of Contents

- [How It Works](#how-it-works)
- [Hardware](#hardware)
  - [Bill of Materials (BOM)](#bill-of-materials-bom)
  - [CAD Models & Drawings](#cad-models--drawings)
  - [Wiring](#wiring)
- [Software](#software)
  - [Scripts](#scripts)
  - [GPIO Pin Map](#gpio-pin-map)
- [Setup & Usage](#setup--usage)
- [Configuration](#configuration)

---

## How It Works

The NEMA 17 stepper motor is mounted to the curtain rod via a 3D printed bracket. A 1-inch wooden dowel rod (~4 ft) is coupled to the motor shaft and spans the width of the window, holding the curtain. The opposite end of the dowel is supported by a 3D printed bearing bracket attached to the curtain rod.

When `blinds.py up` or `blinds.py down` is run, the motor turns the dowel to roll the curtain up or down. The system tracks the absolute step position in `~/.stepper_motor_steps` so it always knows where the shade is, even after a reboot. Soft ramp-up and ramp-down logic prevents jerking at start and stop.

---

## Hardware

### Bill of Materials (BOM)

| # | Item | Description | Qty |
|---|------|-------------|-----|
| 1 | Curtain Rod | COTS standard curtain rod | 1 |
| 2 | Curtain | COTS curtain | 1 |
| 3 | NEMA 17 Stepper Motor | Motor to drive the dowel rod | 1 |
| 4 | A4988 Stepper Driver | Motor driver for the NEMA 17 | 1 |
| 5 | Raspberry Pi 4 | Main compute board running all software | 1 |
| 6 | 3D Printed Case | Enclosure for the Raspberry Pi and A4988 driver | 1 |
| 7 | Wooden Dowel Rod | 1 in diameter, circular, ~4 ft long | 1 |
| 8 | 3D Printed Motor Bracket | Mounts NEMA 17 to the curtain rod on the motor side | 1 |
| 9 | 3D Printed Bearing Bracket | Attaches the dowel rod to a bearing on the non-motor side, mounted to curtain rod | 1 |
| 10 | Flex/Rigid Coupling | Connects the 3D printed motor adapter to the NEMA 17 shaft | 1 |

> Two 3D printed brackets total — one motor-side mount and one bearing-side support. A separate adapter piece interfaces the coupling to the dowel rod on the motor side.

---

### CAD Models & Drawings

> Add CAD files and drawings here.

#### 3D Printed Parts

| Part | File | Notes |
|------|------|-------|
| Motor Bracket | *(add file path or link)* | Mounts NEMA 17 to the curtain rod |
| Bearing Bracket | *(add file path or link)* | Supports non-motor end of dowel, attaches to curtain rod |
| Motor Adapter | *(add file path or link)* | Interfaces the coupling to the dowel rod on the motor side |
| RPi / Driver Case | *(add file path or link)* | Enclosure for Pi 4 and A4988 |

#### Assembly Drawings

> Add engineering drawings or annotated photos here.

---

### Wiring

The A4988 driver connects to the Raspberry Pi GPIO (BCM numbering):

| A4988 Pin | RPi GPIO (BCM) | Purpose |
|-----------|---------------|---------|
| DIR | 21 | Direction control |
| STEP | 20 | Step pulse |
| MS1 | 16 | Microstep select 1 |
| MS2 | 12 | Microstep select 2 |
| MS3 | 1 | Microstep select 3 |
| EN | 7 | Enable (active low) |

Motor runs in **1/16 microstep mode** (MS1, MS2, MS3 all HIGH) for smooth and quiet operation. 1600 steps per revolution.

---

## Software

### Scripts

| Script | Usage | Description |
|--------|-------|-------------|
| `blinds.py` | `python3 blinds.py <up\|down>` | **Primary script.** Moves shade up or down with soft ramp-up/ramp-down. Enforces step limits (0–23500). |
| `test.py` | `python3 test.py <up\|down>` | Interactive test script with live keyboard speed control (arrow keys) and direction switching (u/d keys). |
| `get_steps.py` | `python3 get_steps.py` | Prints the current saved step position. |
| `set_steps.py` | `python3 set_steps.py` | Resets the step counter to 0. Run after manually homing the shade. |
| `disable.py` | `python3 disable.py` | Disables the motor by setting the EN pin HIGH (releases holding torque). |

### GPIO Pin Map

```
NEMA 17 / A4988
  DIR  → GPIO 21
  STEP → GPIO 20
  MS1  → GPIO 16
  MS2  → GPIO 12
  MS3  → GPIO 1
  EN   → GPIO 7
```

---

## Setup & Usage

### 1. Install Dependencies

```bash
pip install RPi.GPIO
```

### 2. Home the Shade

Manually lower the shade to its fully-down position, then reset the step counter:

```bash
python3 set_steps.py
```

### 3. Move the Shade

```bash
# Raise the shade
python3 blinds.py up

# Lower the shade
python3 blinds.py down
```

The script will run until it hits the configured step limit, then disable the motor and exit. Press **Ctrl+C** to stop early.

### 4. Check Current Position

```bash
python3 get_steps.py
```

### 5. Disable Motor (Release Holding Torque)

```bash
python3 disable.py
```

---

## Configuration

Edit the top of `blinds.py` to adjust travel limits and ramp behavior:

```python
step_max = 23500        # Maximum steps (fully raised position)
step_min = 0            # Minimum steps (fully lowered position)

SPR = 1600              # Steps per revolution (1/16 microstep mode)
default_delay = 0.000001  # Base step delay in seconds (lower = faster)

RAMP_UP_STEPS = 4000    # Steps over which to ramp up from a stop
RAMP_DOWN_STEPS = 4000  # Steps before the limit to begin ramping down
RAMP_UP_MULTIPLIER = 8.0   # How much slower to start (8x = 1/8 speed at step 0)
RAMP_DOWN_MULTIPLIER = 4.0 # How much slower to stop near the limit
```

Step position and delay are persisted to `~/.stepper_motor_steps` and `~/.stepper_motor_delay` so settings survive reboots.
