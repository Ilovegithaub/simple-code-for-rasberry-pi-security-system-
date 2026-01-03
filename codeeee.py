import os, time, threading, subprocess
import RPi.GPIO as GPIO
from mfrc522 import SimpleMFRC522
from pyfingerprint.pyfingerprint import PyFingerprint
from PIL import Image
import imagehash
import tkinter as tk
from tkinter import messagebox

# ================= GPIO =================
GPIO.setmode(GPIO.BCM)

BUZZER = 18
LOCK = 23
RESET = 24

GPIO.setup(BUZZER, GPIO.OUT)
GPIO.setup(LOCK, GPIO.OUT)
GPIO.setup(RESET, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# ================= PATHS =================
DATA = "data"
RFID_FILE = f"{DATA}/rfid.txt"
FACE_FILE = f"{DATA}/face.hash"
FINGER_FILE = f"{DATA}/fingerprint.txt"
FLAG = f"{DATA}/setup_done.flag"

# ================= MODULES =================
reader = SimpleMFRC522()

finger = PyFingerprint('/dev/serial0', 57600, 0xFFFFFFFF, 0x00000000)
if not finger.verifyPassword():
    raise Exception("Fingerprint sensor not detected")

# ================= UTILS =================
def buzz(on=True):
    GPIO.output(BUZZER, GPIO.HIGH if on else GPIO.LOW)

def unlock():
    GPIO.output(LOCK, GPIO.HIGH)
    time.sleep(5)
    GPIO.output(LOCK, GPIO.LOW)

def capture_face_hash():
    try:
        from picamera2 import Picamera2
        cam = Picamera2()
        cam.configure(cam.create_preview_configuration())
        cam.start()
        time.sleep(1)
        img = cam.capture_image()
        cam.close()
    except:
        img_path = "/tmp/face.jpg"
        subprocess.run(
            ["fswebcam", "-r", "640x480", "--no-banner", img_path],
            check=True
        )
        img = Image.open(img_path)

    return str(imagehash.average_hash(img))

# ================= RESET WATCH =================
def reset_watch():
    while True:
        if GPIO.input(RESET) == GPIO.LOW:
            buzz(False)
            os.system("sudo reboot")
        time.sleep(0.2)

threading.Thread(target=reset_watch, daemon=True).start()

# ================= SETUP =================
def setup_system():
    os.makedirs(DATA, exist_ok=True)

    messagebox.showinfo("SETUP", "Place your RFID card")
    rfid_id, _ = reader.read()
    open(RFID_FILE, "w").write(str(rfid_id))

    messagebox.showinfo("SETUP", "Enroll your fingerprint")
    while not finger.readImage():
        pass
    finger.convertImage(0x01)
    finger.createTemplate()

    TEMPLATE_ID = 1
    finger.storeTemplate(TEMPLATE_ID)
    open(FINGER_FILE, "w").write(str(TEMPLATE_ID))

    messagebox.showinfo("SETUP", "Capturing your face")
    open(FACE_FILE, "w").write(capture_face_hash())

    open(FLAG, "w").write("done")

    gui = SecurityGUI()
    gui.run()

# ================= GUI =================
class SecurityGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg="black")
        self.frame = tk.Frame(self.root, bg="black")
        self.frame.pack(fill="both", expand=True)
        self.home_screen()

    def clear(self):
        for w in self.frame.winfo_children():
            w.destroy()

    # -------- HOME --------
    def home_screen(self):
        self.clear()
        tk.Label(
            self.frame,
            text="SECURITY SYSTEM",
            fg="cyan",
            bg="black",
            font=("Helvetica", 48, "bold")
        ).pack(pady=120)

        tk.Button(
            self.frame,
            text="CONTINUE",
            font=("Helvetica", 36),
            command=self.rfid_layer
        ).pack(pady=60)

    # -------- RFID --------
    def rfid_layer(self):
        self.clear()
        tk.Label(
            self.frame,
            text="Tap RFID Card",
            fg="white",
            bg="black",
            font=("Helvetica", 36)
        ).pack(pady=150)

        self.root.update()

        rfid_id, _ = reader.read()
        stored = open(RFID_FILE).read().strip()

        if str(rfid_id) != stored:
            buzz(True)
            messagebox.showerror("DENIED", "Wrong RFID")
            self.home_screen()
            return

        self.fingerprint_layer()

    # -------- FINGERPRINT --------
    def fingerprint_layer(self):
        self.clear()
        tk.Label(
            self.frame,
            text="Scan Fingerprint",
            fg="white",
            bg="black",
            font=("Helvetica", 36)
        ).pack(pady=150)

        self.root.update()

        while not finger.readImage():
            time.sleep(0.1)

        finger.convertImage(0x01)
        pos, _ = finger.searchTemplate()
        stored_id = int(open(FINGER_FILE).read())

        if pos != stored_id:
            buzz(True)
            messagebox.showerror("DENIED", "Fingerprint not recognized")
            self.home_screen()
            return

        self.face_layer()

    # -------- FACE (SOFT) --------
    def face_layer(self):
        self.clear()
        tk.Label(
            self.frame,
            text="Face Check",
            fg="white",
            bg="black",
            font=("Helvetica", 36)
        ).pack(pady=80)

        self.root.update()

        current = capture_face_hash()
        stored = open(FACE_FILE).read()

        emoji = "😊" if current == stored else "😐"
        tk.Label(
            self.frame,
            text=emoji,
            bg="black",
            fg="white",
            font=("Helvetica", 72)
        ).pack(pady=50)

        self.root.update()
        time.sleep(2)

        self.pin_layer()

    # -------- PIN --------
    def pin_layer(self):
        self.clear()
        code = ['1', '2', '3', '4']
        entered = []

        tk.Label(
            self.frame,
            text="Enter 4-digit PIN",
            fg="white",
            bg="black",
            font=("Helvetica", 32)
        ).pack(pady=30)

        def press(d):
            entered.append(d)
            if len(entered) == 4:
                if entered == code:
                    self.access_granted()
                else:
                    buzz(True)
                    messagebox.showerror("DENIED", "Wrong PIN")
                    self.home_screen()

        grid = tk.Frame(self.frame, bg="black")
        grid.pack()

        for i in range(1, 10):
            tk.Button(
                grid,
                text=str(i),
                font=("Helvetica", 24),
                width=4,
                height=2,
                command=lambda x=i: press(str(x))
            ).grid(row=(i-1)//3, column=(i-1)%3, padx=10, pady=10)

        tk.Button(
            grid,
            text="0",
            font=("Helvetica", 24),
            width=4,
            height=2,
            command=lambda: press('0')
        ).grid(row=3, column=1, padx=10, pady=10)

    # -------- GRANTED --------
    def access_granted(self):
        self.clear()
        tk.Label(
            self.frame,
            text="ACCESS GRANTED",
            fg="lime",
            bg="black",
            font=("Helvetica", 48, "bold")
        ).pack(pady=120)

        tk.Label(
            self.frame,
            text="😄",
            bg="black",
            font=("Helvetica", 72)
        ).pack()

        self.root.update()
        unlock()
        time.sleep(3)
        self.home_screen()

    def run(self):
        self.root.mainloop()

# ================= MAIN =================
if not (
    os.path.exists(DATA) and
    os.path.exists(RFID_FILE) and
    os.path.exists(FACE_FILE) and
    os.path.exists(FINGER_FILE) and
    os.path.exists(FLAG)
):
    setup_system()
else:
    SecurityGUI().run()
