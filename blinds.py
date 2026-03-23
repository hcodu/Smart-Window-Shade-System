from time import sleep
import RPi.GPIO as GPIO
import sys
import os

# Limits
step_max = 23500
step_min = 0

# ----- PIN SETUP ----------
DIR = 21   # Direction GPIO Pin
STEP = 20  # Step GPIO Pin
MS1 = 16   # Microstep 1 GPIO Pin
MS2 = 12
MS3 = 1
EN = 7

CW = 1     # Clockwise Rotation
CCW = 0    # Counterclockwise Rotation

SPR = 1600   # Steps per Revolution (360 / 7.5)

# Load delay from file or use default
default_delay = 0.000001
delay = default_delay

def load_delay_from_file():
    """Load delay from file if it exists"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_delay"), "r") as f:
            return float(f.read().strip())
    except:
        return None

def save_delay_to_file(delay_value):
    """Save delay to file"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_delay"), "w") as f:
            f.write(str(delay_value))
    except:
        pass

# Load delay from file if it exists
file_delay = load_delay_from_file()
if file_delay is not None:
    delay = file_delay

# Load step counter from file or use default
default_steps = 0
steps = default_steps

def load_steps_from_file():
    """Load step counter from file if it exists"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_steps"), "r") as f:
            return int(f.read().strip())
    except:
        return None

def save_steps_to_file(steps_value):
    """Save step counter to file"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_steps"), "w") as f:
            f.write(str(steps_value))
    except:
        pass

# Load steps from file if it exists
file_steps = load_steps_from_file()
if file_steps is not None:
    steps = file_steps

# GPIO Setup
GPIO.setmode(GPIO.BCM)
GPIO.setup(DIR, GPIO.OUT)
GPIO.setup(STEP, GPIO.OUT)
GPIO.setup(MS1, GPIO.OUT)
GPIO.setup(MS2, GPIO.OUT)
GPIO.setup(MS3, GPIO.OUT)
GPIO.setup(EN, GPIO.OUT)

# Parse command line argument
if len(sys.argv) < 2:
    print("Usage: python blinds.py <up|down>")
    sys.exit(1)

command = sys.argv[1].strip().lower()

if command not in ["up", "down"]:
    print("Error: Command must be 'up' or 'down'")
    sys.exit(1)

# Set direction based on command
if command == "up":
    if steps >= step_max:
        print(f"Error: Cannot start in UP direction: already at maximum ({step_max})")
        sys.exit(1)
    GPIO.output(DIR, CW)
    direction = "up"
elif command == "down":
    if steps <= step_min:
        print(f"Error: Cannot start in DOWN direction: already at minimum ({step_min})")
        sys.exit(1)
    GPIO.output(DIR, CCW)
    direction = "down"

# Configure microstep mode (1/16 microstep)
GPIO.output(MS1, 1)
GPIO.output(MS2, 1)
GPIO.output(MS3, 1)
GPIO.output(EN, 0)

# Main loop
step_count = SPR
current_steps = steps
last_printed_step = (current_steps // 50) * 50

# Ramp parameters
RAMP_UP_STEPS = 4000  # Number of steps to ramp up from start
RAMP_DOWN_STEPS = 4000  # Number of steps before limit to start ramping down
RAMP_UP_MULTIPLIER = 8.0  # Start delay multiplier (8x slower at start)
RAMP_DOWN_MULTIPLIER = 4.0  # Maximum delay multiplier when ramping down

# Track steps since start for ramp-up
steps_since_start = 0

print(f"Starting motor control. Delay: {delay:.6f}s")
print(f"Current step count: {current_steps}")
print("Press Ctrl+C to stop\n")

try:
    for x in range(step_count * 100):
        # Check limits before stepping
        if direction == "up" and current_steps >= step_max:
            # Switch to microstep mode for quieter holding
            GPIO.output(MS1, 1)
            GPIO.output(MS2, 1)
            GPIO.output(MS3, 1)
            print(f"\nUpper limit reached at {current_steps} steps")
            # Wait 3 seconds before disabling the motor
            sleep(1.5)
            # Disable the motor
            GPIO.output(EN, 1)
            break
        elif direction == "down" and current_steps <= step_min:
            # Switch to microstep mode for quieter holding
            GPIO.output(MS1, 1)
            GPIO.output(MS2, 1)
            GPIO.output(MS3, 1)
            print(f"\nLower limit reached at {current_steps} steps")
            break
        
        # Calculate ramp-up delay (gradually increase speed from start)
        ramp_up_delay = delay
        if steps_since_start < RAMP_UP_STEPS:
            # Linear ramp-up: start slow, gradually reach target speed
            # At step 0: delay = delay * RAMP_UP_MULTIPLIER (slowest)
            # At step RAMP_UP_STEPS: delay = delay (target speed)
            progress = steps_since_start / RAMP_UP_STEPS
            ramp_factor = RAMP_UP_MULTIPLIER * (1.0 - progress) + 1.0 * progress
            ramp_up_delay = delay * ramp_factor
        
        # Calculate ramp-down delay (gradually decrease speed near limits)
        ramp_down_delay = delay
        if direction == "up":
            steps_to_limit = step_max - current_steps
            if steps_to_limit < RAMP_DOWN_STEPS and steps_to_limit > 0:
                # Linear ramp-down: gradually slow down as approaching limit
                # At RAMP_DOWN_STEPS away: delay = delay (normal speed)
                # At 0 steps away: delay = delay * RAMP_DOWN_MULTIPLIER (slowest)
                progress = steps_to_limit / RAMP_DOWN_STEPS
                ramp_factor = 1.0 * progress + RAMP_DOWN_MULTIPLIER * (1.0 - progress)
                ramp_down_delay = delay * ramp_factor
        elif direction == "down":
            steps_to_limit = current_steps - step_min
            if steps_to_limit < RAMP_DOWN_STEPS and steps_to_limit > 0:
                # Linear ramp-down: gradually slow down as approaching limit
                progress = steps_to_limit / RAMP_DOWN_STEPS
                ramp_factor = 1.0 * progress + RAMP_DOWN_MULTIPLIER * (1.0 - progress)
                ramp_down_delay = delay * ramp_factor
        
        # Use the maximum delay (slowest speed) when both ramps are active
        loop_delay = max(ramp_up_delay, ramp_down_delay)
        
        # Apply existing speed adjustments near upper limit (if still applicable)
        if direction == "up":
            if current_steps >= 26000 and current_steps < step_max:
                loop_delay = max(loop_delay, delay * 4.0)
            if current_steps >= 29000 and current_steps < step_max:
                loop_delay = max(loop_delay, delay * 6.0)
        
        # Restore microstep mode when moving
        GPIO.output(MS1, 1)
        GPIO.output(MS2, 1)
        GPIO.output(MS3, 1)
        
        # Step the motor
        GPIO.output(STEP, GPIO.HIGH)
        sleep(loop_delay)
        GPIO.output(STEP, GPIO.LOW)
        sleep(loop_delay)
        
        # Update step counter and ramp-up tracker
        if direction == "up":
            current_steps += 1
        elif direction == "down":
            current_steps -= 1
        
        # Increment steps since start for ramp-up
        steps_since_start += 1
        
        # Print when crossing 50-step boundaries
        current_fifty = (current_steps // 50) * 50
        if current_fifty != last_printed_step:
            print(f"\rStep count: {current_steps}", end='', flush=True)
            last_printed_step = current_fifty
        
        # Save periodically (every 100 steps) to reduce file I/O
        if x % 100 == 0:
            save_steps_to_file(current_steps)

except KeyboardInterrupt:
    print("\nStopped by user")
finally:
    # Disable the motor
    GPIO.output(EN, 1)
    # Save final delay and steps
    save_delay_to_file(delay)
    save_steps_to_file(current_steps)
    print(f"\nFinal delay saved: {delay:.6f}s")
    print(f"Final step count saved: {current_steps}")

