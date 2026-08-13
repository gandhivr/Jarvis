import { useEffect, useRef } from "react";
import { motion } from "framer-motion";
import type { Message } from "../store/useJarvisStore";

interface ChatPanelProps {
  messages: Message[];
}

export function ChatPanel({ messages }: ChatPanelProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex-1 overflow-y-auto space-y-3 pr-2 min-h-0">
      {messages.map((msg) => (
        <motion.div
          key={msg.id}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
        >
          <div
            className={`max-w-[85%] px-4 py-2 rounded-lg text-sm leading-relaxed ${
              msg.role === "user"
                ? "bg-jarvis-cyan/15 border border-jarvis-cyan/30 text-jarvis-cyan"
                : msg.role === "system"
                ? "bg-yellow-900/20 border border-yellow-600/30 text-yellow-300 italic"
                : "hud-panel text-slate-200"
            }`}
          >
            {msg.role === "assistant" && (
              <span className="font-hud text-xs text-jarvis-cyan block mb-1 tracking-widest">
                J.A.R.V.I.S.
              </span>
            )}
            {msg.role === "system" && (
              <span className="font-hud text-xs text-yellow-500 block mb-1 tracking-widest">
                SYSTEM
              </span>
            )}
            {msg.content}
          </div>
        </motion.div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
