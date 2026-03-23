from time import sleep
import RPi.GPIO as GPIO
import sys
import os
import threading
try:
    import termios
    import tty
    import select
    HAS_TERMIOS = True
except ImportError:
    HAS_TERMIOS = False

step_max = 21500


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

# Load delay from environment variable or use default
ENV_DELAY_KEY = "STEPPER_MOTOR_DELAY"
default_delay = 0.000050
# delay = float(os.environ.get(ENV_DELAY_KEY, default_delay))
delay = default_delay

# Load step tracker from environment variable or use default
ENV_STEPS_KEY = "STEPPER_MOTOR_STEPS"
default_steps = 0
steps = int(os.environ.get(ENV_STEPS_KEY, default_steps))

# Shared delay variable for thread-safe updates
delay_lock = threading.Lock()
current_delay = delay

# Shared direction variable for thread-safe updates
direction_lock = threading.Lock()
current_direction = None  # Will be set based on command line arg

# Shared step counter for thread-safe updates
steps_lock = threading.Lock()
current_steps = steps

def save_delay_to_env(delay_value):
    """Save delay to environment variable"""
    os.environ[ENV_DELAY_KEY] = str(delay_value)
    # Also save to a file for persistence across shell sessions
    try:
        with open(os.path.expanduser("~/.stepper_motor_delay"), "w") as f:
            f.write(str(delay_value))
    except:
        pass

def load_delay_from_file():
    """Load delay from file if it exists"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_delay"), "r") as f:
            return float(f.read().strip())
    except:
        return None

def save_steps_to_env(steps_value):
    """Save step counter to environment variable"""
    os.environ[ENV_STEPS_KEY] = str(steps_value)
    # Also save to a file for persistence across shell sessions
    try:
        with open(os.path.expanduser("~/.stepper_motor_steps"), "w") as f:
            f.write(str(steps_value))
    except:
        pass

def load_steps_from_file():
    """Load step counter from file if it exists"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_steps"), "r") as f:
            return int(f.read().strip())
    except:
        return None

# Try to load from file first, then env, then default
file_delay = load_delay_from_file()
if file_delay is not None:
    delay = file_delay
    current_delay = delay
    os.environ[ENV_DELAY_KEY] = str(delay)

# Try to load steps from file first, then env, then default
file_steps = load_steps_from_file()
if file_steps is not None:
    steps = file_steps
    current_steps = steps
    os.environ[ENV_STEPS_KEY] = str(steps)

GPIO.setmode(GPIO.BCM)
GPIO.setup(DIR, GPIO.OUT)
GPIO.setup(STEP, GPIO.OUT)
GPIO.setup(MS1, GPIO.OUT)
GPIO.setup(MS2, GPIO.OUT)
GPIO.setup(MS3, GPIO.OUT)
GPIO.setup(EN, GPIO.OUT)

try:
    if len(sys.argv) < 2:
        print("Usage: python test.py <up|down>")
        sys.exit(1)
    
    command = sys.argv[1].strip().lower()
    
    if command not in ["up", "down"]:
        print("Error: Command must be 'up' or 'down'")
        sys.exit(1)

    if command == "up":
        if current_steps >= step_max:
            print(f"Error: Cannot start in UP direction: already at maximum (16150)")
            sys.exit(1)
        GPIO.output(DIR, CW)
        with direction_lock:
            current_direction = "up"
    elif command == "down":
        if current_steps <= 0:
            print(f"Error: Cannot start in DOWN direction: already at minimum (-500)")
            sys.exit(1)
        GPIO.output(DIR, CCW)
        with direction_lock:
            current_direction = "down"
except KeyboardInterrupt:
    # GPIO.output(EN, 1)
    sys.exit(1)



GPIO.output(MS1, 1)
GPIO.output(MS2, 1)
GPIO.output(MS3, 1)
GPIO.output(EN, 0)

step_count = SPR

# Save original terminal settings (only if TTY is available)
old_settings = None
has_tty = HAS_TERMIOS and sys.stdin.isatty()
if has_tty:
    try:
        old_settings = termios.tcgetattr(sys.stdin)
    except:
        has_tty = False
running = True

def keyboard_listener():
    """Monitor keyboard input for arrow keys, u/d keys, 0 key, and Ctrl+C"""
    global current_delay, running, current_direction, current_steps
    if not has_tty:
        return  # Skip keyboard listener if no TTY available
    
    try:
        tty.setraw(sys.stdin.fileno())
    except:
        return  # If we can't set raw mode, exit the listener
    
    try:
        while running:
            if select.select([sys.stdin], [], [], 0.1)[0]:
                key = sys.stdin.read(1)
                if key == '\x03':  # Ctrl+C
                    running = False
                    print("\nCtrl+C detected, stopping...", end='', flush=True)
                    break
                elif key == 'u' or key == 'U':  # Switch to up direction
                    with steps_lock:
                        if current_steps >= step_max:
                            print(f"\nCannot move UP: already at maximum (16150)", end='', flush=True)
                        else:
                            with direction_lock:
                                current_direction = "up"
                                GPIO.output(DIR, CW)
                            print(f"\nDirection changed to UP", end='', flush=True)
                elif key == 'd' or key == 'D':  # Switch to down direction
                    with steps_lock:
                        if current_steps <= 0:
                            print(f"\nCannot move DOWN: already at minimum (-500)", end='', flush=True)
                        else:
                            with direction_lock:
                                current_direction = "down"
                                GPIO.output(DIR, CCW)
                            print(f"\nDirection changed to DOWN", end='', flush=True)
                elif key == '0':  # Reset step counter
                    with steps_lock:
                        current_steps = 0
                        save_steps_to_env(current_steps)
                    print(f"\nStep counter reset to 0", end='', flush=True)
                elif key == '\x1b':  # ESC sequence start
                    key2 = sys.stdin.read(1)
                    if key2 == '[':
                        key3 = sys.stdin.read(1)
                        with delay_lock:
                            if key3 == 'A':  # Up arrow
                                current_delay = current_delay / 2.0
                                if current_delay < 0.00001:
                                    current_delay = 0.00001
                                save_delay_to_env(current_delay)
                                print(f"\nSpeed doubled! New delay: {current_delay:.6f}s", end='', flush=True)
                            elif key3 == 'B':  # Down arrow
                                current_delay = current_delay * 2.0
                                if current_delay > 1.0:
                                    current_delay = 1.0
                                save_delay_to_env(current_delay)
                                print(f"\nSpeed halved! New delay: {current_delay:.6f}s", end='', flush=True)
    except:
        pass

# Start keyboard listener thread (only if TTY is available)
print(f"Starting motor control. Current delay: {current_delay:.6f}s")
print(f"Current step count: {current_steps}\n")
if has_tty:
    print("Controls:")
    print("  UP arrow   - Double speed")
    print("  DOWN arrow - Half speed")
    print("  'u' key    - Switch to UP direction")
    print("  'd' key    - Switch to DOWN direction")
    print("  '0' key    - Reset step counter")
    print("  Ctrl+C     - Stop\n")
    keyboard_thread = threading.Thread(target=keyboard_listener, daemon=True)
    keyboard_thread.start()
else:
    print("Running in non-interactive mode (no TTY available)\n")

# Track last printed step count (in multiples of 50)
with steps_lock:
    last_printed_step = (current_steps // 50) * 50

try:
    for x in range(step_count * 100):
        if not running:
            break
            
        with delay_lock:
            loop_delay = current_delay
        
        # Check limits before stepping
        with direction_lock:
            dir = current_direction
        with steps_lock:
            can_move = True
            if dir == "up" and current_steps >= step_max:
                # Reverse DIR to prevent pushing against upper limit
                GPIO.output(DIR, CCW)
                # Switch to full-step mode for quieter holding
                GPIO.output(MS1, 1)
                GPIO.output(MS2, 1)
                GPIO.output(MS3, 1)
                print(f"\nUpper limit reached at {current_steps} steps")
                break
            elif dir == "down" and current_steps <= 0:
                # Reverse DIR to prevent pushing against lower limit
                GPIO.output(DIR, CW)
                # Switch to full-step mode for quieter holding
                GPIO.output(MS1, 1)
                GPIO.output(MS2, 1)
                GPIO.output(MS3, 1)
                print(f"\nLower limit reached at {current_steps} steps")
                break
            
            # Slow down to 1/3 speed between 26000 and step_max
            if current_steps >= 26000 and current_steps < step_max:
                loop_delay = loop_delay * 4.0

            if current_steps >= 29000 and current_steps < step_max:
                loop_delay = loop_delay * 6.0



        
        if can_move:
            # Restore full-step mode when moving (maximum torque)
            GPIO.output(MS1, 1)
            GPIO.output(MS2, 1)
            GPIO.output(MS3, 1)
            # Restore correct DIR based on direction when moving
            with direction_lock:
                if current_direction == "up":
                    GPIO.output(DIR, CW)
                elif current_direction == "down":
                    GPIO.output(DIR, CCW)
            
            GPIO.output(STEP, GPIO.HIGH)
            sleep(loop_delay)
            GPIO.output(STEP, GPIO.LOW)
            sleep(loop_delay)
            
            # Update step counter based on direction
            with steps_lock:
                if dir == "up":
                    current_steps += 1
                elif dir == "down":
                    current_steps -= 1
                
                # Print when crossing 50-step boundaries
                current_fifty = (current_steps // 50) * 50
                if current_fifty != last_printed_step:
                    print(f"\rStep count: {current_steps}", end='', flush=True)
                    last_printed_step = current_fifty
                
                # Save periodically (every 100 steps) to reduce file I/O
                if x % 100 == 0:
                    save_steps_to_env(current_steps)
except KeyboardInterrupt:
    running = False
    # GPIO.output(EN, 1)
    print("\nStopped by user")
finally:
    # Restore terminal settings (only if TTY was available)
    running = False
    if has_tty and old_settings is not  None:
        try:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        except:
            pass  # Ignore errors when restoring terminal settings
    # Disable motor
    # GPIO.output(EN, 1)
    # Save final delay and steps
    with delay_lock:
        save_delay_to_env(current_delay)
    with steps_lock:
        save_steps_to_env(current_steps)
    print(f"\nFinal delay saved: {current_delay:.6f}s")
    print(f"Final step count saved: {current_steps}")




