import sys
import os
import time
import subprocess
import asyncio
from pathlib import Path
import msvcrt

# Enforcement of single-instance via Windows file locking
lock_file_fd = None
try:
    lock_file_path = "d:/jarvis/scripts/wake-daemon.lock"
    lock_file_fd = os.open(lock_file_path, os.O_CREAT | os.O_WRONLY)
    msvcrt.locking(lock_file_fd, msvcrt.LK_NBLCK, 1)
except (IOError, OSError):
    print("[Daemon] Another instance of wake-daemon.py is already running. Exiting.")
    sys.exit(0)

# Redirect output and errors to a persistent log file internally
try:
    log_file = open("d:/jarvis/scripts/wake-daemon-run.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = log_file
    sys.stderr = log_file
except Exception:
    pass

# Add backend service path to system path to import config/settings
root_dir = Path(__file__).resolve().parent.parent
api_dir = root_dir / "services" / "api"
sys.path.insert(0, str(api_dir))
os.chdir(str(api_dir))

# Try to import packages
try:
    import numpy as np
    import sounddevice as sd
    from faster_whisper import WhisperModel
    import edge_tts
    from jarvis.core.config import get_settings
except ImportError as e:
    print(f"Error importing required libraries: {e}")
    print("Please make sure you run this script using the virtual environment python interpreter.")
    print("Example: .venv\\Scripts\\python.exe scripts\\wake-daemon.py")
    sys.exit(1)

# Load settings
try:
    settings = get_settings()
    WAKE_WORD = settings.wake_word_phrase.lower()
    TTS_VOICE = settings.tts_voice
    MODEL_SIZE = settings.whisper_model
except Exception as e:
    print(f"Failed to load JARVIS settings: {e}")
    WAKE_WORD = "hey jarvis"
    TTS_VOICE = "en-US-GuyNeural"
    MODEL_SIZE = "base"

# Audio constants
SAMPLE_RATE = 16000
CHANNELS = 1
RMS_THRESHOLD = 0.0025  # Dynamic default threshold
SILENCE_LIMIT = 1.2    # Seconds of silence before stopping recording
MAX_DURATION = 4.0     # Maximum seconds per voice chunk

def calibrate_noise_floor():
    global RMS_THRESHOLD
    print("[Daemon] Calibrating microphone noise floor... Please remain silent for 1.5 seconds.")
    try:
        duration = 1.5
        fs = SAMPLE_RATE
        # Record silence / ambient sound
        recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='float32')
        sd.wait()
        ambient_rms = np.sqrt(np.mean(recording**2))
        # Dynamically set threshold, but enforce a safe minimum of 0.005 and a maximum of 0.04 to prevent issues
        calibrated_threshold = max(0.005, min(0.04, ambient_rms * 3.5))
        RMS_THRESHOLD = calibrated_threshold
        print(f"[Daemon] Calibration complete. Ambient RMS: {ambient_rms:.6f}. Dynamic RMS Threshold set to: {RMS_THRESHOLD:.6f}")
    except Exception as e:
        print(f"[Daemon] Calibration failed: {e}. Falling back to default threshold: {RMS_THRESHOLD}")

def is_api_running() -> bool:
    import urllib.request
    try:
        url = f"http://127.0.0.1:{settings.port}/api/v1/health"
    except Exception:
        url = "http://127.0.0.1:8765/api/v1/health"
    try:
        with urllib.request.urlopen(url, timeout=1.5) as response:
            return response.status == 200
    except Exception:
        return False

def launch_jarvis():
    print("[Daemon] Wake word detected! Launching JARVIS servers...")
    try:
        # Start the START-JARVIS.ps1 in a minimized/background process
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        subprocess.Popen(
            ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", "START-JARVIS.ps1"],
            cwd=str(root_dir),
            startupinfo=startupinfo
        )
        print("[Daemon] START-JARVIS.ps1 launched successfully.")
    except Exception as e:
        print(f"[Daemon] Error launching START-JARVIS.ps1: {e}")

async def speak_startup_notification():
    text = "All servers are started and Jarvis is ready for your command, sir!"
    print(f"[Daemon] Generating startup TTS: '{text}'")
    try:
        temp_dir = Path(os.environ.get("TEMP", "C:\\Temp"))
        temp_dir.mkdir(parents=True, exist_ok=True)
        audio_path = temp_dir / "jarvis_wake_startup.mp3"
        
        communicate = edge_tts.Communicate(text, TTS_VOICE)
        await communicate.save(str(audio_path))
        
        # Play using PowerShell MediaPlayer to keep it background and not block python
        ps_cmd = (
            f"Add-Type -AssemblyName PresentationCore; "
            f"$m = New-Object System.Windows.Media.MediaPlayer; "
            f"$m.Open('{audio_path}'); "
            f"$m.Play(); "
            f"Start-Sleep -s 6"
        )
        subprocess.Popen(["powershell", "-Command", ps_cmd])
        print("[Daemon] Playing startup speech notification.")
    except Exception as e:
        print(f"[Daemon] Error in TTS notification: {e}")

def listen_loop(model):
    print(f"[Daemon] Listening on microphone for wake word '{WAKE_WORD}'...")
    chunk_size = 1600  # 100ms at 16000Hz
    
    stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, dtype='float32')
    with stream:
        audio_buffer = []
        silent_chunks = 0
        speaking = False
        
        while True:
            # Check if API comes online (released mic stream if so)
            if is_api_running():
                print("[Daemon] Backend API is online. Releasing mic and going to stand-by.")
                return "API_ONLINE"
                
            try:
                data, overflowed = stream.read(chunk_size)
            except Exception as e:
                print(f"[Daemon] Error reading audio stream: {e}")
                time.sleep(0.5)
                continue
                
            rms = np.sqrt(np.mean(data**2))
            
            if rms > RMS_THRESHOLD:
                if not speaking:
                    print("[Daemon] Sound activity detected, listening...")
                    speaking = True
                audio_buffer.append(data)
                silent_chunks = 0
            elif speaking:
                audio_buffer.append(data)
                silent_chunks += 1
                
                # Check if speech is finished or limit is hit
                duration_sec = len(audio_buffer) * chunk_size / SAMPLE_RATE
                silence_sec = silent_chunks * chunk_size / SAMPLE_RATE
                
                if silence_sec >= SILENCE_LIMIT or duration_sec >= MAX_DURATION:
                    print("[Daemon] Processing audio slice...")
                    full_audio = np.concatenate(audio_buffer).flatten()
                    
                    # Reset speech detection state
                    speaking = False
                    audio_buffer = []
                    silent_chunks = 0
                    
                    # Run faster-whisper transcription
                    try:
                        # Normalize audio volume so Whisper receives it at optimal levels
                        peak = np.max(np.abs(full_audio))
                        if peak < 0.01:
                            print(f"[Daemon] Ignoring silent/static audio slice (peak: {peak:.6f})")
                        else:
                            full_audio = full_audio / peak
                            segments, info = model.transcribe(full_audio, language="en", beam_size=5)
                            text = " ".join(s.text.strip() for s in segments).lower()
                            # Clean speech of common punctuations
                            text_clean = "".join(c for c in text if c.isalnum() or c.isspace()).strip()
                            print(f"[Daemon] Heard: '{text_clean}' (lang: {info.language}, prob: {info.language_probability:.2f})")
                            
                            # Match wake word and its common phonetic mis-transcriptions
                            wake_variants = [
                                "jarvis", "jarv", "jarves", "arvis", "garvis", "travis", "charvis", "hey jarvis", "hi jarvis",
                                "javis", "jervis", "gervis", "service", "java", "driver", "office", "device", "jar of ice", "charlie", "jarbase"
                            ]
                            matched = any(variant in text_clean for variant in wake_variants) or (WAKE_WORD in text_clean)
                            if matched:
                                return "WAKE_DETECTED"
                    except Exception as e:
                        print(f"[Daemon] Error transcribing: {e}")
            else:
                # Pre-roll buffer to keep the start of speech intact
                audio_buffer.append(data)
                if len(audio_buffer) > 10:  # Keep last 1000ms (1 second)
                    audio_buffer.pop(0)
                    
            time.sleep(0.01)

async def main():
    print("[Daemon] Starting JARVIS Wake-Up Daemon...")
    print(f"[Daemon] Configuration -> Wake Word: '{WAKE_WORD}', TTS Voice: '{TTS_VOICE}', Whisper Model: '{MODEL_SIZE}'")
    
    # Load Whisper Model
    print(f"[Daemon] Loading Whisper model '{MODEL_SIZE}'...")
    try:
        model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
        print("[Daemon] Whisper model loaded successfully.")
    except Exception as e:
        print(f"[Daemon] Critical Error loading Whisper model: {e}")
        sys.exit(1)
        
    while True:
        if is_api_running():
            print("[Daemon] JARVIS is currently online. Sleeping for 10 seconds...")
            await asyncio.sleep(10)
        else:
            print("[Daemon] JARVIS is offline. Activating voice wake listener...")
            
            # Calibrate noise floor
            await asyncio.to_thread(calibrate_noise_floor)
            
            # Listen on mic (blocks until wake detected or API comes online)
            result = await asyncio.to_thread(listen_loop, model)
            
            if result == "WAKE_DETECTED":
                # Trigger startup
                launch_jarvis()
                # Synthesize and play response
                await speak_startup_notification()
                # Sleep a bit to allow server to boot before checking health again
                await asyncio.sleep(8)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[Daemon] Daemon shut down by user request.")
