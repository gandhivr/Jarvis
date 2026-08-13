import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Search, Activity, SlidersHorizontal, Power, RefreshCw } from "lucide-react";

interface Process {
  pid: number;
  name: string;
  cpu: number;
  memory?: number;
  status: string;
}

interface ProcessManagerProps {
  isOpen: boolean;
  onClose: () => void;
  processes: Process[] | null;
  onKill: (pid: number) => void;
}

export function ProcessManager({ isOpen, onClose, processes, onKill }: ProcessManagerProps) {
  const [searchTerm, setSearchTerm] = useState("");
  const [sortBy, setSortBy] = useState<"cpu" | "memory">("cpu");

  const procList = processes || [];

  // Filter
  const filtered = procList.filter(
    (p) =>
      p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.pid.toString().includes(searchTerm)
  );

  // Sort
  const sorted = [...filtered].sort((a, b) => {
    if (sortBy === "cpu") {
      return b.cpu - a.cpu;
    } else {
      return (b.memory || 0) - (a.memory || 0);
    }
  });

  const getCpuColor = (val: number) => {
    if (val > 60) return "bg-red-500";
    if (val > 25) return "bg-amber-400";
    return "bg-jarvis-cyan";
  };

  const getMemColor = (val?: number) => {
    const memory = val || 0;
    if (memory > 40) return "bg-red-500";
    if (memory > 15) return "bg-amber-400";
    return "bg-jarvis-cyan";
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop blur */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm"
          />

          {/* Drawer Panel */}
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 200 }}
            className="fixed right-0 top-0 bottom-0 w-full max-w-md md:max-w-lg z-50 glass-panel-new neon-border-left shadow-2xl flex flex-col overflow-hidden"
          >
            {/* Header */}
            <div className="p-4 border-b border-jarvis-border/40 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Activity className="w-5 h-5 text-jarvis-cyan animate-pulse" />
                <div>
                  <h2 className="text-base font-bold text-foreground font-hud tracking-widest">TASK MANAGER</h2>
                  <p className="text-[10px] text-jarvis-muted -mt-0.5 font-hud">REAL-TIME SYSTEM PROCESS METRICS</p>
                </div>
              </div>

              <button
                onClick={onClose}
                className="p-1.5 hover:bg-jarvis-cyan/15 rounded-lg text-jarvis-muted hover:text-jarvis-cyan transition-colors cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Filter and sorting controls */}
            <div className="p-4 bg-jarvis-bg/40 border-b border-jarvis-border/20 flex flex-col sm:flex-row gap-3">
              {/* Search */}
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-jarvis-muted/60" />
                <input
                  type="text"
                  placeholder="Search processes..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full h-9 pl-9 pr-4 rounded-lg bg-jarvis-bg border border-jarvis-border/60 text-xs text-foreground placeholder:text-jarvis-muted/50 focus:outline-none focus:border-jarvis-cyan/50 transition-colors"
                />
              </div>

              {/* Sort by selector */}
              <div className="flex items-center gap-2">
                <SlidersHorizontal className="w-3.5 h-3.5 text-jarvis-muted" />
                <div className="flex rounded-lg bg-jarvis-bg border border-jarvis-border/40 p-0.5">
                  <button
                    onClick={() => setSortBy("cpu")}
                    className={`px-3 py-1 text-[10px] font-bold rounded-md transition-all cursor-pointer ${
                      sortBy === "cpu"
                        ? "bg-jarvis-cyan/25 text-jarvis-cyan shadow-glow"
                        : "text-jarvis-muted hover:text-foreground"
                    }`}
                  >
                    CPU
                  </button>
                  <button
                    onClick={() => setSortBy("memory")}
                    className={`px-3 py-1 text-[10px] font-bold rounded-md transition-all cursor-pointer ${
                      sortBy === "memory"
                        ? "bg-jarvis-cyan/25 text-jarvis-cyan shadow-glow"
                        : "text-jarvis-muted hover:text-foreground"
                    }`}
                  >
                    RAM
                  </button>
                </div>
              </div>
            </div>

            {/* Process list */}
            <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-2 scrollbar-thin">
              {sorted.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-24 text-center">
                  <Activity className="w-8 h-8 text-jarvis-muted/30 animate-pulse mb-2" />
                  <p className="text-xs font-semibold text-jarvis-muted">No active processes matched.</p>
                </div>
              ) : (
                sorted.map((proc) => (
                  <motion.div
                    key={proc.pid}
                    layout="position"
                    className="p-3 rounded-xl bg-jarvis-panel/30 border border-jarvis-border/30 hover:border-jarvis-cyan/35 hover:bg-jarvis-panel/50 transition-all flex items-center justify-between gap-4"
                  >
                    {/* Left: Name and PID */}
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-bold text-foreground truncate" title={proc.name}>
                        {proc.name}
                      </p>
                      <span className="text-[9px] text-jarvis-muted/70 font-mono">PID: {proc.pid}</span>
                    </div>

                    {/* Middle: CPU/RAM bars */}
                    <div className="flex items-center gap-4 w-44">
                      {/* CPU usage */}
                      <div className="flex-1 flex flex-col gap-0.5">
                        <div className="flex justify-between text-[8px] text-jarvis-muted font-bold font-hud">
                          <span>CPU</span>
                          <span className="text-foreground font-mono">{proc.cpu}%</span>
                        </div>
                        <div className="h-1.5 w-full bg-secondary/50 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all ${getCpuColor(proc.cpu)}`}
                            style={{ width: `${Math.min(100, proc.cpu)}%` }}
                          />
                        </div>
                      </div>

                      {/* Memory usage */}
                      <div className="flex-1 flex flex-col gap-0.5">
                        <div className="flex justify-between text-[8px] text-jarvis-muted font-bold font-hud">
                          <span>RAM</span>
                          <span className="text-foreground font-mono">
                            {proc.memory !== undefined ? `${proc.memory}%` : "N/A"}
                          </span>
                        </div>
                        {proc.memory !== undefined ? (
                          <div className="h-1.5 w-full bg-secondary/50 rounded-full overflow-hidden">
                            <div
                              className={`h-full rounded-full transition-all ${getMemColor(proc.memory)}`}
                              style={{ width: `${Math.min(100, proc.memory)}%` }}
                            />
                          </div>
                        ) : (
                          <div className="h-1.5 w-full bg-secondary/20 rounded-full overflow-hidden" />
                        )}
                      </div>
                    </div>

                    {/* Right: Kill button */}
                    <button
                      onClick={() => onKill(proc.pid)}
                      className="p-2 bg-red-500/10 border border-red-500/25 hover:bg-red-500 hover:text-white rounded-lg text-red-400 transition-all flex-shrink-0 cursor-pointer"
                      title="Kill Process"
                    >
                      <Power className="w-3.5 h-3.5" />
                    </button>
                  </motion.div>
                ))
              )}
            </div>

            {/* Footer Summary */}
            <div className="p-4 border-t border-jarvis-border/40 bg-jarvis-bg/40 flex items-center justify-between text-[10px] text-jarvis-muted font-hud">
              <span>TOTAL PROCESSES: {procList.length}</span>
              <span className="flex items-center gap-1">
                <RefreshCw className="w-3 h-3 animate-spin text-jarvis-cyan" />
                LIVE UPDATE ACTIVE
              </span>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
