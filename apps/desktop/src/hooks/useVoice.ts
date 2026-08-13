import { useCallback, useRef } from "react";
import { api } from "../lib/api";
import { useJarvisStore } from "../store/useJarvisStore";

const WAKE_PHRASES = ["hey jarvis", "ok jarvis", "jarvis"];

function getSpeechRecognition(): (new () => SpeechRecognition) | null {
  const w = window as unknown as {
    SpeechRecognition?: new () => SpeechRecognition;
    webkitSpeechRecognition?: new () => SpeechRecognition;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function useVoice(onTranscript: (text: string) => void) {
  const pttRef = useRef<SpeechRecognition | null>(null);
  const wakeRef = useRef<SpeechRecognition | null>(null);
  const wakeRestartTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const { setListening, setWakeWordActive, setSpeaking } = useJarvisStore();

  // ── SPEAK ──────────────────────────────────────────────────────────────────
  const speak = useCallback(async (text: string) => {
    setSpeaking(true);
    try {
      const blob = await api.speak(text);
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      await new Promise<void>((resolve) => {
        audio.onended = () => { URL.revokeObjectURL(url); resolve(); };
        audio.onerror = () => { URL.revokeObjectURL(url); resolve(); };
        audio.play().catch(() => resolve());
      });
    } catch {
      speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1;
      utterance.pitch = 0.9;
      await new Promise<void>((resolve) => {
        utterance.onend = () => resolve();
        utterance.onerror = () => resolve();
        speechSynthesis.speak(utterance);
      });
    } finally {
      setSpeaking(false);
    }
  }, [setSpeaking]);

  // ── PUSH-TO-TALK (Web Speech API — works in Chrome/Edge) ───────────────────
  const startRecording = useCallback(() => {
    const SpeechRecognition = getSpeechRecognition();

    if (!SpeechRecognition) {
      onTranscript("(Please use Chrome or Edge for voice input)");
      return;
    }

    // Already recording — ignore
    if (pttRef.current) return;

    // Pause wake word while recording
    if (wakeRef.current) {
      try { wakeRef.current.abort(); } catch { /* ignore */ }
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";
    recognition.maxAlternatives = 3;

    recognition.onstart = () => {
      setListening(true);
    };

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      // Pick best result
      let best = "";
      for (let i = 0; i < event.results.length; i++) {
        const t = event.results[i][0]?.transcript?.trim();
        if (t && t.length > best.length) best = t;
      }
      if (best) {
        onTranscript(best);
      }
    };

    recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
      const err = event.error;
      if (err === "no-speech") {
        // Do nothing — user held button without speaking, that's fine
      } else if (err === "not-allowed" || err === "permission-denied") {
        onTranscript("(Mic blocked — click the mic icon in Chrome's address bar to allow)");
      } else if (err === "network") {
        onTranscript("(Network error — speech recognition needs internet in Chrome)");
      } else {
        console.warn("PTT error:", err);
      }
    };

    recognition.onend = () => {
      pttRef.current = null;
      setListening(false);

      // Restart wake word after PTT ends (if it was active)
      if (useJarvisStore.getState().wakeWordActive && wakeRef.current === null) {
        _restartWake();
      }
    };

    pttRef.current = recognition;
    try {
      recognition.start();
    } catch (e) {
      console.error("PTT start failed:", e);
      pttRef.current = null;
      setListening(false);
    }
  }, [onTranscript, setListening]); // eslint-disable-line react-hooks/exhaustive-deps

  const stopRecording = useCallback(() => {
    if (pttRef.current) {
      try { pttRef.current.stop(); } catch { /* ignore */ }
      // onend will fire and clean up
    }
  }, []);

  // ── WAKE WORD ──────────────────────────────────────────────────────────────
  // Internal: build and start a wake recognition instance
  const _restartWake = useCallback(() => {
    const SpeechRecognition = getSpeechRecognition();
    if (!SpeechRecognition) return;
    if (!useJarvisStore.getState().wakeWordActive) return;
    if (wakeRef.current) return;

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";
    recognition.maxAlternatives = 1;

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      if (useJarvisStore.getState().listening) return; // PTT is active
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const t = event.results[i][0].transcript.toLowerCase().trim();
        if (WAKE_PHRASES.some((p) => t.includes(p))) {
          // Stop wake word, say "Yes sir", then start PTT
          try { recognition.abort(); } catch { /* ignore */ }
          wakeRef.current = null;

          speak("Yes, sir?").then(() => {
            // Only start PTT if wake word is still supposed to be active
            if (useJarvisStore.getState().wakeWordActive) {
              startRecording();
            }
          });
          return;
        }
      }
    };

    recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
      if (event.error !== "no-speech" && event.error !== "aborted") {
        console.warn("Wake word error:", event.error);
      }
    };

    recognition.onend = () => {
      wakeRef.current = null;
      // Auto-restart unless stopped
      if (useJarvisStore.getState().wakeWordActive && !useJarvisStore.getState().listening) {
        if (wakeRestartTimer.current) clearTimeout(wakeRestartTimer.current);
        wakeRestartTimer.current = setTimeout(() => {
          _restartWake();
        }, 200);
      }
    };

    wakeRef.current = recognition;
    try {
      recognition.start();
    } catch (e) {
      console.warn("Wake start failed:", e);
      wakeRef.current = null;
    }
  }, [speak, startRecording]);

  const startWakeWord = useCallback(() => {
    setWakeWordActive(true);
    _restartWake();
  }, [setWakeWordActive, _restartWake]);

  const stopWakeWord = useCallback(() => {
    setWakeWordActive(false);
    if (wakeRestartTimer.current) {
      clearTimeout(wakeRestartTimer.current);
      wakeRestartTimer.current = null;
    }
    if (wakeRef.current) {
      try { wakeRef.current.abort(); } catch { /* ignore */ }
      wakeRef.current = null;
    }
  }, [setWakeWordActive]);

  return { speak, startRecording, stopRecording, startWakeWord, stopWakeWord };
}
