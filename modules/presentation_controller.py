import ctypes
import time
import pyautogui
import pygetwindow as gw


# ==========================================
# AIRCOMMAND STUDIO
# PRESENTATION CONTROLLER
# WINDOWS SENDINPUT UPGRADED VERSION
# ==========================================

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _INPUTUnion(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("union", _INPUTUnion),
    ]


class PresentationController:

    def __init__(self):
        self.annotation_enabled = False
        self.mouse_pressed = False
        self.active_tool = "NONE"
        self.user32 = ctypes.windll.user32

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01

        print("[OK] Presentation Controller (SendInput) berhasil dimuat!")

    # ======================================
    # HELPER INPUT WINDOWS ASLI
    # ======================================

    def _send_mouse_input(self, x, y, flags):
        screen_width = self.user32.GetSystemMetrics(0)
        screen_height = self.user32.GetSystemMetrics(1)

        abs_x = int(x * 65535 / max(screen_width - 1, 1))
        abs_y = int(y * 65535 / max(screen_height - 1, 1))

        mouse_input = MOUSEINPUT(
            dx=abs_x,
            dy=abs_y,
            mouseData=0,
            dwFlags=flags,
            time=0,
            dwExtraInfo=0
        )
        inp = INPUT(type=INPUT_MOUSE, union=_INPUTUnion(mi=mouse_input))
        self.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

    def _send_ctrl_shortcut(self, key):
        pyautogui.keyDown("ctrl")
        time.sleep(0.05)
        pyautogui.press(key)
        time.sleep(0.05)
        pyautogui.keyUp("ctrl")
        time.sleep(0.08)

    # ======================================
    # 1. DETEKSI JENDELA SLIDE SHOW
    # ======================================

    def is_slide_show(self, title):
        title = title.lower()
        keywords = [
            "slide show",
            "slideshow",
            "peragaan slide"
        ]
        return any(keyword in title for keyword in keywords)

    # ======================================
    # 2. MENCARI JENDELA POWERPOINT
    # ======================================

    def find_powerpoint_window(self):
        windows = [
            window
            for window in gw.getAllWindows()
            if window.title.strip()
        ]

        powerpoint_windows = [
            window
            for window in windows
            if "powerpoint" in window.title.lower()
        ]

        slide_show_windows = [
            window
            for window in windows
            if self.is_slide_show(window.title)
        ]

        return powerpoint_windows, slide_show_windows

    # ======================================
    # 3. FOKUS POWERPOINT (AMAN DI WINDOWS)
    # ======================================

    def focus_powerpoint(self, command):
        powerpoint_windows, slide_show_windows = self.find_powerpoint_window()

        if command == "START_PRESENTATION":
            candidates = [
                window
                for window in powerpoint_windows
                if not self.is_slide_show(window.title)
            ]
            if not candidates:
                candidates = powerpoint_windows
        else:
            candidates = slide_show_windows

        if not candidates:
            if not powerpoint_windows:
                raise RuntimeError(
                    "PowerPoint tidak ditemukan. "
                    "Buka file PPTX terlebih dahulu."
                )
            raise RuntimeError(
                "Slide Show belum ditemukan. "
                "Jalankan presentasi terlebih dahulu."
            )

        target = candidates[0]
        hwnd = getattr(target, "_hWnd", None)

        # Jika jendela target sudah aktif, tidak perlu activate ulang.
        if hwnd and self.user32.GetForegroundWindow() == hwnd:
            return True

        try:
            if target.isMinimized:
                target.restore()
                time.sleep(0.15)

            target.activate()
            time.sleep(0.15)
        except Exception:
            # Fallback aman jika pygetwindow gagal dengan error Windows
            if hwnd:
                self.user32.ShowWindow(hwnd, 9)
                pyautogui.press("alt")
                self.user32.SetForegroundWindow(hwnd)
                time.sleep(0.15)

        print(f"[FOCUS] PowerPoint aktif: {target.title}")
        return True

    # ======================================
    # 4. MELEPASKAN MOUSE
    # ======================================

    def release_mouse(self):
        if self.mouse_pressed:
            cur_x, cur_y = pyautogui.position()
            self._send_mouse_input(
                cur_x,
                cur_y,
                MOUSEEVENTF_LEFTUP | MOUSEEVENTF_ABSOLUTE
            )
            self.mouse_pressed = False
            print("[ACTION] Mouse released")

    # ======================================
    # 5. EKSEKUSI COMMAND
    # ======================================

    def execute(self, command):
        print(f"\n[CONTROLLER] Menerima: {command}")

        if command == "MOVE_POINTER":
            return True

        supported_commands = [
            "NEXT_SLIDE",
            "PREVIOUS_SLIDE",
            "START_PRESENTATION",
            "PAUSE_PRESENTATION",
            "LASER_POINTER",
            "DRAW_MODE",
            "STOP_DRAWING",
            "ERASER_MODE",
            "TOGGLE_ANNOTATION"
        ]

        if command not in supported_commands:
            print("[WARNING] Unknown command:", command)
            return False

        self.focus_powerpoint(command)

        # ----------------------------------
        # KONTROL SLIDE
        # ----------------------------------

        if command == "NEXT_SLIDE":
            self.release_mouse()
            pyautogui.press("right")
            print("[ACTION] Next Slide")

        elif command == "PREVIOUS_SLIDE":
            self.release_mouse()
            pyautogui.press("left")
            print("[ACTION] Previous Slide")

        elif command == "START_PRESENTATION":
            self.release_mouse()
            self.annotation_enabled = False
            self.active_tool = "NONE"
            pyautogui.press("f5")
            print("[ACTION] Start Presentation")

        elif command == "PAUSE_PRESENTATION":
            self.release_mouse()
            pyautogui.press("b")
            print("[ACTION] Black Screen Toggle")

        # ----------------------------------
        # KONTROL POINTER
        # ----------------------------------

        elif command == "LASER_POINTER":
            self.release_mouse()
            self.annotation_enabled = False
            self.active_tool = "LASER"
            self._send_ctrl_shortcut("l")
            print("[ACTION] Laser Pointer")

        # ----------------------------------
        # DRAWING & ERASER MODE
        # ----------------------------------

        elif command == "DRAW_MODE":
            self.release_mouse()
            self.annotation_enabled = True
            self.active_tool = "DRAW"
            self._send_ctrl_shortcut("p")
            print("[ACTION] Drawing Mode ON (Ctrl+P)")

        elif command == "STOP_DRAWING":
            self.release_mouse()
            self.annotation_enabled = False
            self.active_tool = "NONE"
            self._send_ctrl_shortcut("a")
            print("[ACTION] Drawing Mode OFF (Ctrl+A)")

        elif command == "ERASER_MODE":
            self.release_mouse()
            self.annotation_enabled = True
            self.active_tool = "ERASER"
            self._send_ctrl_shortcut("e")
            print("[ACTION] Eraser Mode ON (Ctrl+E)")

        # ----------------------------------
        # TOGGLE ANNOTATION
        # ----------------------------------

        elif command == "TOGGLE_ANNOTATION":
            self.release_mouse()
            self.annotation_enabled = not self.annotation_enabled

            if self.annotation_enabled:
                self.active_tool = "DRAW"
                self._send_ctrl_shortcut("p")
                print("[ACTION] Annotation ON (Ctrl+P)")
            else:
                self.active_tool = "NONE"
                self._send_ctrl_shortcut("a")
                print("[ACTION] Annotation OFF (Ctrl+A)")

        print(f"[SUCCESS] Command executed: {command}")
        return True

    # ======================================
    # 6. POINTER DAN DRAWING (SENDINPUT)
    # ======================================

    def move_pointer(self, x, y):
        screen_width = self.user32.GetSystemMetrics(0)
        screen_height = self.user32.GetSystemMetrics(1)

        x = max(10, min(int(x), screen_width - 10))
        y = max(10, min(int(y), screen_height - 10))

        if self.annotation_enabled:
            if not self.mouse_pressed:
                self._send_mouse_input(
                    x,
                    y,
                    MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
                )
                time.sleep(0.01)
                self._send_mouse_input(
                    x,
                    y,
                    MOUSEEVENTF_LEFTDOWN | MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
                )
                self.mouse_pressed = True
                print(f"[{self.active_tool}] Mouse pressed at ({x}, {y})")
            else:
                self._send_mouse_input(
                    x,
                    y,
                    MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
                )
        else:
            self.release_mouse()
            self._send_mouse_input(
                x,
                y,
                MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
            )

    # ======================================
    # 7. MEMBERSIHKAN STATUS
    # ======================================

    def close(self):
        self.release_mouse()
        self.annotation_enabled = False
        self.active_tool = "NONE"
        print("[INFO] Controller berhasil ditutup.")