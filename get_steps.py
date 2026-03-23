#!/usr/bin/env python3
import os

def load_steps_from_file():
    """Load step counter from file if it exists"""
    try:
        with open(os.path.expanduser("~/.stepper_motor_steps"), "r") as f:
            return int(f.read().strip())
    except:
        return None

# Try to load from file first, then env, then default
file_steps = load_steps_from_file()
if file_steps is not None:
    print(file_steps)
else:
    # Try environment variable
    steps = int(os.environ.get("STEPPER_MOTOR_STEPS", 0))
    print(steps)

