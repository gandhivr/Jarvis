import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ShieldAlert, Check, X } from "lucide-react";

interface ActionConfirmDialogProps {
  pendingAction: {
    confirm_id: string;
    action: string;
    risk: "high" | "critical";
    timeout: number;
  } | null;
  onConfirm: (approved: boolean) => void;
}

export function ActionConfirmDialog({ pendingAction, onConfirm }: ActionConfirmDialogProps) {
  const [timeLeft, setTimeLeft] = useState(30);

  useEffect(() => {
    if (!pendingAction) return;

    setTimeLeft(pendingAction.timeout || 30);

    const interval = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          clearInterval(interval);
          onConfirm(false); // Auto-deny on timeout
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [pendingAction, onConfirm]);

  if (!pendingAction) return null;

  const isCritical = pendingAction.risk === "critical";
  const percent = (timeLeft / (pendingAction.timeout || 30)) * 100;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
        {/* Backdrop blur */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="absolute inset-0 bg-black/70 backdrop-blur-md"
        />

        {/* Modal dialog */}
        <motion.div
          initial={{ scale: 0.9, y: 20, opacity: 0 }}
          animate={{ scale: 1, y: 0, opacity: 1 }}
          exit={{ scale: 0.9, y: 20, opacity: 0 }}
          transition={{ type: "spring", duration: 0.4 }}
          className="relative w-full max-w-md rounded-2xl glass-panel-new border border-jarvis-border/40 shadow-2xl p-6 flex flex-col gap-4 z-10 overflow-hidden"
        >
          {/* Top warning ribbon */}
          <div className={`absolute top-0 left-0 right-0 h-1.5 ${isCritical ? "bg-red-500 animate-pulse" : "bg-amber-400"}`} />

          {/* Title / Header */}
          <div className="flex items-start gap-4">
            <div className={`p-3 rounded-xl ${isCritical ? "bg-red-500/10 text-red-400" : "bg-amber-400/10 text-amber-400"}`}>
              <ShieldAlert className="w-6 h-6 animate-pulse" />
            </div>

            <div className="flex-1 min-w-0">
              <h2 className="text-base font-bold text-foreground font-hud tracking-wide">
                Security Authorization Requested
              </h2>
              <span className={`inline-block px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider mt-1 font-hud ${
                isCritical
                  ? "bg-red-500/20 text-red-400 border border-red-500/30"
                  : "bg-amber-400/20 text-amber-400 border border-amber-400/30"
              }`}>
                {pendingAction.risk} Risk
              </span>
            </div>
          </div>

          {/* Description */}
          <div className="p-4 rounded-xl bg-jarvis-bg/40 border border-jarvis-border/30 my-1">
            <p className="text-[10px] text-jarvis-muted font-bold font-hud">ACTION TO EXECUTE:</p>
            <p className="text-sm font-bold text-foreground mt-1 break-words font-hud tracking-wide">{pendingAction.action}</p>
          </div>

          {/* Warning notice */}
          <p className="text-xs text-jarvis-muted leading-relaxed font-hud font-semibold">
            Sir, this is a restricted system override. Please verify the command details before proceeding.
          </p>

          {/* Countdown timer */}
          <div className="flex items-center justify-between text-xs text-jarvis-muted border-t border-jarvis-border/20 pt-3 mt-1 font-hud">
            <span>Override window closes in: {timeLeft}s</span>
            <div className="w-24 h-1.5 bg-jarvis-bg rounded-full overflow-hidden">
              <motion.div
                className={`h-full ${isCritical ? "bg-red-500" : "bg-amber-400"}`}
                animate={{ width: `${percent}%` }}
                transition={{ duration: 1, ease: "linear" }}
              />
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex gap-3 mt-2">
            <button
              onClick={() => onConfirm(false)}
              className="flex-1 h-10 rounded-xl bg-jarvis-bg/50 hover:bg-jarvis-bg border border-jarvis-border/50 text-xs font-bold text-jarvis-muted hover:text-foreground transition-all flex items-center justify-center gap-2 cursor-pointer font-hud"
            >
              <X className="w-4 h-4" />
              CANCEL
            </button>
            <button
              onClick={() => onConfirm(true)}
              className={`flex-1 h-10 rounded-xl text-xs font-bold text-white shadow-lg flex items-center justify-center gap-2 transition-all cursor-pointer font-hud ${
                isCritical
                  ? "bg-gradient-to-r from-red-500 to-purple-600 shadow-red-500/25 hover:brightness-110"
                  : "bg-gradient-to-r from-amber-400 to-amber-500 shadow-amber-400/25 hover:brightness-110"
              }`}
            >
              <Check className="w-4 h-4" />
              AUTHORIZE
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
