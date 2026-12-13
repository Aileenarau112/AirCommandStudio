
import time
import pyautogui
import pygetwindow as gw


# ==========================================
# AIRCOMMAND STUDIO
# PRESENTATION CONTROLLER
# FINAL UPGRADED VERSION
# ==========================================


class PresentationController:

    def __init__(self):

        self.annotation_enabled = False
        self.mouse_pressed = False

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01

        print("[OK] Presentation Controller berhasil dimuat!")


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

        return any(
            keyword in title
            for keyword in keywords
        )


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

        # Pencarian Slide Show dilakukan
        # pada SEMUA jendela, bukan hanya
        # jendela yang mengandung PowerPoint.

        slide_show_windows = [
            window
            for window in windows
            if self.is_slide_show(window.title)
        ]

        return powerpoint_windows, slide_show_windows


    # ======================================
    # 3. FOKUS POWERPOINT
    # ======================================

    def focus_powerpoint(self, command):

        try:

            powerpoint_windows, slide_show_windows = (
                self.find_powerpoint_window()
            )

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

            if target.isMinimized:

                target.restore()

                time.sleep(0.15)

            target.activate()

            time.sleep(0.12)

            print(
                f"[FOCUS] PowerPoint aktif: {target.title}"
            )

            return True

        except Exception as error:

            raise RuntimeError(
                f"Gagal mengaktifkan PowerPoint: {error}"
            )


    # ======================================
    # 4. MELEPASKAN MOUSE
    # ======================================

    def release_mouse(self):

        if self.mouse_pressed:

            pyautogui.mouseUp(
                button="left"
            )

            self.mouse_pressed = False

            print("[ACTION] Mouse released")


    # ======================================
    # 5. EKSEKUSI COMMAND
    # ======================================

    def execute(self, command):

        print(
            f"\n[CONTROLLER] Menerima: {command}"
        )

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

            print(
                "[WARNING] Unknown command:",
                command
            )

            return False

        # Pastikan jendela PowerPoint aktif.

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

            pyautogui.hotkey("ctrl", "l")

            print("[ACTION] Laser Pointer")


        # ----------------------------------
        # DRAWING MODE
        # ----------------------------------

        elif command == "DRAW_MODE":

            self.release_mouse()

            self.annotation_enabled = True

            pyautogui.hotkey("ctrl", "p")

            print("[ACTION] Drawing Mode ON")


        elif command == "STOP_DRAWING":

            self.release_mouse()

            self.annotation_enabled = False

            pyautogui.hotkey("ctrl", "a")

            print("[ACTION] Drawing Mode OFF")


        elif command == "ERASER_MODE":

            self.release_mouse()

            self.annotation_enabled = False

            pyautogui.hotkey("ctrl", "e")

            print("[ACTION] Eraser Mode")


        # ----------------------------------
        # TOGGLE ANNOTATION
        # ----------------------------------

        elif command == "TOGGLE_ANNOTATION":

            self.release_mouse()

            self.annotation_enabled = (
                not self.annotation_enabled
            )

            if self.annotation_enabled:

                pyautogui.hotkey("ctrl", "p")

                print("[ACTION] Annotation ON")

            else:

                pyautogui.hotkey("ctrl", "a")

                print("[ACTION] Annotation OFF")


        print(
            f"[SUCCESS] Command executed: {command}"
        )

        return True


    # ======================================
    # 6. POINTER DAN DRAWING
    # ======================================

    def move_pointer(self, x, y):

        screen_width, screen_height = pyautogui.size()

        x = max(
            10,
            min(int(x), screen_width - 10)
        )

        y = max(
            10,
            min(int(y), screen_height - 10)
        )

        # Menggerakkan pointer.

        pyautogui.moveTo(
            x,
            y,
            duration=0
        )

        # Jika pena aktif, tahan klik kiri.

        if self.annotation_enabled:

            if not self.mouse_pressed:

                pyautogui.mouseDown(
                    button="left"
                )

                self.mouse_pressed = True

                print("[DRAWING] Pen started")

        else:

            self.release_mouse()


    # ======================================
    # 7. MEMBERSIHKAN STATUS
    # ======================================

    def close(self):

        self.release_mouse()

        self.annotation_enabled = False

        print("[INFO] Controller berhasil ditutup.")


# ==========================================
# END OF PRESENTATION CONTROLLER
# ==========================================
