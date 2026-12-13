
import time
import pyautogui
import pygetwindow as gw

# ==========================================
# AIRCOMMAND STUDIO
# POWERPOINT CONTROLLER
# ==========================================

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.15


def get_powerpoint_windows():

    windows = gw.getAllWindows()

    powerpoint = [
        w for w in windows
        if w.title and "powerpoint" in w.title.lower()
    ]

    slideshow = [
        w for w in powerpoint
        if "slide show" in w.title.lower()
        or "slideshow" in w.title.lower()
    ]

    return powerpoint, slideshow


def activate_window(window):

    try:

        if window.isMinimized:
            window.restore()

        window.activate()

        time.sleep(0.35)

        return True

    except Exception as error:

        print("[POWERPOINT ERROR]", error)

        return False


def execute_command(command):

    powerpoint, slideshow = get_powerpoint_windows()

    # ======================================
    # START PRESENTATION
    # ======================================

    if command == "START_PRESENTATION":

        if slideshow:
            print("[POWERPOINT] Presentation already active!")
            return True

        if not powerpoint:
            print("[POWERPOINT] Window not found!")
            return False

        if not activate_window(powerpoint[0]):
            return False

        pyautogui.press("f5")

        print("[POWERPOINT] Presentation started!")

        return True

    # ======================================
    # PASTIKAN SLIDE SHOW AKTIF
    # ======================================

    if not slideshow:

        print("[POWERPOINT] Please start Slide Show first!")

        return False

    if not activate_window(slideshow[0]):
        return False

    # ======================================
    # LEFT HAND COMMANDS
    # ======================================

    if command == "NEXT_SLIDE":

        pyautogui.press("right")

    elif command == "PREVIOUS_SLIDE":

        pyautogui.press("left")

    elif command == "PAUSE_PRESENTATION":

        # Black screen toggle
        pyautogui.press("b")

    elif command == "LASER_POINTER":

        pyautogui.hotkey("ctrl", "l")

    # ======================================
    # RIGHT HAND COMMANDS
    # ======================================

    elif command == "STOP_DRAWING":

        pyautogui.hotkey("ctrl", "a")

    elif command == "ERASER_MODE":

        pyautogui.hotkey("ctrl", "e")

    elif command == "TOGGLE_ANNOTATION":

        pyautogui.hotkey("ctrl", "m")

    elif command == "DRAW_MODE":

        pyautogui.hotkey("ctrl", "p")

    elif command == "MOVE_POINTER":

        pyautogui.hotkey("ctrl", "a")

    else:

        print("[POWERPOINT] Unknown command:", command)

        return False

    print(f"[POWERPOINT COMMAND] {command}")

    return True
