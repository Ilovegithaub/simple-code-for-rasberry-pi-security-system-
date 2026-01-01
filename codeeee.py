import os
import time
import RPi.GPIO as GPIO

# ------------------ GPIO SETUP ------------------
GPIO.setmode(GPIO.BCM)

BUTTON_PIN = 17
BUZZER_PIN = 18

GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

# ------------------ PATHS ------------------
DATA_DIR = "data"
SETUP_FLAG = os.path.join(DATA_DIR, "setup_done.flag")

# ------------------ GLOBAL STATES ------------------
alarm_active = False

# ------------------ UTILITY ------------------
def alarm_on():
    global alarm_active
    alarm_active = True
    GPIO.output(BUZZER_PIN, GPIO.HIGH)
    print("🚨 ALARM ON")

def alarm_off():
    global alarm_active
    alarm_active = False
    GPIO.output(BUZZER_PIN, GPIO.LOW)
    print("🔕 Alarm stopped")

# ------------------ BUTTON HANDLER ------------------
def check_alarm_reset_button():
    if alarm_active:
        if GPIO.input(BUTTON_PIN) == GPIO.LOW:
            print("🛑 Alarm reset button pressed")
            alarm_off()
            show_home_screen()
            return True
    return False

# ------------------ DISPLAY ------------------
def show_home_screen():
    print("\n🔐 SECURITY SYSTEM READY")
    print("Scan RFID to continue...\n")

# ------------------ SETUP MODE ------------------
def setup_mode():
    print("⚙️ FIRST-TIME SETUP MODE")

    os.makedirs(DATA_DIR, exist_ok=True)

    # ---- RFID REGISTRATION ----
    if not os.path.exists(os.path.join(DATA_DIR, "rfid.txt")):
        rfid = input("Scan RFID card to register: ")
        with open(os.path.join(DATA_DIR, "rfid.txt"), "w") as f:
            f.write(rfid)

    # ---- FACE REGISTRATION ----
    print("Registering face...")
    # Your face capture + encoding logic here
    # save face.jpg and face_encoding.npy

    with open(SETUP_FLAG, "w") as f:
        f.write("DONE")

    print("✅ SETUP COMPLETE\n")

# ------------------ SECURITY MODE ------------------
def security_mode():
    show_home_screen()

    while True:
        # ⛔ If alarm active, wait only for button
        if alarm_active:
            check_alarm_reset_button()
            time.sleep(0.1)
            continue

        # ---- RFID CHECK ----
        rfid_input = input("Scan RFID: ")

        with open(os.path.join(DATA_DIR, "rfid.txt")) as f:
            saved_rfid = f.read().strip()

        if rfid_input != saved_rfid:
            print("❌ RFID FAILED")
            alarm_on()
            continue

        print("✅ RFID OK")

        # ---- FACE CHECK ----
        face_ok = False  # replace with real face recognition result

        if not face_ok:
            print("❌ FACE NOT MATCHED")
            alarm_on()
            continue

        print("✅ FACE MATCHED")
        print("🔓 ACCESS GRANTED\n")
        time.sleep(3)
        show_home_screen()

# ------------------ MAIN ------------------
def main():
    try:
        if not os.path.exists(SETUP_FLAG):
            setup_mode()

        while True:
            security_mode()

    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        GPIO.cleanup()

# ------------------ RUN ------------------
main()
