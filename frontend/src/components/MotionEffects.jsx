import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";

function useCanShowcaseMotion() {
  const [enabled, setEnabled] = useState(false);

  useEffect(() => {
    const mqReduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    const mqCoarse = window.matchMedia("(pointer: coarse)");
    const update = () => setEnabled(!mqReduce.matches && !mqCoarse.matches);
    update();
    mqReduce.addEventListener("change", update);
    mqCoarse.addEventListener("change", update);
    return () => {
      mqReduce.removeEventListener("change", update);
      mqCoarse.removeEventListener("change", update);
    };
  }, []);

  return enabled;
}

export function TiltCard({
  children,
  className = "",
  style,
  onClick,
  onMouseEnter,
  onMouseLeave,
  as = "div",
  ...rest
}) {
  const ref = useRef(null);
  const canTilt = useCanShowcaseMotion();
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, sx: 50, sy: 50, active: false });

  const handleEnter = (e) => {
    onMouseEnter?.(e);
  };

  const handleMove = (e) => {
    if (!canTilt || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const px = (e.clientX - rect.left) / rect.width;
    const py = (e.clientY - rect.top) / rect.height;
    setTilt({
      rx: (0.5 - py) * 8,
      ry: (px - 0.5) * 9,
      sx: px * 100,
      sy: py * 100,
      active: true,
    });
  };

  const handleLeave = (e) => {
    onMouseLeave?.(e);
    if (!canTilt) return;
    setTilt({ rx: 0, ry: 0, sx: 50, sy: 50, active: false });
  };

  const Comp = motion[as] || motion.div;

  return (
    <Comp
      ref={ref}
      onClick={onClick}
      onMouseEnter={handleEnter}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      animate={
        canTilt
          ? {
              rotateX: tilt.rx,
              rotateY: tilt.ry,
              y: tilt.active ? -4 : 0,
              scale: tilt.active ? 1.012 : 1,
            }
          : { rotateX: 0, rotateY: 0, y: 0, scale: 1 }
      }
      transition={{ type: "spring", stiffness: 240, damping: 24, mass: 0.7 }}
      style={{
        transformStyle: "preserve-3d",
        transformPerspective: 1000,
        backfaceVisibility: "hidden",
        ...style,
      }}
      className={`relative tilt-card ${className}`.trim()}
      {...rest}
    >
      {canTilt && (
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 z-20 rounded-[inherit] transition-opacity duration-300"
          style={{
            opacity: tilt.active ? 1 : 0,
            background: `radial-gradient(300px circle at ${tilt.sx}% ${tilt.sy}%, var(--spotlight-color, rgba(226,182,89,0.20)), transparent 65%)`,
          }}
        />
      )}
      {children}
    </Comp>
  );
}

export function SpotlightLayer() {
  const ref = useRef(null);
  const enabled = useCanShowcaseMotion();

  useEffect(() => {
    if (!enabled) return undefined;
    const onMove = (e) => {
      if (ref.current) {
        ref.current.style.setProperty("--mx", `${e.clientX}px`);
        ref.current.style.setProperty("--my", `${e.clientY}px`);
      }
    };
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => window.removeEventListener("pointermove", onMove);
  }, [enabled]);

  if (!enabled) return null;

  return (
    <div
      ref={ref}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-30"
      style={{
        background:
          "radial-gradient(500px circle at var(--mx, -999px) var(--my, -999px), var(--spotlight-color, rgba(226,182,89,0.08)), transparent 65%)",
      }}
    />
  );
}
