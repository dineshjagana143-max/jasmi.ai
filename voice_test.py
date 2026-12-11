import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import pyttsx3

print("Listening... Speak now (3 seconds)!")

# 1. Record Audio
samplerate = 16000
duration = 3
print(f"Recording for {duration} seconds...")

recording = sd.rec(
    int(duration * samplerate),
    samplerate=samplerate,
    channels=1,
    dtype="int16"
)
sd.wait()
print("Recording complete!")

# 2. Convert to float32 for Whisper (normalize)
audio_float = recording.flatten().astype(np.float32) / 32768.0

# 3. Transcribe Speech to Text
print("Processing audio...")
model = WhisperModel("tiny", device="cpu", compute_type="int8")
segments, info = model.transcribe(audio_float, beam_size=1, language="en")

text = "".join([segment.text for segment in segments])
print(f"You said: {text.strip()}")

# 4. Text to Speech Response
if text.strip():
    print("Jasmi Speaking...")
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    for voice in voices:
        if "zira" in voice.name.lower():
            engine.setProperty("voice", voice.id)
            break
    engine.setProperty("rate", 150)
    engine.say(text)
    engine.runAndWait()
else:
    print("No speech detected. Try speaking louder!")

print("Task Complete!")