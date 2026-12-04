import io
import speech_recognition as sr
import pyttsx3
from faster_whisper import WhisperModel

print("Loading fast CPU speech model (base)...")
whisper_model = WhisperModel("base", device="cpu", compute_type="int8")

recognizer = sr.Recognizer()
recognizer.dynamic_energy_threshold = False
recognizer.pause_threshold = 0.45          # Snaps immediately after you finish speaking
recognizer.non_speaking_duration = 0.25

with sr.Microphone(device_index=1) as source:
    print("Calibrating mic (stay quiet for 1 second)...")
    recognizer.adjust_for_ambient_noise(source, duration=0.8)
    recognizer.energy_threshold = max(recognizer.energy_threshold, 300)
    print(f"Mic ready! (Threshold: {int(recognizer.energy_threshold)})")


def speak(text):
    """Thread-safe Windows speech output without Markdown symbols."""
    clean_text = text.replace("*", "").replace("#", "").strip()
    print(f"Assistant: {clean_text}")
    try:
        import pythoncom
        pythoncom.CoInitialize()
    except Exception:
        pass

    try:
        engine = pyttsx3.init('sapi5')
        engine.setProperty('rate', 165)  # Slightly brisker, natural pace
        engine.setProperty('volume', 1.0)
        voices = engine.getProperty('voices')
        if len(voices) > 1:
            engine.setProperty('voice', voices[1].id)
        engine.say(clean_text)
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print(f"Audio Error: {e}")


def listen(is_command=True):
    """Uses Google en-IN for accurate Indian dish names, and local Whisper for snappy commands."""
    with sr.Microphone(device_index=1) as source:
        try:
            if not is_command:
                # 1. DISH NAME MODE: Give 7 seconds
                audio = recognizer.listen(source, timeout=7, phrase_time_limit=8)
                try:
                    query = recognizer.recognize_google(audio, language="en-IN").strip().lower()
                except sr.UnknownValueError:
                    # Fallback to Gujarati recognizer on the SAME audio clip for regional dishes
                    query = recognizer.recognize_google(audio, language="gu-IN").strip()

                if query:
                    print(f"Dish heard: {query}")
                return query

            # 2. COMMAND MODE: Fast local Whisper for 'next', 'back', 'repeat', 'timer'
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)
            wav_bytes = io.BytesIO(audio.get_wav_data(convert_rate=16000, convert_width=2))
            segments, _ = whisper_model.transcribe(
                wav_bytes,
                beam_size=1,
                vad_filter=True,
                vad_parameters=dict(min_speech_duration_ms=80),
                language="en",
                initial_prompt="Commands: next, go back, repeat, set a 5 minute timer, stop timer, close app."
            )
            query = " ".join(seg.text for seg in segments).strip().lower().rstrip(".,!?")
            if query:
                print(f"Command heard: {query}")
            return query

        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return ""
        except Exception as e:
            print(f"Mic Error: {e}")
            return ""

