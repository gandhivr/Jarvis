import {
  Activity,
  FileText,
  LayoutDashboard,
  Mic,
  MicOff,
  Settings,
  Wifi,
  WifiOff,
  AppWindow,
  Globe,
  Home,
  Music,
  Shield,
  Camera,
  Workflow,
  Brain,
  Wrench,
} from "lucide-react";
import { useJarvisStore } from "../store/useJarvisStore";
import { motion } from "framer-motion";

const quickActions = [
  { icon: AppWindow, label: "Open Apps", color: "from-jarvis-cyan to-blue-500", action: "open-apps" },
  { icon: Globe, label: "Browser", color: "from-blue-500 to-purple-500", action: "browser" },
  { icon: Home, label: "Smart Home", color: "from-purple-500 to-pink-500", action: "smart-home" },
  { icon: Music, label: "Music", color: "from-jarvis-cyan to-blue-500", action: "music" },
  { icon: Shield, label: "Security", color: "from-blue-500 to-jarvis-cyan", action: "security" },
  { icon: Camera, label: "Vision", color: "from-jarvis-cyan to-purple-500", action: "vision" },
  { icon: Workflow, label: "Automation", color: "from-purple-500 to-blue-500", action: "automation" },
  { icon: Brain, label: "AI Memory", color: "from-jarvis-cyan to-purple-500", action: "memory" },
];

interface SidebarProps {
  onToggleWake: () => void;
  onToggleMic: () => void;
  onSecurityClick: () => void;
  onMemoryClick: () => void;
  onOpenAppsClick: () => void;
  onQuickAction: (action: string) => void;
}

export function Sidebar({
  onToggleWake,
  onToggleMic,
  onSecurityClick,
  onMemoryClick,
  onOpenAppsClick,
  onQuickAction,
}: SidebarProps) {
  const {
    activeView,
    setActiveView,
    wakeWordActive,
    listening,
    offline,
    ollamaOnline,
    openaiOnline,
    apiConnected,
    cpuPercent,
    memoryPercent,
  } = useJarvisStore();

  const nav = [
    { id: "hud" as const, icon: LayoutDashboard, label: "HUD" },
    { id: "system" as const, icon: Activity, label: "System" },
    { id: "notes" as const, icon: FileText, label: "Notes" },
    { id: "improve" as const, icon: Wrench, label: "Self-Improve" },
    { id: "settings" as const, icon: Settings, label: "Settings" },
  ];

  const handleActionClick = (actionName: string) => {
    if (actionName === "security") {
      onSecurityClick();
    } else if (actionName === "memory") {
      onMemoryClick();
    } else if (actionName === "open-apps") {
      onOpenAppsClick();
    } else {
      onQuickAction(actionName);
    }
  };

  return (
    <aside className="w-16 md:w-20 lg:w-56 xl:w-64 h-full glass-panel border-r border-jarvis-border flex flex-col shrink-0 z-20 select-none rounded-none">
      {/* Logo Section */}
      <div className="p-3 lg:p-4 border-b border-jarvis-border/30 w-full shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 md:w-10 md:h-10 rounded-xl bg-gradient-to-br from-jarvis-cyan to-purple-600 flex items-center justify-center animate-neon-pulse shrink-0">
            <span className="text-white font-hud font-bold text-sm md:text-base">J</span>
          </div>
          <div className="hidden lg:block min-w-0">
            <h1 className="text-sm font-bold tracking-[0.15em] neon-text text-jarvis-cyan truncate font-hud">JARVIS</h1>
            <p className="text-[8px] text-jarvis-muted font-hud font-bold tracking-widest mt-0.5">AI SYSTEM v3.0</p>
          </div>
        </div>
      </div>

      {/* Main Views Navigation */}
      <div className="p-2 lg:p-3 border-b border-jarvis-border/20 shrink-0">
        <p className="hidden lg:block text-[9px] text-jarvis-muted uppercase tracking-widest font-hud font-bold mb-2 px-2">
          SYSTEM VIEWS
        </p>
        <div className="flex flex-col gap-1">
          {nav.map(({ id, icon: Icon, label }) => (
            <button
              key={id}
              type="button"
              title={label}
              onClick={() => setActiveView(id)}
              className={`w-full flex items-center justify-center lg:justify-start gap-3 p-2.5 rounded-lg transition-all cursor-pointer ${
                activeView === id
                  ? "bg-jarvis-cyan/15 text-jarvis-cyan shadow-glow border border-jarvis-cyan/25"
                  : "text-jarvis-muted hover:text-jarvis-cyan border border-transparent"
              }`}
            >
              <Icon size={16} className="shrink-0" />
              <span className="hidden lg:block text-xs font-bold font-hud tracking-wider uppercase">
                {label}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Quick Action Overlays */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden p-2 lg:p-3 scrollbar-thin">
        <p className="hidden lg:block text-[9px] text-jarvis-muted uppercase tracking-widest font-hud font-bold mb-2 px-2">
          QUICK ACTIONS
        </p>
        <div className="space-y-1">
          {quickActions.map((action, index) => (
            <motion.button
              key={action.label}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.03 + 0.1 }}
              whileHover={{ x: 2 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => handleActionClick(action.action)}
              className="w-full flex items-center justify-center lg:justify-start gap-2.5 p-1.5 rounded-lg bg-jarvis-panel/20 hover:bg-jarvis-panel/50 border border-transparent hover:border-jarvis-cyan/20 transition-all duration-200 group cursor-pointer"
            >
              <div
                className={`w-7 h-7 rounded-lg bg-gradient-to-br ${action.color} flex items-center justify-center shadow-lg group-hover:shadow-jarvis-cyan/20 shrink-0`}
              >
                <action.icon className="w-3.5 h-3.5 text-white" />
              </div>
              <span className="hidden lg:block text-[11px] font-bold font-hud tracking-wide text-foreground/80 group-hover:text-jarvis-cyan truncate uppercase">
                {action.label}
              </span>
            </motion.button>
          ))}
        </div>
      </div>

      {/* Bottom Telemetry & Controls */}
      <div className="p-3 border-t border-jarvis-border/30 shrink-0 flex flex-col items-center gap-3">
        {/* Mic Toggles Grid */}
        <div className="flex gap-2 w-full justify-center">
          <button
            type="button"
            title={wakeWordActive ? "Disable wake word" : "Enable wake word (Hey Jarvis)"}
            onClick={onToggleWake}
            className={`p-2.5 rounded-lg border cursor-pointer transition-all ${
              wakeWordActive 
                ? "text-jarvis-cyan border-jarvis-cyan/40 bg-jarvis-cyan/10 shadow-glow" 
                : "text-jarvis-muted border-jarvis-border hover:text-jarvis-cyan"
            }`}
          >
            {wakeWordActive ? <Mic size={16} /> : <MicOff size={16} />}
          </button>
          
          <button
            type="button"
            title={listening ? "Click to stop listening" : "Click to speak"}
            onClick={onToggleMic}
            className={`p-2.5 rounded-lg border transition-all cursor-pointer ${
              listening
                ? "text-red-400 border-red-500/50 bg-red-500/10 animate-pulse scale-105"
                : "text-jarvis-muted border-jarvis-border hover:text-jarvis-cyan hover:border-jarvis-cyan/40"
            }`}
          >
            <Mic size={16} />
          </button>
        </div>

        {/* Live Diagnostics Metrics */}
        <div className="w-full flex flex-col items-center gap-1 py-1 px-2 rounded-lg bg-jarvis-bg/40 border border-jarvis-border/20">
          <div className="flex items-center gap-1.5 justify-center" title={apiConnected ? "Core link online" : "Core link offline"}>
            {apiConnected ? (
              <>
                <Wifi size={12} className="text-emerald-400 animate-pulse" />
                <span className="text-[9px] text-emerald-400 font-hud font-bold tracking-wider">MAINFRAME LINK</span>
              </>
            ) : (
              <>
                <WifiOff size={12} className="text-red-400" />
                <span className="text-[9px] text-red-400 font-hud font-bold tracking-wider">LINK OFFLINE</span>
              </>
            )}
          </div>
          
          <div className="text-[8px] text-jarvis-muted text-center font-mono leading-relaxed mt-0.5 select-none">
            {offline ? "OFFLINE MODE" : ollamaOnline || openaiOnline ? "AI STATUS: OK" : "AI UNLINKED"}
            <div className="flex gap-2 justify-center mt-0.5">
              <span>CPU: {cpuPercent.toFixed(0)}%</span>
              <span>RAM: {memoryPercent.toFixed(0)}%</span>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
