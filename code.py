# Novelis Project Infinity
# Notes:
# 1) The USB cable must be plugged into the mini-pc
# 2) The presentation slides must be open and running in Slideshow mode

import time
import board
import digitalio
import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keycode import Keycode
import p1am  # FACTS Engineering CircuitPython P1AM library

# --- HW Configuration ---
INPUT_SLOT = 1  # Slot number for P1-08ND3
OUTPUT_SLOT = 2  # Slot number for P1-08TD1
BUTTONS = 4  # Number of physical buttons

# --- Slide layout ---

INTRO_SLIDE = 5  # Plays on boot and at the start of the full run
HOME_SLIDE = 5  # "Choose Your Starting Point" homepage
INTRO_SECONDS = 10.5 # Length of time the intro slide plays

# Extra seconds to stay on each slide after its timer runs out,
# so the video has time to finish before the next slide.
END_BUFFER_SECONDS = 0.5

# Buttons 1-3: (slide, seconds). Plays one clip, then returns home.
BUTTON_CLIPS = {
    1: (1, 16.08),  # Recycling
    2: (2, 59.00),  # Ingot Casting
    3: (4, 200.00),  # Full Video
    4: (3, 59.98)  # Rolling
}

# --- Setup onboard LED ---
led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT


# Initialize HID keyboard
keyboard = Keyboard(usb_hid.devices)

# Initialize the P1AM base controller
print("P1AM-200 Starting...")
time.sleep(0.1)
base = p1am.Base()

# Slideshow helper
def jump_to_slide(slide_num):
    """
    Jump to a specific slide in presentation software by simulating
    typing the slide number followed by Enter.

    :param slide_num: int, slide number (must be >= 1)
    """
    if not isinstance(slide_num, int) or slide_num < 1:
        raise ValueError("slide_num must be a positive integer (>= 1)")
    slide_str = str(slide_num)

    for char in slide_str:
        if char.isdigit():
            keycode = getattr(Keycode, f"NUMBER_{char}")
            keyboard.press(keycode)
            keyboard.release_all()
            time.sleep(0.05)  # Small delay between key presses
    keyboard.press(Keycode.ENTER)
    keyboard.release_all()


# Slide change will work on Powerpoint and Google Slides
# The presentation must be open in Slideshow mode
keyboard_layout = None
try:
    from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS

    keyboard_layout = KeyboardLayoutUS(keyboard)
except ImportError:
    print("Keyboard layout library missing.")
print("Presentation slide changer initialized.")


def set_leds(active_button):
    """Turn on only the LED for active_button. Pass 0 to turn all LEDs off."""
    for led_num in range(1, BUTTONS + 1):
        base[OUTPUT_SLOT][led_num].value = led_num == active_button


# Queue of (slide, seconds) steps for the current run
steps = []

# Time at which the current slide should advance (None when on the homepage)
deadline = None


def go_home():
    global deadline
    jump_to_slide(HOME_SLIDE)
    set_leds(0)
    deadline = None


def run_next_step():
    """Start the next queued slide, or return home if the queue is empty."""
    global deadline
    if steps:
        slide_num, seconds = steps.pop(0)
        jump_to_slide(slide_num)
        deadline = time.monotonic() + seconds + END_BUFFER_SECONDS
    else:
        print("Run finished, returning to homepage")
        go_home()


# Boot: go to the homepage
go_home()

# Track the previous state of each button so a press only triggers once
prev_state = [0] * (BUTTONS + 1)

while True:
    try:
        # Act only on the moment a button goes from released to pressed
        for button in range(1, BUTTONS + 1):
            pressed = base[INPUT_SLOT][button].value
            if pressed == 1 and prev_state[button] == 0:
                print(f"Button pressed: {button}")
                steps.clear()  # a new press interrupts whatever is playing
                steps.append(BUTTON_CLIPS[button])
                set_leds(button)
                run_next_step()
            prev_state[button] = pressed
        # Current slide's time is up: move to the next step
        if deadline is not None and time.monotonic() >= deadline:
            run_next_step()
        time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nTest stopped by user.")
        break
