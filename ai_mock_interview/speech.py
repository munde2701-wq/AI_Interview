"""Speech-to-text using the SpeechRecognition library (Google Web Speech API, needs internet)."""
import io


def transcribe_audio(audio_bytes: bytes):
    """Returns (text, error). Expects WAV/AIFF/FLAC bytes (Streamlit's audio_input gives WAV)."""
    try:
        import speech_recognition as sr
    except ImportError:
        return "", "SpeechRecognition is not installed. Run: pip install SpeechRecognition"
    if not audio_bytes:
        return "", "No audio received."
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio), None
    except sr.UnknownValueError:
        return "", "Could not understand the audio. Please speak clearly and try again."
    except sr.RequestError as exc:
        return "", f"Speech service unavailable (check your internet connection): {exc}"
    except Exception as exc:  # corrupt file, unsupported format, ...
        return "", f"Could not read the audio file: {exc}"
