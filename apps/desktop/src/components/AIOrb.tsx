import { useRef, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

interface AIOrbProps {
  status: "idle" | "listening" | "thinking" | "speaking";
}

interface AIStatusProps {
  status: "idle" | "listening" | "thinking" | "speaking";
}

function Particles({ status }: { status: "idle" | "listening" | "thinking" | "speaking" }) {
  const [particles, setParticles] = useState<
    Array<{
      id: number;
      angle: number;
      radius: number;
      size: number;
      duration: number;
      delay: number;
    }>
  >([]);

  useEffect(() => {
    setParticles(
      Array.from({ length: 30 }, (_, i) => ({
        id: i,
        angle: (i / 30) * Math.PI * 2 + Math.random() * 0.5,
        radius: Math.random() * 85 + 45,
        size: Math.random() * 2.8 + 1,
        duration: Math.random() * 2.5 + 1.5,
        delay: Math.random() * 0.8,
      }))
    );
  }, []);

  const getParticleAnimation = (p: typeof particles[0]) => {
    const cos = Math.cos(p.angle);
    const sin = Math.sin(p.angle);

    if (status === "idle") {
      return {
        x: [cos * p.radius, cos * (p.radius + 12), cos * p.radius],
        y: [sin * p.radius, sin * (p.radius + 12), sin * p.radius],
        scale: [1, 1.3, 1],
        opacity: [0.3, 0.7, 0.3],
      };
    }
    if (status === "listening") {
      // Rapid orbiting & vibrating
      return {
        x: [
          cos * p.radius,
          Math.cos(p.angle + 0.6) * (p.radius + 15),
          Math.cos(p.angle + 1.2) * p.radius,
          cos * p.radius,
        ],
        y: [
          sin * p.radius,
          Math.sin(p.angle + 0.6) * (p.radius + 15),
          Math.sin(p.angle + 1.2) * p.radius,
          sin * p.radius,
        ],
        scale: [1, 1.7, 1],
        opacity: [0.7, 1, 0.7],
      };
    }
    if (status === "thinking") {
      // Pulling inward
      return {
        x: [cos * p.radius, cos * 10, cos * p.radius],
        y: [sin * p.radius, sin * 10, sin * p.radius],
        scale: [1.3, 0.5, 1.3],
        opacity: [0.8, 0.25, 0.8],
      };
    }
    // speaking: Pulsing outward bursts
    return {
      x: [cos * 15, cos * (p.radius + 35), cos * 15],
      y: [sin * 15, sin * (p.radius + 35), sin * 15],
      scale: [0.6, 1.9, 0.6],
      opacity: [0.2, 0.95, 0.2],
    };
  };

  return (
    <div className="absolute inset-0 pointer-events-none">
      {particles.map((p) => {
        const anim = getParticleAnimation(p);
        return (
          <motion.div
            key={p.id}
            className="absolute left-1/2 top-1/2 rounded-full"
            style={{
              width: p.size,
              height: p.size,
              background: status === "thinking"
                ? `radial-gradient(circle, oklch(0.65 0.2 280) 0%, oklch(0.5 0.25 320) 100%)`
                : `radial-gradient(circle, oklch(0.75 0.18 195) 0%, oklch(0.65 0.2 280) 100%)`,
              boxShadow: `0 0 ${p.size * 2}px ${status === "thinking" ? "oklch(0.65 0.2 280 / 0.8)" : "oklch(0.75 0.18 195 / 0.8)"}`,
            }}
            animate={anim}
            transition={{
              duration: status === "listening" ? p.duration * 0.5 : status === "thinking" ? p.duration * 0.75 : p.duration,
              delay: p.delay,
              repeat: Infinity,
              ease: "easeInOut",
            }}
          />
        );
      })}
    </div>
  );
}

function HolographicRings({ status }: AIOrbProps) {
  const outerVariants = {
    idle: { scale: 1, opacity: 0.3, transition: { duration: 0.8 } },
    listening: { scale: 1.08, opacity: 0.6, transition: { duration: 0.5 } },
    thinking: { scale: 1.02, opacity: 0.4, transition: { duration: 0.6 } },
    speaking: { scale: 1.12, opacity: 0.7, transition: { duration: 0.4 } },
  };

  const innerVariants = {
    idle: { scale: 1, opacity: 0.4 },
    listening: { scale: 1.06, opacity: 0.7 },
    thinking: { scale: 0.98, opacity: 0.5 },
    speaking: { scale: 1.1, opacity: 0.8 },
  };

  // Dynamically change rotation speed depending on status
  const getRotationDuration = () => {
    if (status === "listening") return 12;
    if (status === "thinking") return 8;
    if (status === "speaking") return 15;
    return 30;
  };

  return (
    <>
      {/* Hexagonal outer frame */}
      <svg
        className="absolute inset-[-40px] w-[calc(100%+80px)] h-[calc(100%+80px)] pointer-events-none"
        viewBox="0 0 400 400"
      >
        <defs>
          <linearGradient id="hexGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="oklch(0.75 0.18 195)" />
            <stop offset="50%" stopColor="oklch(0.65 0.2 280)" />
            <stop offset="100%" stopColor="oklch(0.6 0.22 290)" />
          </linearGradient>
          <linearGradient id="hexGradientThink" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="oklch(0.65 0.2 280)" />
            <stop offset="50%" stopColor="oklch(0.55 0.22 300)" />
            <stop offset="100%" stopColor="oklch(0.45 0.25 330)" />
          </linearGradient>
        </defs>
        {/* Rotating hexagon */}
        <motion.polygon
          points="200,20 340,100 340,300 200,380 60,300 60,100"
          fill="none"
          stroke={status === "thinking" ? "url(#hexGradientThink)" : "url(#hexGradient)"}
          strokeWidth="1"
          strokeDasharray={status === "listening" ? "40 10" : "20 10"}
          variants={outerVariants}
          animate={status}
          style={{ transformOrigin: "center" }}
        />
        {/* Animated rotatory motion */}
        <motion.g
          animate={{ rotate: 360 }}
          transition={{ duration: getRotationDuration(), repeat: Infinity, ease: "linear" }}
          style={{ transformOrigin: "center" }}
        >
          <polygon
            points="200,20 340,100 340,300 200,380 60,300 60,100"
            fill="none"
            stroke={status === "thinking" ? "oklch(0.65 0.2 280 / 0.2)" : "oklch(0.75 0.18 195 / 0.2)"}
            strokeWidth="1.5"
          />
        </motion.g>
        {/* Counter-rotating hexagon */}
        <motion.g
          animate={{ rotate: -360 }}
          transition={{ duration: getRotationDuration() * 0.8, repeat: Infinity, ease: "linear" }}
          style={{ transformOrigin: "center" }}
        >
          <motion.polygon
            points="200,40 320,110 320,290 200,360 80,290 80,110"
            fill="none"
            stroke={status === "thinking" ? "oklch(0.55 0.22 300 / 0.4)" : "oklch(0.65 0.2 280 / 0.4)"}
            strokeWidth="1"
            variants={innerVariants}
            animate={status}
          />
        </motion.g>
      </svg>

      {/* Outer ring with tick marks */}
      <motion.div
        className="absolute inset-[-30px] rounded-full border"
        style={{ borderColor: "oklch(0.75 0.18 195 / 0.3)" }}
        variants={outerVariants}
        animate={status}
        transition={{ duration: 0.5 }}
      >
        <svg className="absolute inset-0 w-full h-full" viewBox="0 0 100 100">
          {Array.from({ length: 60 }).map((_, i) => (
            <motion.line
              key={i}
              x1="50"
              y1="2"
              x2="50"
              y2={i % 5 === 0 ? "6" : "4"}
              stroke={status === "thinking" ? "oklch(0.65 0.2 280)" : "oklch(0.75 0.18 195)"}
              strokeWidth={i % 5 === 0 ? "0.5" : "0.3"}
              opacity={i % 5 === 0 ? 0.8 : 0.4}
              transform={`rotate(${i * 6} 50 50)`}
              initial={{ opacity: 0 }}
              animate={{ opacity: i % 5 === 0 ? 0.8 : 0.4 }}
              transition={{ delay: i * 0.01 }}
            />
          ))}
        </svg>
      </motion.div>

      {/* Middle ring with dashes */}
      <motion.div
        className="absolute inset-[-15px] rounded-full"
        style={{
          border: status === "thinking" ? "2px dashed oklch(0.55 0.22 300 / 0.4)" : "2px dashed oklch(0.65 0.2 280 / 0.4)",
        }}
        animate={{
          rotate: status === "thinking" ? [360, 0] : [0, 360],
        }}
        transition={{
          duration: 20,
          repeat: Infinity,
          ease: "linear",
        }}
      />

      {/* Inner glowing ring */}
      <motion.div
        className="absolute inset-[-6px] rounded-full"
        style={{
          border: status === "thinking" ? "1px solid oklch(0.65 0.2 280 / 0.6)" : "1px solid oklch(0.75 0.18 195 / 0.6)",
          boxShadow: status === "thinking"
            ? "0 0 12px oklch(0.65 0.2 280 / 0.4), inset 0 0 12px oklch(0.65 0.2 280 / 0.2)"
            : "0 0 12px oklch(0.75 0.18 195 / 0.4), inset 0 0 12px oklch(0.75 0.18 195 / 0.2)",
        }}
        animate={{
          scale: status === "listening" ? [1, 1.03, 1] : 1,
        }}
        transition={{
          duration: 1,
          repeat: Infinity,
        }}
      />

      {/* Data orbiting dots */}
      {[0, 90, 180, 270].map((angle, i) => (
        <motion.div
          key={i}
          className="absolute left-1/2 top-1/2 w-2 h-2"
          style={{
            marginLeft: "-4px",
            marginTop: "-4px",
          }}
          animate={{
            rotate: status === "thinking" ? [angle + 360, angle] : [angle, angle + 360],
          }}
          transition={{
            duration: 8 + i * 2,
            repeat: Infinity,
            ease: "linear",
          }}
        >
          <motion.div
            className="absolute rounded-full"
            style={{
              width: "4px",
              height: "4px",
              top: "-42px",
              left: "0",
              background: i % 2 === 0 ? "oklch(0.75 0.18 195)" : "oklch(0.65 0.2 280)",
              boxShadow: `0 0 8px ${
                i % 2 === 0 ? "oklch(0.75 0.18 195)" : "oklch(0.65 0.2 280)"
              }`,
            }}
            animate={{
              opacity: [0.5, 1, 0.5],
              scale: [0.8, 1.2, 0.8],
            }}
            transition={{
              duration: 2,
              repeat: Infinity,
              delay: i * 0.5,
            }}
          />
        </motion.div>
      ))}
    </>
  );
}

function WaveformVisualizer({ status }: AIStatusProps) {
  const bars = 24;
  const [heights, setHeights] = useState<number[]>(Array(bars).fill(10));

  useEffect(() => {
    if (status === "idle") {
      setHeights(Array(bars).fill(10));
      return;
    }

    const interval = setInterval(() => {
      setHeights(
        Array(bars)
          .fill(0)
          .map((_, i) => {
            const centerOffset = Math.abs(i - bars / 2) / (bars / 2);
            const baseHeight = 10;
            if (status === "listening")
              return baseHeight + (1 - centerOffset) * Math.random() * 32;
            if (status === "thinking")
              return baseHeight + Math.sin(Date.now() / 200 + i * 0.5) * 14 + 10;
            if (status === "speaking")
              return baseHeight + (1 - centerOffset) * Math.random() * 42;
            return baseHeight;
          })
      );
    }, 80);

    return () => clearInterval(interval);
  }, [status]);

  return (
    <div className="absolute bottom-[-55px] left-1/2 -translate-x-1/2 flex items-center gap-[3px] h-12">
      {heights.map((height, i) => (
        <motion.div
          key={i}
          className="w-[3px] rounded-full"
          style={{
            background: `linear-gradient(to top, oklch(0.65 0.2 280), oklch(0.75 0.18 195))`,
            boxShadow: "0 0 6px oklch(0.75 0.18 195 / 0.5)",
          }}
          animate={{ height }}
          transition={{ type: "spring", stiffness: 350, damping: 25 }}
        />
      ))}
    </div>
  );
}

function CoreDisplay() {
  const [scanAngle, setScanAngle] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setScanAngle((prev) => (prev + 2) % 360);
    }, 50);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="absolute inset-0 flex items-center justify-center">
      {/* Scanning arc */}
      <svg className="absolute inset-0 w-full h-full" viewBox="0 0 100 100">
        <defs>
          <linearGradient id="scanGradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="oklch(0.75 0.18 195 / 0)" />
            <stop offset="100%" stopColor="oklch(0.75 0.18 195 / 0.7)" />
          </linearGradient>
        </defs>
        <motion.path
          d={`M 50 50 L 50 12 A 38 38 0 0 1 ${50 + 38 * Math.sin(Math.PI / 3)} ${
            50 - 38 * Math.cos(Math.PI / 3)
          } Z`}
          fill="url(#scanGradient)"
          opacity={0.25}
          style={{ transformOrigin: "center" }}
          animate={{ rotate: scanAngle }}
        />
      </svg>

      {/* Center content */}
      <motion.div
        className="text-center z-10 select-none pointer-events-none"
        animate={{ opacity: [0.8, 1, 0.8] }}
        transition={{ duration: 2, repeat: Infinity }}
      >
        <div className="text-2xl font-hud tracking-[0.2em] text-primary neon-text">
          JARVIS
        </div>
        <div className="text-[9px] tracking-[0.35em] text-primary/70 mt-1 font-hud font-bold">
          NEURAL CORE
        </div>
      </motion.div>
    </div>
  );
}

export function AIOrb({ status }: AIOrbProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  const statusText = {
    idle: "SYSTEM STANDBY",
    listening: "VOICE INPUT ACTIVE",
    thinking: "PROCESSING QUERY",
    speaking: "GENERATING RESPONSE",
  };

  const getOrbGradient = () => {
    switch (status) {
      case "listening":
        return "radial-gradient(circle at 30% 30%, oklch(0.75 0.18 195 / 0.5) 0%, oklch(0.65 0.2 280 / 0.4) 60%, oklch(0.6 0.22 310 / 0.5) 100%)";
      case "thinking":
        return "radial-gradient(circle at 30% 30%, oklch(0.65 0.2 280 / 0.45) 0%, oklch(0.6 0.22 310 / 0.4) 60%, oklch(0.75 0.18 195 / 0.4) 100%)";
      case "speaking":
        return "radial-gradient(circle at 30% 30%, oklch(0.75 0.18 195 / 0.55) 0%, oklch(0.65 0.2 280 / 0.45) 60%, oklch(0.6 0.22 310 / 0.5) 100%)";
      default: // idle
        return "radial-gradient(circle at 30% 30%, oklch(0.75 0.18 195 / 0.25) 0%, oklch(0.65 0.2 280 / 0.2) 60%, oklch(0.6 0.22 310 / 0.15) 100%)";
    }
  };

  return (
    <div
      ref={containerRef}
      className="relative flex flex-col items-center justify-center p-6"
    >
      {/* Background glow */}
      <motion.div
        className="absolute w-72 h-72 rounded-full"
        style={{
          background:
            "radial-gradient(circle, oklch(0.75 0.18 195 / 0.15) 0%, oklch(0.65 0.2 280 / 0.1) 40%, transparent 70%)",
          filter: "blur(35px)",
        }}
        animate={{
          scale: status === "idle" ? [1, 1.05, 1] : [1, 1.15, 1],
          opacity: status === "idle" ? 0.5 : 0.8,
        }}
        transition={{
          duration: status === "idle" ? 4 : 2,
          repeat: Infinity,
          ease: "easeInOut",
        }}
      />

      {/* Orbiting particles */}
      <Particles status={status} />

      {/* Main orb container */}
      <div className="relative w-44 h-44 md:w-52 md:h-52">
        {/* Holographic rings */}
        <HolographicRings status={status} />

        {/* Central glowing orb */}
        <motion.div
          className="absolute inset-0 rounded-full"
          style={{
            background: getOrbGradient(),
            backdropFilter: "blur(15px)",
            border: "1px solid oklch(0.5 0.12 195 / 0.25)",
          }}
          animate={{
            boxShadow:
              status === "idle"
                ? [
                    "0 0 30px oklch(0.75 0.18 195 / 0.15), 0 0 60px oklch(0.65 0.2 280 / 0.08), inset 0 0 30px oklch(0.75 0.18 195 / 0.08)",
                    "0 0 45px oklch(0.75 0.18 195 / 0.25), 0 0 80px oklch(0.65 0.2 280 / 0.12), inset 0 0 40px oklch(0.75 0.18 195 / 0.12)",
                    "0 0 30px oklch(0.75 0.18 195 / 0.15), 0 0 60px oklch(0.65 0.2 280 / 0.08), inset 0 0 30px oklch(0.75 0.18 195 / 0.08)",
                  ]
                : [
                    "0 0 45px oklch(0.75 0.18 195 / 0.3), 0 0 90px oklch(0.65 0.2 280 / 0.15), inset 0 0 45px oklch(0.75 0.18 195 / 0.15)",
                    "0 0 75px oklch(0.75 0.18 195 / 0.4), 0 0 120px oklch(0.65 0.2 280 / 0.2), inset 0 0 60px oklch(0.75 0.18 195 / 0.2)",
                    "0 0 45px oklch(0.75 0.18 195 / 0.3), 0 0 90px oklch(0.65 0.2 280 / 0.15), inset 0 0 45px oklch(0.75 0.18 195 / 0.15)",
                  ],
            scale: status === "listening" ? [1, 1.02, 1] : 1,
          }}
          transition={{
            duration: status === "idle" ? 4 : 2,
            repeat: Infinity,
            ease: "easeInOut",
          }}
        >
          {/* Inner glass shade layer */}
          <div
            className="absolute inset-4 rounded-full"
            style={{
              background:
                "radial-gradient(circle at 30% 30%, oklch(0.2 0.02 260 / 0.8), oklch(0.1 0.02 260 / 0.9))",
              border: "1px solid oklch(0.4 0.08 200 / 0.15)",
            }}
          />

          {/* Neural core graphic overlay */}
          <CoreDisplay />
        </motion.div>

        {/* Ambient waveform visualization */}
        <WaveformVisualizer status={status} />
      </div>

      {/* Holographic text status badge */}
      <AnimatePresence mode="wait">
        <motion.div
          key={status}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          className="mt-16 text-center select-none"
        >
          <div className="flex items-center gap-2 justify-center font-hud">
            <motion.div
              className={`w-2.5 h-2.5 rounded-full ${
                status === "idle"
                  ? "bg-chart-5"
                  : status === "listening"
                  ? "bg-primary"
                  : "bg-accent"
              }`}
              animate={{ opacity: [1, 0.4, 1], scale: [1, 1.25, 1] }}
              transition={{ duration: 1.2, repeat: Infinity }}
            />
            <span className="text-xs tracking-[0.25em] text-primary/80 font-bold">
              {statusText[status]}
            </span>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
