import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import {
  Terminal as TerminalIcon,
  ChevronRight,
  Circle,
  Trash2,
  Clock,
} from "lucide-react";

export interface LogEntry {
  text: string;
  type: string;
  timestamp: string;
}

const initialLogs = [
  { text: "JARVIS MAIN CONSOLE ACTIVE", type: "header" },
  { text: "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", type: "divider" },
  { text: "Connecting to local FastAPI server core...", type: "system" },
  { text: "Establishing system command channels...", type: "system" },
  { text: "Type 'help' to review console operations, sir.", type: "briefing" },
  { text: "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", type: "divider" },
];

const autocompleteKeywords = [
  "help",
  "sysinfo",
  "clear",
  "shell ",
  "py ",
  "kill ",
  "ping",
];

function MatrixRain() {
  const [streams, setStreams] = useState<
    Array<{
      id: number;
      left: number;
      duration: number;
      delay: number;
    }>
  >([]);

  useEffect(() => {
    setStreams(
      Array.from({ length: 15 }, (_, i) => ({
        id: i,
        left: i * 7 + Math.random() * 2,
        duration: 2 + Math.random() * 2,
        delay: Math.random() * 2,
      }))
    );
  }, []);

  if (streams.length === 0) return null;

  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none opacity-5">
      {streams.map((stream) => (
        <motion.div
          key={stream.id}
          className="absolute w-px bg-gradient-to-b from-primary to-transparent"
          style={{
            left: `${stream.left}%`,
            height: "25px",
          }}
          initial={{ top: "-25px" }}
          animate={{ top: "100%" }}
          transition={{
            duration: stream.duration,
            delay: stream.delay,
            repeat: Infinity,
            ease: "linear",
          }}
        />
      ))}
    </div>
  );
}

interface CommandTerminalProps {
  logs: LogEntry[];
  onSendCommand: (command: string) => void;
  onClearLogs: () => void;
  loading?: boolean;
}

export function CommandTerminal({
  logs,
  onSendCommand,
  onClearLogs,
  loading = false,
}: CommandTerminalProps) {
  const [inputValue, setInputValue] = useState("");
  const [showTimestamps, setShowTimestamps] = useState(true);

  // Command History States
  const [history, setHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState(-1);

  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [cursorVisible, setCursorVisible] = useState(true);

  // Cursor blink
  useEffect(() => {
    const interval = setInterval(() => {
      setCursorVisible((prev) => !prev);
    }, 500);
    return () => clearInterval(interval);
  }, []);

  // Auto scroll
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [logs]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = inputValue.trim();
    if (!trimmed || loading) return;

    // Add to history
    const newHistory = [...history, trimmed];
    setHistory(newHistory);
    setHistoryIndex(newHistory.length);

    onSendCommand(trimmed);
    setInputValue("");
  };

  // Arrow navigation for history, tab for autocompletion
  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (loading) return;
    if (e.key === "ArrowUp") {
      e.preventDefault();
      if (history.length === 0) return;

      const newIndex = historyIndex > 0 ? historyIndex - 1 : 0;
      setHistoryIndex(newIndex);
      setInputValue(history[newIndex]);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      if (history.length === 0) return;

      const newIndex =
        historyIndex < history.length - 1
          ? historyIndex + 1
          : history.length;
      setHistoryIndex(newIndex);
      if (newIndex === history.length) {
        setInputValue("");
      } else {
        setInputValue(history[newIndex]);
      }
    } else if (e.key === "Tab") {
      e.preventDefault();
      const currentVal = inputValue.toLowerCase().trim();
      if (!currentVal) return;

      const matched = autocompleteKeywords.find((keyword) =>
        keyword.startsWith(currentVal)
      );
      if (matched) {
        setInputValue(matched);
      }
    }
  };

  const getLogColor = (type: string) => {
    switch (type) {
      case "header":
        return "text-primary font-bold tracking-widest font-hud";
      case "divider":
        return "text-primary/30";
      case "success":
        return "text-chart-5";
      case "error":
        return "text-red-400 font-bold";
      case "system":
        return "text-primary/95";
      case "info":
        return "text-accent";
      case "progress":
        return "text-neon-purple";
      case "ready":
        return "text-primary font-bold neon-text";
      case "ai-speak":
        return "text-foreground font-sans text-xs tracking-wide";
      case "command":
        return "text-chart-5 font-bold";
      case "proactive":
        return "text-amber-400 font-bold";
      case "briefing":
        return "text-primary font-semibold font-hud";
      case "confirm":
        return "text-chart-1 font-bold animate-pulse";
      default:
        return "text-muted-foreground";
    }
  };

  const getPrefix = (type: string) => {
    switch (type) {
      case "header":
      case "divider":
        return "";
      case "success":
        return "✓ ";
      case "error":
        return "✗ ";
      case "system":
        return "◈ ";
      case "info":
        return "◇ ";
      case "ready":
        return "★ ";
      case "ai-speak":
        return "🤖 ";
      case "proactive":
        return "🔔 ";
      case "briefing":
        return "📋 ";
      case "confirm":
        return "⚠️ ";
      default:
        return "  ";
    }
  };

  return (
    <motion.div
      initial={{ y: 50, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.5, delay: 0.1 }}
      className="h-40 md:h-48 glass-panel neon-border flex flex-col relative overflow-hidden rounded-xl"
    >
      {/* Dynamic Rain Overlay */}
      <MatrixRain />

      {/* Terminal Title Bar */}
      <div className="flex items-center gap-2 px-4 py-2 border-b border-border/30 relative z-10 shrink-0 select-none">
        <div className="flex gap-1">
          <Circle className="w-2.5 h-2.5 fill-red-500/80 text-red-500/50" />
          <Circle className="w-2.5 h-2.5 fill-yellow-500/80 text-yellow-500/50" />
          <Circle className="w-2.5 h-2.5 fill-chart-5/80 text-chart-5/50" />
        </div>
        <div className="flex items-center gap-1.5 ml-2">
          <TerminalIcon className="w-3.5 h-3.5 text-primary animate-pulse" />
          <span className="text-[10px] font-mono font-bold text-foreground uppercase tracking-widest">
            JARVIS CONSOLE OVERLAY
          </span>
        </div>
        <div className="ml-auto flex items-center gap-3">
          <button
            onClick={() => setShowTimestamps(!showTimestamps)}
            className={`p-1 rounded hover:bg-secondary/40 text-muted-foreground transition-all flex items-center ${
              showTimestamps ? "text-primary" : ""
            }`}
            title="Toggle Timestamps"
          >
            <Clock className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={onClearLogs}
            className="p-1 rounded hover:bg-secondary/40 text-muted-foreground hover:text-red-400 transition-all cursor-pointer"
            title="Clear Logs"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>

          <div className="flex items-center gap-1">
            <motion.div
              className={`w-1.5 h-1.5 rounded-full ${loading ? "bg-amber-500" : "bg-chart-5"}`}
              animate={{
                boxShadow: loading
                  ? [
                      "0 0 0 0 rgba(245, 158, 11, 0.5)",
                      "0 0 0 4px rgba(245, 158, 11, 0)",
                    ]
                  : [
                      "0 0 0 0 oklch(0.8 0.12 160 / 0.5)",
                      "0 0 0 4px oklch(0.8 0.12 160 / 0)",
                    ],
              }}
              transition={{ duration: 1.2, repeat: Infinity }}
            />
            <span className="text-[9px] font-mono text-muted-foreground font-bold">
              {loading ? "SYS-BUSY" : "SYS-LINK"}
            </span>
          </div>
        </div>
      </div>

      {/* Logs output list */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto p-3 font-mono text-[11px] space-y-1 relative z-10 scrollbar-thin select-text"
      >
        {logs.map((log, index) => (
          <div
            key={index}
            className="flex gap-2 hover:bg-primary/5 px-1 rounded transition-colors"
          >
            {showTimestamps &&
              log.type !== "header" &&
              log.type !== "divider" && (
                <span className="text-muted-foreground/30 shrink-0 font-mono">
                  [{log.timestamp}]
                </span>
              )}
            <span className={getLogColor(log.type)}>
              {getPrefix(log.type)}
              {log.text}
            </span>
          </div>
        ))}
      </div>

      {/* Command prompt form input */}
      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-1 px-4 py-2 border-t border-border/30 relative z-10 bg-background/40 shrink-0"
      >
        <span className="text-primary font-mono text-xs font-bold select-none">
          JARVIS://
        </span>
        <ChevronRight className="w-3.5 h-3.5 text-accent select-none" />
        <input
          ref={inputRef}
          type="text"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={loading ? "JARVIS is processing directive..." : "Execute shell ($ cmd), python (py expr), sysinfo, or chat..."}
          className="flex-1 bg-transparent text-xs font-mono text-foreground placeholder:text-muted-foreground/30 outline-none"
          disabled={loading}
        />
        <motion.span
          className="w-1.5 h-3.5 bg-primary rounded-sm"
          animate={{ opacity: cursorVisible ? 1 : 0 }}
          transition={{ duration: 0.1 }}
        />
      </form>
    </motion.div>
  );
}

export { initialLogs };
