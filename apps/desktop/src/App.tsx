import { useCallback, useEffect, useRef, useState } from "react";
import { Send } from "lucide-react";
import { ChatPanel } from "./components/ChatPanel";
import { AIOrb } from "./components/AIOrb";
import { SettingsPanel } from "./components/SettingsPanel";
import { Sidebar } from "./components/Sidebar";
import { SystemPanel } from "./components/SystemPanel";
import { RightPanel } from "./components/RightPanel";
import { CommandTerminal, LogEntry, initialLogs } from "./components/CommandTerminal";
import { useVoice } from "./hooks/useVoice";
import { api, connectWebSocket, ensureAuthenticated } from "./lib/api";
import { useJarvisStore } from "./store/useJarvisStore";
import { HUDOverlay } from "./components/HUDOverlay";
import { ProcessManager } from "./components/ProcessManager";
import { ActionConfirmDialog } from "./components/ActionConfirmDialog";
import { SelfImprovementPanel } from "./components/SelfImprovementPanel";

function App() {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<any>(null);
  const [terminalLogs, setTerminalLogs] = useState<LogEntry[]>([]);
  const [showProcessManager, setShowProcessManager] = useState(false);
  const [pendingAction, setPendingAction] = useState<any | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const [terminalLoading, setTerminalLoading] = useState(false);

  const {
    messages,
    addMessage,
    conversationId,
    setConversationId,
    listening,
    wakeWordActive,
    speaking,
    activeView,
    setStatus,
    setMetrics,
    setApiConnected,
    removeMessage,
  } = useJarvisStore();

  const getTimestamp = () => {
    const now = new Date();
    return (
      now.toLocaleTimeString("en-US", {
        hour12: false,
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      }) +
      "." +
      String(now.getMilliseconds()).padStart(3, "0")
    );
  };

  // Use a ref to break the circular dependency between handleSend and useVoice
  const handleSendRef = useRef<(text: string) => void>(() => {});

  const { speak, startRecording, stopRecording, startWakeWord, stopWakeWord } =
    useVoice(useCallback((text: string) => handleSendRef.current(text), []));

  const handleSend = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || loading) return;

      addMessage({ id: crypto.randomUUID(), role: "user", content: trimmed });
      setInput("");
      setLoading(true);

      try {
        const res = await api.chat(trimmed, conversationId ?? undefined);
        setConversationId(res.conversation_id);
        addMessage({ id: res.message_id, role: "assistant", content: res.content });
        await speak(res.content);
      } catch (e) {
        addMessage({
          id: crypto.randomUUID(),
          role: "assistant",
          content: `Sir, I encountered an error: ${e instanceof Error ? e.message : "Unknown"}.`,
        });
      } finally {
        setLoading(false);
      }
    },
    [addMessage, conversationId, loading, setConversationId, speak]
  );

  // Keep the ref in sync with the latest handleSend
  handleSendRef.current = handleSend;

  const apiOfflineShownRef = useRef(false);

  useEffect(() => {
    // Populate default terminal logs with current timestamps
    setTerminalLogs(
      initialLogs.map((l) => ({
        ...l,
        timestamp: getTimestamp(),
      }))
    );

    let isMounted = true;
    let ws: WebSocket | null = null;
    let retryTimeout: any = null;

    const establishConnection = async () => {
      try {
        await api.health();
      } catch {
        if (isMounted) {
          setApiConnected(false);
          if (!apiOfflineShownRef.current) {
            addMessage({
              id: "api-offline",
              role: "system",
              content:
                "Core API offline. Run: d:\\jarvis\\scripts\\start-api.ps1 — then refresh this page.",
            });
            apiOfflineShownRef.current = true;
          }
          retryTimeout = setTimeout(establishConnection, 2000);
        }
        return;
      }

      if (!isMounted) return;

      try {
        const authenticated = await ensureAuthenticated();
        if (authenticated) {
          setApiConnected(true);
          removeMessage("api-offline");
          removeMessage("api-key-hint");
          apiOfflineShownRef.current = false;

          const status = await api.status();
          setStatus({
            offline: status.offline_mode,
            ollama: status.ollama,
            openai: status.openai,
          });

          // Establish WebSocket connection
          ws = connectWebSocket((data) => {
            const evt = data as {
              type?: string;
              payload?: { cpu_percent?: number; memory_percent?: number; detected?: boolean };
            };
            if (evt.type === "system_metric" && evt.payload) {
              setMetrics(evt.payload.cpu_percent ?? 0, evt.payload.memory_percent ?? 0);
              setStats(evt.payload);
            }
            if (evt.type === "wake_word" && evt.payload?.detected) {
              startRecording();
            }
            if (evt.type === "action_confirm") {
              const actionData = (evt as any).payload || evt;
              setPendingAction(actionData);
            }
          });

          ws.onclose = () => {
            if (isMounted) {
              setApiConnected(false);
              retryTimeout = setTimeout(establishConnection, 3000);
            }
          };

          ws.onerror = () => {
            ws?.close();
          };

          wsRef.current = ws;
        } else {
          setApiConnected(false);
          addMessage({
            id: "api-key-hint",
            role: "system",
            content: "Could not connect. Run d:\\jarvis\\START-JARVIS.ps1 then refresh this page.",
          });
          retryTimeout = setTimeout(establishConnection, 5000);
        }
      } catch {
        setApiConnected(false);
        retryTimeout = setTimeout(establishConnection, 3000);
      }
    };

    establishConnection();

    return () => {
      isMounted = false;
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
      if (retryTimeout) {
        clearTimeout(retryTimeout);
      }
    };
  }, [addMessage, setApiConnected, setMetrics, setStatus, startRecording, removeMessage]);

  const onToggleWake = () => {
    if (wakeWordActive) stopWakeWord();
    else startWakeWord();
  };

  const onToggleMic = () => {
    if (listening) stopRecording();
    else startRecording();
  };

  const handleConfirmAction = (approved: boolean) => {
    if (pendingAction && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "confirm_action",
          confirm_id: pendingAction.confirm_id,
          approved: approved,
        })
      );
    }
    setPendingAction(null);
  };

  // Terminal actions
  const handleSendCommand = async (command: string) => {
    const trimmed = command.trim();
    if (!trimmed || terminalLoading) return;

    setTerminalLoading(true);
    const timestamp = getTimestamp();
    setTerminalLogs((prev) => [
      ...prev,
      { text: command, type: "command", timestamp },
    ]);

    try {
      setTerminalLogs((prev) => [
        ...prev,
        { text: "System debug: Sending API request...", type: "system", timestamp },
      ]);
      const res = await api.terminal(trimmed, conversationId ?? undefined);
      const resTime = getTimestamp();
      setTerminalLogs((prev) => [
        ...prev,
        { text: `System debug: API response received. Output count: ${res?.output?.length ?? 'none'}`, type: "system", timestamp: resTime },
      ]);
      if (res.conversation_id) {
        setConversationId(res.conversation_id);
      }
      if (res.output && res.output.length > 0) {
        const logsWithTime = res.output.map((out: any) => ({
          text: out.text,
          type: out.type,
          timestamp: resTime,
        }));
        setTerminalLogs((prev) => [...prev, ...logsWithTime]);
      } else {
        setTerminalLogs((prev) => [
          ...prev,
          { text: "System debug: Response output array was empty or missing.", type: "warning", timestamp: resTime },
        ]);
      }
    } catch (e) {
      const finalTime = getTimestamp();
      setTerminalLogs((prev) => [
        ...prev,
        {
          text: `Error running terminal: ${e instanceof Error ? e.message : String(e)}`,
          type: "error",
          timestamp: finalTime,
        },
      ]);
    } finally {
      setTerminalLoading(false);
    }
  };

  const handleClearTerminal = () => {
    setTerminalLogs([]);
  };

  // Kill Process
  const handleKillProcess = async (pid: number) => {
    try {
      const timestamp = getTimestamp();
      setTerminalLogs((prev) => [
        ...prev,
        { text: `System directive: Terminate process PID ${pid}`, type: "system", timestamp },
      ]);
      const res = await api.killProcess(pid);
      const finalTime = getTimestamp();
      setTerminalLogs((prev) => [
        ...prev,
        { text: res.message || `Process ${pid} killed successfully.`, type: "success", timestamp: finalTime },
      ]);
    } catch (e) {
      const finalTime = getTimestamp();
      setTerminalLogs((prev) => [
        ...prev,
        {
          text: `Failed to terminate process: ${e instanceof Error ? e.message : String(e)}`,
          type: "error",
          timestamp: finalTime,
        },
      ]);
    }
  };

  // Determine core AI status
  const getOrbStatus = (): "idle" | "listening" | "thinking" | "speaking" => {
    if (listening) return "listening";
    if (loading) return "thinking";
    if (speaking) return "speaking";
    return "idle";
  };

  return (
    <div className="h-screen flex overflow-hidden bg-background text-foreground relative">
      <Sidebar
        onToggleWake={onToggleWake}
        onToggleMic={onToggleMic}
        onSecurityClick={() => setShowProcessManager(true)}
        onMemoryClick={() => handleSendCommand("notes")}
        onOpenAppsClick={() => setShowProcessManager(true)}
        onQuickAction={(actionName) => handleSendCommand(actionName)}
      />

      <main className="flex-1 flex flex-col p-4 md:p-6 min-w-0 relative z-10">
        <HUDOverlay />
        <div className="scan-line top-0 opacity-30" />

        <header className="flex items-center justify-between mb-4 relative z-10">
          <div>
            <h1 className="font-hud text-2xl text-jarvis-cyan tracking-[0.2em]">J.A.R.V.I.S.</h1>
            <p className="text-xs text-jarvis-muted tracking-widest font-hud">
              JUST A RATHER VERY INTELLIGENT SYSTEM
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs font-hud">
            <span
              className={`w-2 h-2 rounded-full ${
                speaking ? "bg-jarvis-cyan animate-pulse" : "bg-jarvis-muted"
              }`}
            />
            {speaking ? "SPEAKING" : listening ? "LISTENING" : wakeWordActive ? "STANDBY" : "READY"}
          </div>
        </header>

        {activeView === "hud" && (
          <div className="flex-1 flex flex-col gap-4 min-h-0 relative z-10">
            {/* Top row: AI Orb (Left) & Chat View (Right) */}
            <div className="flex-1 flex flex-col lg:flex-row gap-6 min-h-0">
              <div className="hidden lg:flex flex-col items-center justify-center p-2 glass-panel border border-border/20 rounded-xl min-w-[280px]">
                <AIOrb status={getOrbStatus()} />
              </div>
              <div className="flex-1 flex flex-col hud-panel p-4 min-h-0">
                <ChatPanel messages={messages} />
                <form
                  className="mt-4 flex gap-2"
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleSend(input);
                  }}
                >
                  <input
                    className="hud-input flex-1"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Enter command, sir..."
                    disabled={loading}
                  />
                  <button
                    type="submit"
                    className="hud-button flex items-center gap-2 cursor-pointer"
                    disabled={loading}
                  >
                    <Send size={16} />
                    SEND
                  </button>
                </form>
              </div>
            </div>

            {/* Bottom Row: Console Command Terminal */}
            <CommandTerminal
              logs={terminalLogs}
              onSendCommand={handleSendCommand}
              onClearLogs={handleClearTerminal}
              loading={terminalLoading}
            />
          </div>
        )}

        {activeView === "settings" && <SettingsPanel />}
        {activeView === "system" && <SystemPanel />}
        {activeView === "improve" && <SelfImprovementPanel />}
        {activeView === "notes" && (
          <div className="hud-panel p-6 text-center text-jarvis-muted font-hud font-bold">
            Notes sync via API — use chat: &quot;create a note about...&quot;
          </div>
        )}
      </main>

      {/* Futuristic Right Diagnostics Panel */}
      <RightPanel stats={stats} onKillProcess={handleKillProcess} />

      {/* Futuristic Drawer-style Task Manager Overlay */}
      <ProcessManager
        isOpen={showProcessManager}
        onClose={() => setShowProcessManager(false)}
        processes={stats?.processes || null}
        onKill={handleKillProcess}
      />

      {/* Holographic Security Action Authorization Dialog */}
      <ActionConfirmDialog
        pendingAction={pendingAction}
        onConfirm={handleConfirmAction}
      />
    </div>
  );
}

export default App;
