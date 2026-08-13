import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Cpu,
  MemoryStick,
  Wifi,
  Cloud,
  Battery as BatteryIcon,
  ShieldCheck,
  Thermometer,
  Activity,
  HardDrive,
  Power,
} from "lucide-react";

interface StatCardProps {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: string | number;
  unit: string;
  percentage?: number;
  color: string;
  delay?: number;
}

function CircularProgress({
  percentage,
  color,
  size = 40,
}: {
  percentage: number;
  color: string;
  size?: number;
}) {
  const radius = (size - 4) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (percentage / 100) * circumference;

  return (
    <svg width={size} height={size} className="transform -rotate-90">
      <circle
        cx={size / 2}
        cy={size / 2}
        r={radius}
        fill="none"
        stroke="rgba(34, 211, 238, 0.05)"
        strokeWidth="3"
      />
      <motion.circle
        cx={size / 2}
        cy={size / 2}
        r={radius}
        fill="none"
        stroke={`url(#${color.replace(/[^a-zA-Z0-9]/g, "")}Gradient)`}
        strokeWidth="3"
        strokeLinecap="round"
        initial={{ strokeDashoffset: circumference }}
        animate={{ strokeDashoffset: offset }}
        transition={{ duration: 0.5, ease: "easeOut" }}
        style={{
          strokeDasharray: circumference,
        }}
      />
      <defs>
        <linearGradient
          id={`${color.replace(/[^a-zA-Z0-9]/g, "")}Gradient`}
          x1="0%"
          y1="0%"
          x2="100%"
          y2="0%"
        >
          <stop offset="0%" stopColor="oklch(0.75 0.18 195)" />
          <stop offset="100%" stopColor="oklch(0.65 0.2 280)" />
        </linearGradient>
      </defs>
    </svg>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  unit,
  percentage,
  color,
  delay = 0,
}: StatCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay, duration: 0.4 }}
      className="glass-panel neon-border rounded-xl p-3 relative overflow-hidden group"
    >
      <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/10 to-accent/10" />
      </div>

      <div className="flex items-center justify-between relative z-10">
        <div className="flex items-center gap-2">
          <div
            className={`w-8 h-8 rounded-lg ${color} flex items-center justify-center shrink-0`}
          >
            <Icon className="w-4 h-4 text-white" />
          </div>
          <div>
            <span className="text-[10px] text-muted-foreground uppercase tracking-wider block font-hud">
              {label}
            </span>
            <div className="flex items-baseline gap-0.5">
              <span className="text-base font-bold text-foreground">
                {value}
              </span>
              <span className="text-[9px] text-muted-foreground">{unit}</span>
            </div>
          </div>
        </div>
        {percentage !== undefined && (
          <CircularProgress percentage={percentage} color={label} />
        )}
      </div>

      {percentage !== undefined && (
        <div className="mt-2 relative z-10">
          <div className="h-1 rounded-full bg-secondary/50 overflow-hidden">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${percentage}%` }}
              transition={{ delay: delay + 0.2, duration: 0.8, ease: "easeOut" }}
              className={`h-full rounded-full ${color}`}
            />
          </div>
        </div>
      )}
    </motion.div>
  );
}

function WeatherWidget() {
  const [weather, setWeather] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("https://wttr.in/?format=j1")
      .then((res) => res.json())
      .then((data) => {
        const current = data.current_condition[0];
        const area = data.nearest_area[0];
        setWeather({
          temp: current.temp_F,
          tempC: current.temp_C,
          desc: current.weatherDesc[0].value,
          humidity: current.humidity,
          wind: current.windspeedKmph,
          city: `${area.areaName[0].value.toUpperCase()}, ${area.region[0].value.toUpperCase()}`,
        });
        setLoading(false);
      })
      .catch(() => {
        // Fallback default mockup weather
        setWeather({
          temp: 74,
          tempC: 23,
          desc: "Operational Skies",
          humidity: 50,
          wind: 10,
          city: "MAIN RESIDENCE",
        });
        setLoading(false);
      });
  }, []);

  if (loading || !weather) return null;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.4 }}
      className="glass-panel neon-border rounded-xl p-3 relative overflow-hidden"
    >
      <div className="flex items-center justify-between mb-2 relative z-10">
        <div className="flex items-center gap-1.5">
          <Cloud className="w-4 h-4 text-primary" />
          <span className="text-[10px] text-muted-foreground uppercase tracking-wider font-hud">
            Atmosphere
          </span>
        </div>
        <span className="text-[9px] text-muted-foreground font-mono truncate max-w-[120px]">
          {weather.city}
        </span>
      </div>
      <div className="flex items-center justify-between relative z-10">
        <div>
          <div className="text-2xl font-bold text-foreground neon-text font-hud">
            {weather.temp}°F
          </div>
          <div className="text-[10px] text-muted-foreground">{weather.desc}</div>
        </div>
        <div className="text-right text-[10px] font-mono">
          <div className="text-primary">{weather.tempC}°C</div>
          <div className="text-accent">{weather.humidity}% Humid</div>
          <div className="text-muted-foreground">{weather.wind} km/h W</div>
        </div>
      </div>
    </motion.div>
  );
}

function DiskWidget({ diskAll }: { diskAll: any[] }) {
  if (!diskAll || diskAll.length === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.45 }}
      className="glass-panel neon-border rounded-xl p-3.5 flex flex-col gap-2"
    >
      <div className="flex items-center gap-1.5 border-b border-border/20 pb-1.5">
        <HardDrive className="w-3.5 h-3.5 text-primary" />
        <span className="text-[10px] font-bold text-foreground uppercase tracking-wider font-hud">
          Storage Sectors
        </span>
      </div>

      <div className="flex flex-col gap-2">
        {diskAll.map((disk, idx) => (
          <div key={idx} className="flex flex-col gap-1 text-[10px]">
            <div className="flex justify-between font-mono">
              <span className="text-foreground">{disk.mountpoint} Sector</span>
              <span className="text-muted-foreground">
                {disk.free_gb} GB / {disk.total_gb} GB free
              </span>
            </div>
            <div className="h-1.5 w-full bg-secondary/50 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-primary to-accent transition-all"
                style={{ width: `${disk.percent}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  );
}

function ProcessList({
  processes,
  onKill,
}: {
  processes: any[];
  onKill?: (pid: number) => void;
}) {
  if (!processes || processes.length === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.5 }}
      className="glass-panel neon-border rounded-xl p-3.5 flex flex-col gap-2"
    >
      <div className="flex items-center justify-between border-b border-border/20 pb-1.5">
        <div className="flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-primary" />
          <span className="text-[10px] font-bold text-foreground uppercase tracking-wider font-hud">
            Core Mainframe Processes
          </span>
        </div>
        <span className="text-[8px] text-muted-foreground font-mono">CPU</span>
      </div>

      <div className="flex flex-col gap-1.5">
        {processes.map((proc) => (
          <div
            key={proc.pid}
            className="flex items-center justify-between text-[11px] py-1 border-b border-border/10 last:border-0 hover:bg-secondary/40 rounded px-1.5 transition-colors group"
          >
            <div className="flex-1 min-w-0 pr-1.5">
              <p className="font-semibold text-foreground truncate">
                {proc.name}
              </p>
              <span className="text-[8px] text-muted-foreground/60 font-mono">
                PID: {proc.pid}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-primary font-bold">
                {proc.cpu}%
              </span>
              {onKill && (
                <button
                  onClick={() => onKill(proc.pid)}
                  className="p-1 opacity-0 group-hover:opacity-100 hover:bg-destructive/10 hover:text-destructive rounded text-muted-foreground/60 transition-all cursor-pointer"
                  title="Terminate Process"
                >
                  <Power className="w-3 h-3 text-red-400" />
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  );
}

function NetworkWidget({ network }: { network: any }) {
  if (!network) return null;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.35 }}
      className="glass-panel neon-border rounded-xl p-3.5 flex flex-col gap-2"
    >
      <div className="flex items-center gap-1.5 border-b border-border/20 pb-1.5">
        <Wifi className="w-3.5 h-3.5 text-primary" />
        <span className="text-[10px] font-bold text-foreground uppercase tracking-wider font-hud">
          Network Bandwidth Streams
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2 text-[10px]">
        <div className="flex flex-col gap-0.5 p-1.5 rounded-lg bg-secondary border border-border/20">
          <span className="text-[8px] text-muted-foreground uppercase font-bold">
            Upload
          </span>
          <span className="font-bold text-foreground font-mono">
            {network.upload_mb_s} MB/s
          </span>
          <span className="text-[7px] text-muted-foreground/60 font-mono">
            Sent: {network.total_sent_gb} GB
          </span>
        </div>
        <div className="flex flex-col gap-0.5 p-1.5 rounded-lg bg-secondary border border-border/20">
          <span className="text-[8px] text-muted-foreground uppercase font-bold">
            Download
          </span>
          <span className="font-bold text-primary font-mono">
            {network.download_mb_s} MB/s
          </span>
          <span className="text-[7px] text-muted-foreground/60 font-mono">
            Recv: {network.total_recv_gb} GB
          </span>
        </div>
      </div>
    </motion.div>
  );
}

interface RightPanelProps {
  stats?: {
    cpu_percent?: number;
    cpu_temp?: number;
    memory_percent?: number;
    memory_used_gb?: number;
    memory_total_gb?: number;
    disk_percent?: number;
    disk_free_gb?: number;
    disk_all?: any[];
    network?: {
      upload_mb_s: number;
      download_mb_s: number;
      total_sent_gb: number;
      total_recv_gb: number;
    };
    battery?: { percent: number; plugged: boolean; time_left_min: number } | null;
    processes?: any[];
  } | null;
  onKillProcess?: (pid: number) => void;
}

export function RightPanel({ stats, onKillProcess }: RightPanelProps) {
  // Use fallbacks for stats parameters if websocket hasn't updated yet
  const cpuPercent = stats?.cpu_percent ?? 0;
  const cpuTemp = stats?.cpu_temp ?? 41;
  const ramPercent = stats?.memory_percent ?? 0;
  const ramUsed = stats?.memory_used_gb ?? 0;
  const ramTotal = stats?.memory_total_gb ?? 0;
  const diskAll = stats?.disk_all ?? [];
  const network = stats?.network ?? null;
  const battery = stats?.battery ?? null;
  const processes = stats?.processes ?? [];

  return (
    <motion.aside
      initial={{ x: 100, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      transition={{ duration: 0.5, ease: "easeOut" }}
      className="w-64 lg:w-72 h-full glass-panel neon-border flex flex-col overflow-hidden relative shrink-0 z-10"
    >
      {/* Visual Accent Corner */}
      <div className="absolute top-0 right-0 w-16 h-16 pointer-events-none opacity-40">
        <svg viewBox="0 0 80 80" className="w-full h-full">
          <motion.path
            d="M 80 0 L 80 30 Q 80 40 70 40 L 40 40"
            fill="none"
            stroke="oklch(0.75 0.18 195)"
            strokeWidth="1.5"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 1 }}
          />
        </svg>
      </div>

      {/* Diagnostics Header */}
      <div className="p-4 border-b border-border/30 relative shrink-0 select-none">
        <div className="flex items-center gap-2">
          <motion.div
            className="w-2 h-2 rounded-full bg-chart-5"
            animate={{ opacity: [1, 0.4, 1] }}
            transition={{ duration: 2, repeat: Infinity }}
          />
          <h2 className="text-xs font-bold text-foreground uppercase tracking-widest font-hud">
            System Diagnostics
          </h2>
        </div>
        <p className="text-[8px] text-muted-foreground mt-0.5 font-hud font-bold tracking-widest">
          MAINFRAME TELEMETRY DIRECT
        </p>
      </div>

      {/* Main Stats Scrollable Pane */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3.5 scrollbar-thin">
        {/* Basic Hardware Grid */}
        <div className="grid grid-cols-2 gap-2">
          <StatCard
            icon={Cpu}
            label="CPU Usage"
            value={cpuPercent}
            unit="%"
            percentage={cpuPercent}
            color="bg-gradient-to-br from-primary to-accent"
            delay={0.05}
          />
          <StatCard
            icon={MemoryStick}
            label="RAM Memory"
            value={`${ramUsed} / ${ramTotal}`}
            unit="GB"
            percentage={ramPercent}
            color="bg-gradient-to-br from-accent to-neon-purple"
            delay={0.1}
          />
        </div>

        {/* Temperature & Battery Grid */}
        <div className="grid grid-cols-2 gap-2">
          <StatCard
            icon={Thermometer}
            label="CPU Temp"
            value={cpuTemp}
            unit="°C"
            percentage={Math.min(100, Math.max(0, (cpuTemp / 85) * 100))}
            color="bg-gradient-to-br from-red-500 to-accent"
            delay={0.15}
          />
          <StatCard
            icon={BatteryIcon}
            label="Power cells"
            value={battery ? battery.percent : 100}
            unit="%"
            percentage={battery ? battery.percent : 100}
            color="bg-gradient-to-br from-chart-5 to-primary"
            delay={0.2}
          />
        </div>

        {/* Network bandwidth stream details */}
        {network && <NetworkWidget network={network} />}

        {/* Atmospheric Skies conditions */}
        <WeatherWidget />

        {/* Storage volumes */}
        {diskAll.length > 0 && <DiskWidget diskAll={diskAll} />}

        {/* Mainframe CPU intensive processes */}
        {processes.length > 0 && (
          <ProcessList processes={processes} onKill={onKillProcess} />
        )}

        {/* Mainframe Status Secure Overwatch Indicator */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.55 }}
          className="glass-panel neon-border rounded-xl p-3.5 relative overflow-hidden"
        >
          <div className="flex items-center gap-3 relative z-10">
            <div className="relative">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-chart-5 to-primary flex items-center justify-center">
                <ShieldCheck className="w-5 h-5 text-white" />
              </div>
              <motion.div
                className="absolute inset-0 rounded-xl border border-chart-5"
                animate={{ scale: [1, 1.25, 1], opacity: [1, 0, 1] }}
                transition={{ duration: 2.2, repeat: Infinity }}
              />
            </div>
            <div className="flex-1">
              <div className="text-xs font-bold text-foreground font-hud tracking-wide">
                Mainframe Secure
              </div>
              <div className="text-[8px] text-muted-foreground font-mono tracking-wider mt-0.5">
                OVERWATCH MONITOR ONLINE
              </div>
            </div>
            <motion.div
              className="w-2.5 h-2.5 rounded-full bg-chart-5"
              animate={{
                boxShadow: [
                  "0 0 0 0 oklch(0.8 0.12 160 / 0.5)",
                  "0 0 0 6px oklch(0.8 0.12 160 / 0)",
                ],
              }}
              transition={{ duration: 1.5, repeat: Infinity }}
            />
          </div>
        </motion.div>
      </div>
    </motion.aside>
  );
}
