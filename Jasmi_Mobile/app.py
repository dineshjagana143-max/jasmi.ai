from flask import Flask, render_template, jsonify
import subprocess
import pyttsx3
import threading

app = Flask(__name__)
speech_lock = threading.Lock()


def speak(text):
    with speech_lock:
        try:
            engine = pyttsx3.init()
            for voice in engine.getProperty("voices"):
                if "zira" in voice.name.lower():
                    engine.setProperty("voice", voice.id)
                    break
            engine.setProperty("rate", 155)
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print(f"⚠️ Voice error: {e}")


# Route for Mobile UI
@app.route("/")
def home():
    return render_template("index.html")


# Route for Commands
@app.route("/command/<action>")
def command(action):
    reply = ""

    if action == "youtube":
        subprocess.Popen("explorer https://www.youtube.com", shell=True)
        reply = "Opening YouTube."
    elif action == "google":
        subprocess.Popen("explorer https://www.google.com", shell=True)
        reply = "Opening Google."
    elif action == "calculator":
        subprocess.Popen("calc.exe")
        reply = "Opening Calculator."
    elif action == "morning":
        reply = "Good morning! Weather is 28 degrees. You have 3 meetings today. Opening your dashboard."
        subprocess.Popen("explorer https://www.google.com", shell=True)
    else:
        reply = "Unknown command."

    # Run voice in background so mobile UI doesn't freeze
    threading.Thread(target=speak, args=(reply,), daemon=True).start()
    return jsonify({"status": "success", "reply": reply})


if __name__ == "__main__":
    print("🚀 JASMI MOBILE SERVER RUNNING...")
    # host='0.0.0.0' is required for phone access
    app.run(host="0.0.0.0", port=5000, debug=False)