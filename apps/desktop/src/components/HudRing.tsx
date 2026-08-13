import { motion } from "framer-motion";

interface HudRingProps {
  active?: boolean;
  listening?: boolean;
  size?: number;
}

export function HudRing({ active, listening, size = 200 }: HudRingProps) {
  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <motion.div
        className="absolute inset-0 rounded-full border-2 border-jarvis-cyan/30"
        animate={{
          scale: listening ? [1, 1.08, 1] : 1,
          opacity: active ? [0.5, 1, 0.5] : 0.4,
        }}
        transition={{ duration: listening ? 1 : 3, repeat: Infinity }}
      />
      <motion.div
        className="absolute inset-4 rounded-full border border-jarvis-cyan/20"
        animate={{ rotate: 360 }}
        transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
      />
      <motion.div
        className="absolute inset-8 rounded-full border border-dashed border-jarvis-accent/30"
        animate={{ rotate: -360 }}
        transition={{ duration: 30, repeat: Infinity, ease: "linear" }}
      />
      <div
        className={`absolute inset-12 rounded-full bg-gradient-to-br from-jarvis-cyan/20 to-transparent ${
          listening ? "shadow-glow-lg" : ""
        }`}
      />
      <div className="absolute w-3 h-3 rounded-full bg-jarvis-cyan shadow-glow top-0 left-1/2 -translate-x-1/2" />
    </div>
  );
}
