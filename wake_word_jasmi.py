import os
import re
import time
import ctypes
import subprocess
import urllib.parse
import webbrowser
from datetime import datetime

import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import pyttsx3
import ollama
import keyboard
import wikipedia
from duckduckgo_search import DDGS
import screen_brightness_control as sbc
import pyautogui
import psutil
from PIL import ImageGrab

from selenium import webdriver

print("🤖 JASMI AI - EPISODE 8 (BROWSER + AGENT MODE)")
print("=" * 50)

# 1. Load Whisper Model
print("🔄 Loading Whisper model...")
whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")

# 2. Initialize Voice Engine (Microsoft Zira)
engine = pyttsx3.init()
voices = engine.getProperty("voices")
for voice in voices:
    if "zira" in voice.name.lower():
        engine.setProperty("voice", voice.id)
        break
engine.setProperty("rate", 155)


def speak(text):
    clean = text.replace("*", "").strip()
    print(f"🤖 Jasmi: {clean}\n")
    engine.say(clean)
    engine.runAndWait()


# 3. Initialize Selenium Chrome Browser (using Selenium's built-in manager)
print("🔄 Initializing Chrome Browser...")
driver = None
try:
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)
    print("✅ Browser Ready!")
except Exception as e:
    print(f"⚠️ Selenium Error (will use default browser fallback): {e}")


# 4. Conversation Memory
chat_history = [
    {
        "role": "system",
        "content": "You are Jasmi, an advanced AI agent. Keep answers short and clear in 1 to 2 sentences."
    }
]

# 5. Audio & Wake Word Settings
samplerate = 16000
WAKE_WORDS = [
    "jasmi", "jasmine", "jasmee", "jazmi",
    "deva", "jack", "jesse", "jd", "hello"
]

# 6. Keyboard Shortcuts
shortcut_triggered = False
stop_requested = False


def trigger_shortcut():
    global shortcut_triggered
    shortcut_triggered = True


def trigger_stop():
    global stop_requested
    stop_requested = True
    sd.stop()


keyboard.add_hotkey("ctrl+shift+j", trigger_shortcut)  # Wake up
keyboard.add_hotkey("ctrl+shift+q", trigger_stop)      # Stop / Exit


# 7. Episode 8: Dynamic Recording (Auto-stop on silence)
def record_until_silence():
    threshold = 0.02
    silence_timeout = 1.5
    max_time = 20
    no_speech_timeout = 6

    print("🎤 Listening... Speak your full command (auto-stops when you finish)...")
    frames = []
    silence_start = None
    is_speaking = False
    start_time = time.time()

    while not stop_requested:
        chunk = sd.rec(
            int(0.2 * samplerate),
            samplerate=samplerate,
            channels=1,
            dtype="float32"
        )
        sd.wait()
        level = float(np.max(np.abs(chunk)))

        if level > threshold:
            is_speaking = True
            silence_start = None
            frames.append(chunk)
        else:
            if is_speaking:
                frames.append(chunk)
                if silence_start is None:
                    silence_start = time.time()
                elif time.time() - silence_start > silence_timeout:
                    print("⏹️ Silence detected. Processing...")
                    break
            elif time.time() - start_time > no_speech_timeout:
                print("⚠️ No speech detected.")
                break

        if time.time() - start_time > max_time:
            print("⏹️ Max recording time reached.")
            break

    if frames:
        return np.concatenate(frames, axis=0)
    return np.array([], dtype="float32")


# 8. Episode 8: Selenium Browser Actions (Direct URL Method)
def open_url(url):
    if driver is not None:
        try:
            driver.get(url)
        except Exception:
            webbrowser.open(url)
    else:
        webbrowser.open(url)


def browser_action(query):
    txt = query.lower()

    if "youtube" in txt:
        search_term = txt
        for phrase in ["search for", "search", "on youtube", "open youtube", "youtube", "and play", "play"]:
            search_term = search_term.replace(phrase, "")
        search_term = search_term.strip()

        if not search_term:
            open_url("https://www.youtube.com")
            return "Opening YouTube."
        encoded = urllib.parse.quote(search_term)
        open_url(f"https://www.youtube.com/results?search_query={encoded}")
        return f"Searching YouTube for {search_term}."

    elif "google" in txt:
        search_term = txt
        for phrase in ["search for", "search", "on google", "open google", "google"]:
            search_term = search_term.replace(phrase, "")
        search_term = search_term.strip()

        if not search_term:
            open_url("https://www.google.com")
            return "Opening Google."
        encoded = urllib.parse.quote(search_term)
        open_url(f"https://www.google.com/search?q={encoded}")
        return f"Searching Google for {search_term}."

    return None


# 9. Unified Agent Router (Browser + Laptop Controls + Web)
def run_agent_tools(user_text):
    txt = user_text.lower()

    # --- BROWSER AUTOMATION (YouTube / Google) ---
    if "youtube" in txt or "google" in txt:
        try:
            return browser_action(user_text)
        except Exception as e:
            print(f"⚠️ Browser action error: {e}")

    # --- BRIGHTNESS CONTROL ---
    if "brightness" in txt:
        try:
            current = sbc.get_brightness(display=0)[0]
            nums = re.findall(r"\d+", txt)
            if nums:
                target = max(0, min(100, int(nums[0])))
                sbc.set_brightness(target)
                return f"Brightness set to {target} percent."
            elif any(w in txt for w in ["increase", "up", "high", "more"]):
                target = min(100, current + 20)
                sbc.set_brightness(target)
                return f"Brightness increased to {target} percent."
            elif any(w in txt for w in ["decrease", "down", "low", "less", "dim"]):
                target = max(10, current - 20)
                sbc.set_brightness(target)
                return f"Brightness decreased to {target} percent."
            else:
                return f"Current brightness is {current} percent."
        except Exception as e:
            return f"Could not change brightness: {e}"

    # --- VOLUME & MEDIA CONTROL ---
    elif "volume up" in txt or "increase volume" in txt:
        for _ in range(5):
            pyautogui.press("volumeup")
        return "Volume increased."
    elif "volume down" in txt or "decrease volume" in txt:
        for _ in range(5):
            pyautogui.press("volumedown")
        return "Volume decreased."
    elif "mute" in txt or "unmute" in txt:
        pyautogui.press("volumemute")
        return "Toggled mute."
    elif "play" in txt or "pause" in txt:
        pyautogui.press("playpause")
        return "Toggled play and pause."
    elif "next track" in txt or "next song" in txt:
        pyautogui.press("nexttrack")
        return "Skipped to next track."
    elif "previous track" in txt or "previous song" in txt:
        pyautogui.press("prevtrack")
        return "Playing previous track."

    # --- BATTERY & SYSTEM STATUS ---
    elif "battery" in txt:
        battery = psutil.sensors_battery()
        if battery:
            status = "plugged in" if battery.power_plugged else "on battery"
            return f"Battery is at {battery.percent} percent and {status}."
        return "Battery information is not available."
    elif "system status" in txt or "cpu" in txt or "ram" in txt:
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory().percent
        return f"CPU usage is {cpu} percent and RAM usage is {ram} percent."

    # --- POWER & LOCK CONTROLS ---
    elif "lock screen" in txt or "lock laptop" in txt:
        ctypes.windll.user32.LockWorkStation()
        return "Locking screen."
    elif "sleep laptop" in txt or "go to sleep" in txt:
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        return "Putting laptop to sleep."
    elif "shutdown laptop" in txt or "shut down laptop" in txt:
        os.system("shutdown /s /t 10")
        return "Shutting down laptop in 10 seconds. Say cancel shutdown to stop."
    elif "restart laptop" in txt:
        os.system("shutdown /r /t 10")
        return "Restarting laptop in 10 seconds. Say cancel shutdown to stop."
    elif "cancel shutdown" in txt:
        os.system("shutdown /a")
        return "Shutdown cancelled."

    # --- WINDOWS SETTINGS PANELS ---
    elif "wifi" in txt or "wi-fi" in txt:
        os.system("start ms-settings:network-wifi")
        return "Opening Wi-Fi settings."
    elif "bluetooth" in txt:
        os.system("start ms-settings:bluetooth")
        return "Opening Bluetooth settings."
    elif "display settings" in txt:
        os.system("start ms-settings:display")
        return "Opening display settings."
    elif "sound settings" in txt:
        os.system("start ms-settings:sound")
        return "Opening sound settings."
    elif "open settings" in txt:
        os.system("start ms-settings:")
        return "Opening Windows settings."

    # --- SCREENSHOT ---
    elif "screenshot" in txt:
        filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        ImageGrab.grab().save(filename)
        return f"Screenshot saved as {filename}."

    # --- LOCAL APPS ---
    elif "open chrome" in txt:
        try:
            subprocess.Popen(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        except FileNotFoundError:
            subprocess.Popen("start chrome", shell=True)
        return "Opening Chrome."
    elif "open notepad" in txt:
        subprocess.Popen("notepad.exe")
        return "Opening Notepad."
    elif "open calculator" in txt:
        subprocess.Popen("calc.exe")
        return "Opening Calculator."

    # --- WIKIPEDIA ---
    elif "what is" in txt or "who is" in txt or "define" in txt:
        try:
            search_term = (
                txt.replace("what is", "")
                .replace("who is", "")
                .replace("define", "")
                .strip()
            )
            if search_term:
                summary = wikipedia.summary(search_term, sentences=2, auto_suggest=True)
                return f"Here is what I found: {summary}"
        except Exception as e:
            print(f"⚠️ Wikipedia fallback to Ollama: {e}")

    # --- LIVE WEB SEARCH (DUCKDUCKGO) ---
    elif any(k in txt for k in ["weather", "search", "latest", "news"]):
        try:
            search_term = txt.replace("search for", "").replace("search", "").strip()
            query = search_term if search_term else "weather"
            results = DDGS().text(query, max_results=3)
            if results:
                reply = "Here are the top results: "
                for i, r in enumerate(results[:3], 1):
                    reply += f"{i}. {r['title']}. "
                return reply
        except Exception as e:
            print(f"⚠️ Search error: {e}")

    return None


print("✅ All loaded!")
print("👉 Wake up: [Ctrl + Shift + J] OR say 'Jasmi / Deva / Jack / Jesse / JD / Hello'")
print("👉 Stop:    [Ctrl + Shift + Q] OR say 'exit / stop / goodbye'\n")
speak("Hello! I am Jasmi. Browser and Agent Mode ready.")

# 10. Main Loop
while not stop_requested:
    try:
        activated = False

        if shortcut_triggered:
            shortcut_triggered = False
            activated = True
            print("\n✅ ACTIVATED BY SHORTCUT [Ctrl + Shift + J]!")
        else:
            wake_audio = sd.rec(
                int(2 * samplerate),
                samplerate=samplerate,
                channels=1,
                dtype="int16"
            )
            for _ in range(20):
                if stop_requested:
                    break
                if shortcut_triggered:
                    sd.stop()
                    shortcut_triggered = False
                    activated = True
                    print("\n✅ ACTIVATED BY SHORTCUT [Ctrl + Shift + J]!")
                    break
                time.sleep(0.1)

            if stop_requested:
                break

            if not activated:
                sd.wait()
                wake_float = wake_audio.flatten().astype(np.float32) / 32768.0
                if np.max(np.abs(wake_float)) >= 0.015:
                    segs, _ = whisper_model.transcribe(wake_float, beam_size=1, language="en")
                    heard = "".join([s.text for s in segs]).strip().lower()
                    if any(w in heard for w in WAKE_WORDS):
                        activated = True
                        print(f"\n✅ ACTIVATED BY VOICE! (Heard: '{heard}')")

        if not activated or stop_requested:
            continue

        speak("Yes?")
        time.sleep(0.4)

        audio = record_until_silence()
        if stop_requested:
            break
        if len(audio) == 0:
            continue

        segments, _ = whisper_model.transcribe(
            audio.flatten(),
            beam_size=3,
            language="en",
            vad_filter=True
        )
        user_text = "".join([segment.text for segment in segments]).strip()
        print(f"📝 You said: '{user_text}'")

        if not user_text:
            continue

        if any(word in user_text.lower() for word in ["exit", "stop", "goodbye"]):
            break

        # Check Agent Tools first
        agent_reply = run_agent_tools(user_text)

        if agent_reply:
            print(f"⚡ AGENT ACTION: {agent_reply}")
            speak(agent_reply)
        else:
            # Fallback to Ollama Brain with Memory
            print("🧠 Thinking...")
            chat_history.append({"role": "user", "content": user_text})
            if len(chat_history) > 11:
                chat_history = [chat_history[0]] + chat_history[-10:]

            response = ollama.chat(
                model="llama3.2",
                messages=chat_history
            )
            reply = response["message"]["content"]
            chat_history.append({"role": "assistant", "content": reply})
            speak(reply)

    except KeyboardInterrupt:
        break
    except Exception as e:
        print(f"❌ Error: {e}")

print("\n👋 Shutting down Jasmi...")
if driver:
    try:
        driver.quit()
    except Exception:
        pass
speak("Goodbye!")
