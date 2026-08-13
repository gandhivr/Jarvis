import { useEffect, useState } from "react";
import { api, setApiKey } from "../lib/api";
import { useJarvisStore } from "../store/useJarvisStore";

export function SettingsPanel() {
  const { setStatus, setApiConnected } = useJarvisStore();
  const [openaiKey, setOpenaiKey] = useState("");
  const [geminiKey, setGeminiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState("gemini-1.5-flash");
  const [ollamaModel, setOllamaModel] = useState("llama3.2");
  const [provider, setProvider] = useState("auto");
  const [offlineMode, setOfflineMode] = useState(false);
  const [apiKeyInput, setApiKeyInput] = useState(localStorage.getItem("jarvis_api_key") || "");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.settings().then((s) => {
      if (s.openai_api_key) setOpenaiKey("••••••••");
      if (s.gemini_api_key) setGeminiKey("••••••••");
      if (s.gemini_model) setGeminiModel(String(s.gemini_model));
      if (s.ollama_model) setOllamaModel(String(s.ollama_model));
      if (s.llm_provider) setProvider(String(s.llm_provider));
      if (s.offline_mode !== undefined) {
        setOfflineMode(String(s.offline_mode).toLowerCase() === "true");
      }
    }).catch(() => {});
  }, []);

  const save = async () => {
    if (apiKeyInput.trim()) setApiKey(apiKeyInput.trim());
    try {
      await api.verifyAuth();
      setApiConnected(true);
    } catch {
      setApiConnected(false);
      alert("API key rejected. Copy the exact key from %APPDATA%\\Jarvis\\.api_key");
      return;
    }
    await api.patchSettings({
      openai_api_key: openaiKey.startsWith("•") ? undefined : openaiKey,
      gemini_api_key: geminiKey.startsWith("•") ? undefined : geminiKey,
      gemini_model: geminiModel,
      ollama_model: ollamaModel,
      llm_provider: provider,
      offline_mode: offlineMode,
    });
    setStatus({ offline: offlineMode });
    const status = await api.status();
    setStatus({
      offline: offlineMode,
      ollama: status.ollama,
      openai: status.openai,
    });
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="hud-panel p-6 max-w-xl mx-auto space-y-6">
      <h2 className="font-hud text-jarvis-cyan text-lg tracking-wider">SYSTEM CONFIGURATION</h2>

      <div>
        <label className="text-xs text-jarvis-muted uppercase tracking-wider">Local API Key</label>
        <input
          className="hud-input mt-1"
          value={apiKeyInput}
          onChange={(e) => setApiKeyInput(e.target.value)}
          placeholder="From %APPDATA%/Jarvis/.api_key"
        />
      </div>

      <div>
        <label className="text-xs text-jarvis-muted uppercase tracking-wider">OpenAI API Key</label>
        <input
          type="password"
          className="hud-input mt-1"
          value={openaiKey}
          onChange={(e) => setOpenaiKey(e.target.value)}
          placeholder="sk-..."
        />
      </div>

      <div>
        <label className="text-xs text-jarvis-muted uppercase tracking-wider">Gemini API Key (Free & Fast)</label>
        <input
          type="password"
          className="hud-input mt-1"
          value={geminiKey}
          onChange={(e) => setGeminiKey(e.target.value)}
          placeholder="AIzaSy..."
        />
      </div>

      <div>
        <label className="text-xs text-jarvis-muted uppercase tracking-wider">Gemini Model</label>
        <input className="hud-input mt-1" value={geminiModel} onChange={(e) => setGeminiModel(e.target.value)} />
      </div>

      <div>
        <label className="text-xs text-jarvis-muted uppercase tracking-wider">Ollama Model</label>
        <input className="hud-input mt-1" value={ollamaModel} onChange={(e) => setOllamaModel(e.target.value)} />
      </div>

      <div>
        <label className="text-xs text-jarvis-muted uppercase tracking-wider">LLM Provider</label>
        <select
          className="hud-input mt-1"
          value={provider}
          onChange={(e) => setProvider(e.target.value)}
        >
          <option value="auto">Auto</option>
          <option value="ollama">Ollama</option>
          <option value="openai">OpenAI</option>
          <option value="gemini">Gemini (Free & Fast)</option>
        </select>
      </div>

      <label className="flex items-center gap-3 cursor-pointer">
        <input
          type="checkbox"
          checked={offlineMode}
          onChange={(e) => setOfflineMode(e.target.checked)}
          className="accent-jarvis-cyan"
        />
        <span className="text-sm">Offline mode (Ollama only, no web)</span>
      </label>

      <button type="button" className="hud-button" onClick={save}>
        {saved ? "SAVED" : "SAVE CONFIGURATION"}
      </button>
    </div>
  );
}
