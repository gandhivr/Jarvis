import { useEffect, useState } from "react";
import { api } from "../lib/api";

export function SystemPanel() {
  const [metrics, setMetrics] = useState<Record<string, number> | null>(null);

  useEffect(() => {
    const load = () => api.metrics().then(setMetrics).catch(() => setMetrics(null));
    load();
    const id = setInterval(load, 3000);
    return () => clearInterval(id);
  }, []);

  if (!metrics) {
    return <div className="text-jarvis-muted text-center p-8">Connecting to system monitor...</div>;
  }

  const bars = [
    { label: "CPU", value: metrics.cpu_percent, color: "bg-jarvis-cyan" },
    { label: "Memory", value: metrics.memory_percent, color: "bg-jarvis-accent" },
  ];

  return (
    <div className="hud-panel p-6 max-w-lg mx-auto space-y-6">
      <h2 className="font-hud text-jarvis-cyan text-lg tracking-wider">SYSTEM DIAGNOSTICS</h2>
      {bars.map(({ label, value, color }) => (
        <div key={label}>
          <div className="flex justify-between text-sm mb-1">
            <span>{label}</span>
            <span className="text-jarvis-cyan">{value?.toFixed(1)}%</span>
          </div>
          <div className="h-2 bg-jarvis-bg rounded-full overflow-hidden">
            <div className={`h-full ${color} transition-all duration-500`} style={{ width: `${value}%` }} />
          </div>
        </div>
      ))}
      <p className="text-sm text-jarvis-muted">
        RAM: {metrics.memory_used_gb} / {metrics.memory_total_gb} GB
      </p>
    </div>
  );
}
