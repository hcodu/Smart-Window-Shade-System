#!/usr/bin/env python3
import os
import sys

def save_steps_to_env(steps_value):
    """Save step counter to environment variable"""
    os.environ["STEPPER_MOTOR_STEPS"] = str(steps_value)
    # Also save to a file for persistence across shell sessions
    try:
        with open(os.path.expanduser("~/.stepper_motor_steps"), "w") as f:
            f.write(str(steps_value))
    except Exception as e:
        print(f"Error saving steps: {e}", file=sys.stderr)
        sys.exit(1)

# Set to 0
save_steps_to_env(0)
print("Step count set to 0")

