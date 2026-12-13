
# ==========================================
# AIRCOMMAND STUDIO
# DUAL HAND GESTURE COMMANDS
# ==========================================

# 1. PEMETAAN GESTUR TANGAN KIRI

LEFT_COMMANDS = {
    "OPEN_PALM": "NEXT_SLIDE",
    "FIST": "PREVIOUS_SLIDE",
    "THUMBS_UP": "START_PRESENTATION",
    "V_SIGN": "PAUSE_PRESENTATION",
    "POINTING": "LASER_POINTER"
}

# 2. PEMETAAN GESTUR TANGAN KANAN

RIGHT_COMMANDS = {
    "OPEN_PALM": "STOP_DRAWING",
    "FIST": "ERASER_MODE",
    "THUMBS_UP": "TOGGLE_ANNOTATION",
    "V_SIGN": "DRAW_MODE",
    "POINTING": "MOVE_POINTER"
}

COMMANDS = {
    "Left": LEFT_COMMANDS,
    "Right": RIGHT_COMMANDS
}


# ==========================================
# 3. GESTURE COMMAND MAPPER
# ==========================================

class GestureCommandMapper:

    def __init__(self, stable_frames=8):

        self.stable_frames = stable_frames

        self.states = {
            hand: {
                "candidate": None,
                "count": 0,
                "last_emitted": None
            }
            for hand in COMMANDS
        }

    def update(self, hand, gesture):

        if hand not in self.states:
            return None

        state = self.states[hand]

        # Reset jika tangan tidak terdeteksi

        if gesture is None or gesture == "NO HAND":

            state["candidate"] = None
            state["count"] = 0
            state["last_emitted"] = None

            return None

        # Menghitung kestabilan prediksi

        if gesture != state["candidate"]:

            state["candidate"] = gesture
            state["count"] = 1

        else:

            state["count"] += 1

        # Menunggu gestur stabil

        if state["count"] < self.stable_frames:
            return None

        # Mengambil perintah

        command = COMMANDS[hand].get(gesture)

        if command is None:
            return None

        # Mencegah perintah berulang setiap frame

        if command != state["last_emitted"]:

            state["last_emitted"] = command

            return command

        return None


# ==========================================
# 4. FUNGSI INFORMASI PERINTAH
# ==========================================

def get_command(hand, gesture):

    if hand not in COMMANDS:
        return None

    return COMMANDS[hand].get(gesture)


# ==========================================
# 5. TEST PEMETAAN
# ==========================================

if __name__ == "__main__":

    print("AIRCOMMAND STUDIO")
    print("DUAL HAND COMMAND MAPPING")
    print("=" * 40)

    print("\nLEFT HAND:")

    for gesture, command in LEFT_COMMANDS.items():

        print(f"{gesture:12} -> {command}")

    print("\nRIGHT HAND:")

    for gesture, command in RIGHT_COMMANDS.items():

        print(f"{gesture:12} -> {command}")

    print("\nCommand mapping berhasil dimuat!")
