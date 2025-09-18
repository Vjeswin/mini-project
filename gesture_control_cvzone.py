import cv2
from cvzone.HandTrackingModule import HandDetector
import subprocess
import os
import platform
import ctypes
import time
import json
import pyautogui

# ======================
# CONFIG
# ======================
COOLDOWN = 20   # seconds between actions

# Load gesture → action mapping from config.json
CONFIG_FILE = "config.json"
if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r") as f:
        GESTURE_MAP = json.load(f)
else:
    # Default mapping if no config.json found
    GESTURE_MAP = {
        "1": "open_chrome",
        "2": "open_explorer",
        "3": "mute_volume",
        "4": "increase_volume",
        "5": "close_chrome",
        "0": "take_screenshot"
    }

# ======================
# ACTION FUNCTIONS
# ======================
def open_chrome():
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.Popen("start chrome", shell=True)
        elif system == "Darwin":
            subprocess.Popen(["open", "-a", "Google Chrome"])
        else:
            subprocess.Popen(["google-chrome", "--new-window"])
        print("[ACTION] Open Chrome")
    except Exception as e:
        print("[ERROR] open_chrome:", e)

def open_explorer():
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.Popen("explorer", shell=True)
        elif system == "Darwin":
            subprocess.Popen(["open", "."])
        else:
            subprocess.Popen(["xdg-open", "."])
        print("[ACTION] Open Explorer")
    except Exception as e:
        print("[ERROR] open_explorer:", e)

def increase_volume():
    system = platform.system()
    try:
        if system == "Windows":
            VK_VOLUME_UP = 0xAF
            KEYEVENTF_KEYUP = 0x0002
            ctypes.windll.user32.keybd_event(VK_VOLUME_UP, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_VOLUME_UP, 0, KEYEVENTF_KEYUP, 0)
        elif system == "Darwin":
            subprocess.call(["osascript", "-e",
                             "set volume output volume (output volume of (get volume settings) + 10)"])
        else:
            subprocess.call(["amixer", "-D", "pulse", "sset", "Master", "5%+"])
        print("[ACTION] Volume Up")
    except Exception as e:
        print("[ERROR] increase_volume:", e)

def mute_volume():
    system = platform.system()
    try:
        if system == "Windows":
            VK_VOLUME_MUTE = 0xAD
            KEYEVENTF_KEYUP = 0x0002
            ctypes.windll.user32.keybd_event(VK_VOLUME_MUTE, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_VOLUME_MUTE, 0, KEYEVENTF_KEYUP, 0)
        elif system == "Darwin":
            subprocess.call(["osascript", "-e",
                             "set volume output muted not (output muted of (get volume settings))"])
        else:
            subprocess.call(["amixer", "-D", "pulse", "sset", "Master", "toggle"])
        print("[ACTION] Mute/Unmute")
    except Exception as e:
        print("[ERROR] mute_volume:", e)

def brightness_up():
    system = platform.system()
    try:
        if system == "Windows":
            print("[ACTION] Brightness Up (requires extra library on Windows)")
        elif system == "Darwin":
            subprocess.call(["osascript", "-e",
                             "tell application \"System Events\" to key code 144"])
        else:
            subprocess.call(["xrandr", "--output", "eDP-1", "--brightness", "1.2"])
        print("[ACTION] Brightness Up")
    except Exception as e:
        print("[ERROR] brightness_up:", e)

def close_chrome():
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.call("taskkill /IM chrome.exe /F", shell=True)
        elif system == "Darwin":
            subprocess.call(["pkill", "-f", "Chrome"])
        else:
            subprocess.call(["pkill", "chrome"])
        print("[ACTION] Close Chrome")
    except Exception as e:
        print("[ERROR] close_chrome:", e)

def take_screenshot():
    try:
        filename = f"screenshot_{int(time.time())}.png"
        pyautogui.screenshot(filename)
        print(f"[ACTION] Screenshot saved as {filename}")
    except Exception as e:
        print("[ERROR] take_screenshot:", e)

# ======================
# ACTION MAPPING
# ======================
ACTIONS = {
    "open_chrome": open_chrome,
    "open_explorer": open_explorer,
    "increase_volume": increase_volume,
    "close_chrome": close_chrome,
    "mute_volume": mute_volume,
    "brightness_up": brightness_up,
    "take_screenshot": take_screenshot
}

# ======================
# MAIN LOOP
# ======================
def main():
    cap = cv2.VideoCapture(0)
    detector = HandDetector(detectionCon=0.8, maxHands=1)

    last_action = None
    last_time = 0

    print("[INFO] Warming up camera... Please hold still.")
    time.sleep(3)   # camera warmup time

    stable_start = 0
    stable_finger_count = None

    while True:
        success, img = cap.read()
        img = cv2.flip(img, 1)

        hands, img = detector.findHands(img)
        finger_count = 0
        action_text = ""

        if hands:
            hand = hands[0]
            fingers = detector.fingersUp(hand)
            finger_count = fingers.count(1)

            # Gesture stability check (2 seconds)
            if stable_finger_count == finger_count:
                if time.time() - stable_start >= 2:  # gesture stable for 2s
                    action_name = GESTURE_MAP.get(str(finger_count))
                    if action_name in ACTIONS:
                        now = time.time()
                        if action_name and (action_name != last_action or now - last_time >= COOLDOWN):
                            ACTIONS[action_name]()
                            action_text = action_name
                            last_action = action_name
                            last_time = now
            else:
                stable_finger_count = finger_count
                stable_start = time.time()

        # UI overlay
        cv2.rectangle(img, (0, 0), (420, 100), (0, 0, 0), -1)
        cv2.putText(img, f"Fingers: {finger_count}", (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        if action_text:
            cv2.putText(img, f"Action: {action_text}", (10, 75),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        cv2.imshow("AI Hand Gesture Control", img)
        key = cv2.waitKey(1) & 0xFF
        if key == 27:  # Esc key
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
