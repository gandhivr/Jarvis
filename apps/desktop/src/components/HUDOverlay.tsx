import { useEffect, useState } from "react";
import { motion } from "framer-motion";

// Scanning line animation
function ScanLine() {
  return (
    <motion.div
      className="absolute left-0 right-0 h-[1px] pointer-events-none"
      style={{
        background: "linear-gradient(90deg, transparent, rgba(34, 211, 238, 0.15), rgba(34, 211, 238, 0.45), rgba(34, 211, 238, 0.15), transparent)",
        boxShadow: "0 0 15px rgba(34, 211, 238, 0.35)",
      }}
      initial={{ top: "0%" }}
      animate={{ top: ["0%", "100%", "0%"] }}
      transition={{
        duration: 8,
        repeat: Infinity,
        ease: "linear",
      }}
    />
  );
}

// Grid overlay - very subtle
function GridOverlay() {
  return (
    <div
      className="absolute inset-0 pointer-events-none opacity-[0.03]"
      style={{
        backgroundImage: `
          linear-gradient(rgba(34, 211, 238, 0.4) 1px, transparent 1px),
          linear-gradient(90deg, rgba(34, 211, 238, 0.4) 1px, transparent 1px)
        `,
        backgroundSize: "60px 60px",
      }}
    />
  );
}

// Corner brackets - only top-right and bottom-right
function CornerBrackets() {
  return (
    <>
      {/* Top-left */}
      <div className="absolute top-4 left-4 w-16 h-16 pointer-events-none opacity-40">
        <svg viewBox="0 0 100 100" className="w-full h-full">
          <motion.path
            d="M 0 30 L 0 5 Q 0 0 5 0 L 30 0"
            fill="none"
            stroke="#22d3ee"
            strokeWidth="2"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 1, delay: 0.2 }}
          />
        </svg>
      </div>
      {/* Top-right */}
      <div className="absolute top-4 right-4 w-16 h-16 pointer-events-none opacity-40">
        <svg viewBox="0 0 100 100" className="w-full h-full">
          <motion.path
            d="M 100 30 L 100 5 Q 100 0 95 0 L 70 0"
            fill="none"
            stroke="#22d3ee"
            strokeWidth="2"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 1, delay: 0.3 }}
          />
        </svg>
      </div>
      {/* Bottom-left */}
      <div className="absolute bottom-4 left-4 w-16 h-16 pointer-events-none opacity-40">
        <svg viewBox="0 0 100 100" className="w-full h-full">
          <motion.path
            d="M 0 70 L 0 95 Q 0 100 5 100 L 30 100"
            fill="none"
            stroke="#22d3ee"
            strokeWidth="2"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 1, delay: 0.4 }}
          />
        </svg>
      </div>
      {/* Bottom-right */}
      <div className="absolute bottom-4 right-4 w-16 h-16 pointer-events-none opacity-40">
        <svg viewBox="0 0 100 100" className="w-full h-full">
          <motion.path
            d="M 100 70 L 100 95 Q 100 100 95 100 L 70 100"
            fill="none"
            stroke="#22d3ee"
            strokeWidth="2"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: 1, delay: 0.5 }}
          />
        </svg>
      </div>
    </>
  );
}

// Targeting reticle - centered behind the orb
function TargetingReticle() {
  return (
    <motion.div
      className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[450px] h-[450px] pointer-events-none"
      initial={{ opacity: 0, scale: 0.8 }}
      animate={{ opacity: [0, 0.12, 0.08], scale: 1 }}
      transition={{ delay: 0.5, duration: 1.5, ease: "easeOut" }}
    >
      <svg viewBox="0 0 400 400" className="w-full h-full">
        {/* Outer dotted circle spinning clockwise */}
        <motion.circle
          cx="200"
          cy="200"
          r="190"
          fill="none"
          stroke="#22d3ee"
          strokeWidth="0.5"
          strokeDasharray="4 12"
          animate={{ rotate: 360 }}
          transition={{ duration: 80, repeat: Infinity, ease: "linear" }}
          style={{ transformOrigin: "center" }}
        />
        {/* Secondary ring with tech ticks spinning counter-clockwise */}
        <motion.circle
          cx="200"
          cy="200"
          r="170"
          fill="none"
          stroke="rgba(34, 211, 238, 0.3)"
          strokeWidth="0.75"
          strokeDasharray="20 40 10 30"
          animate={{ rotate: -360 }}
          transition={{ duration: 50, repeat: Infinity, ease: "linear" }}
          style={{ transformOrigin: "center" }}
        />
        {/* Middle solid reference circle */}
        <circle
          cx="200"
          cy="200"
          r="140"
          fill="none"
          stroke="rgba(34, 211, 238, 0.15)"
          strokeWidth="0.5"
        />
        {/* Tech crosshairs */}
        <line x1="200" y1="20" x2="200" y2="50" stroke="rgba(34, 211, 238, 0.3)" strokeWidth="0.75" />
        <line x1="200" y1="350" x2="200" y2="380" stroke="rgba(34, 211, 238, 0.3)" strokeWidth="0.75" />
        <line x1="20" y1="200" x2="50" y2="200" stroke="rgba(34, 211, 238, 0.3)" strokeWidth="0.75" />
        <line x1="350" y1="200" x2="380" y2="200" stroke="rgba(34, 211, 238, 0.3)" strokeWidth="0.75" />
        
        {/* Dynamic target tracking corners */}
        <motion.g
          animate={{ scale: [1, 1.03, 1] }}
          transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
          style={{ transformOrigin: "center" }}
        >
          {/* Diagnostic ticks */}
          <path d="M 120 120 L 130 120 M 120 120 L 120 130" stroke="#22d3ee" strokeWidth="1" opacity="0.5" />
          <path d="M 280 120 L 270 120 M 280 120 L 280 130" stroke="#22d3ee" strokeWidth="1" opacity="0.5" />
          <path d="M 120 280 L 130 280 M 120 280 L 120 270" stroke="#22d3ee" strokeWidth="1" opacity="0.5" />
          <path d="M 280 280 L 270 280 M 280 280 L 280 270" stroke="#22d3ee" strokeWidth="1" opacity="0.5" />
        </motion.g>
      </svg>
    </motion.div>
  );
}

// Time display - positioned far right, below navbar
function TimeDisplay() {
  const [time, setTime] = useState<string | null>(null);

  useEffect(() => {
    setTime(new Date().toLocaleTimeString("en-US", { hour12: false }));
    const interval = setInterval(() => {
      setTime(new Date().toLocaleTimeString("en-US", { hour12: false }));
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  if (!time) return null;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ delay: 1.5 }}
      className="absolute top-20 right-6 text-right pointer-events-none hidden xl:block z-0"
    >
      <div className="text-xs font-mono text-jarvis-cyan/60 tracking-widest font-bold">
        {time}
      </div>
      <div className="text-[9px] font-mono text-jarvis-muted/50 tracking-wider">
        LAT 37.7749° N
      </div>
      <div className="text-[9px] font-mono text-jarvis-muted/50 tracking-wider">
        LNG 122.4194° W
      </div>
    </motion.div>
  );
}

export function HUDOverlay() {
  return (
    <div className="absolute inset-0 pointer-events-none overflow-hidden z-0">
      <GridOverlay />
      <ScanLine />
      <CornerBrackets />
      <TargetingReticle />
      <TimeDisplay />
    </div>
  );
}
