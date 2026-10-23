4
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
INPUT_SLOT = 1   # Slot number for P1-08ND3
OUTPUT_SLOT = 2  # Slot number for P1-08TD1
BUTTONS = 4      # Number of physical buttons

# the [position of each slide] associated with each button (index)
BUTTON_SLIDEPOS = [2, 3, 4, 5]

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
    # Validate input
    if not isinstance(slide_num, int) or slide_num < 1:
        raise ValueError("slide_num must be a positive integer (>= 1)")

    # Convert number to string for typing
    slide_str = str(slide_num)

    # Type each digit
    for char in slide_str:
        if char.isdigit():
            # Map digit to corresponding Keycode
            keycode = getattr(Keycode, f"NUMBER_{char}")
            keyboard.press(keycode)
            keyboard.release_all()
            time.sleep(0.05)  # Small delay between key presses

    # Press Enter to confirm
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
print("Presenation slide changer initialized.")

# stay in a loop and check for button presses, act on different button presses only
last_button = 0
while True:
    try:
        for button in range(1, BUTTONS + 1):
            button_input = base[INPUT_SLOT][button].value
            if button_input == 1 and button != last_button:
                print(f"Button pressed: {button}")
                # Change slide to slide associated with button
                jump_to_slide(BUTTON_SLIDEPOS[button - 1])

                # turn off all LED strips
                for led in range(1, BUTTONS + 1):
                    base[OUTPUT_SLOT][led].value = False

                # turn on new LED strip
                base[OUTPUT_SLOT][button].value = True
                last_button = button

        time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nTest stopped by user.")
        break

