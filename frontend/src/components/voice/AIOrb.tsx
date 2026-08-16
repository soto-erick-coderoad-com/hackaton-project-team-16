"use client";

import { useEffect, useRef } from "react";

type OrbState = "idle" | "speaking" | "listening" | "processing";

interface AIOrbProps {
  state: OrbState;
  size?: number;
}

/**
 * Animated AI orb that visually represents the AI interviewer's state.
 * - idle: slow gentle rotation
 * - speaking: active pulsing + faster rotation
 * - listening: subtle breathing animation
 * - processing: spinning loader effect
 */
export function AIOrb({ state, size = 280 }: AIOrbProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animationRef = useRef<number>(0);
  const timeRef = useRef(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.scale(dpr, dpr);

    const centerX = size / 2;
    const centerY = size / 2;
    const baseRadius = size * 0.42;

    const animate = () => {
      timeRef.current += 1;
      const t = timeRef.current;

      ctx.clearRect(0, 0, size, size);

      // Speed and pulse based on state
      let rotationSpeed = 0.005;
      let pulseIntensity = 0;
      let glowIntensity = 0.3;

      switch (state) {
        case "speaking":
          rotationSpeed = 0.02;
          pulseIntensity = Math.sin(t * 0.08) * 8 + Math.sin(t * 0.13) * 4;
          glowIntensity = 0.6 + Math.sin(t * 0.06) * 0.2;
          break;
        case "listening":
          rotationSpeed = 0.008;
          pulseIntensity = Math.sin(t * 0.04) * 3;
          glowIntensity = 0.4;
          break;
        case "processing":
          rotationSpeed = 0.035;
          pulseIntensity = Math.sin(t * 0.1) * 5;
          glowIntensity = 0.5;
          break;
        default:
          rotationSpeed = 0.003;
          pulseIntensity = Math.sin(t * 0.02) * 2;
          glowIntensity = 0.25;
      }

      const radius = baseRadius + pulseIntensity;
      const angle = t * rotationSpeed;

      // Outer glow
      const glowGradient = ctx.createRadialGradient(
        centerX, centerY, radius * 0.8,
        centerX, centerY, radius * 1.4
      );
      glowGradient.addColorStop(0, `rgba(56, 189, 248, ${glowIntensity * 0.3})`);
      glowGradient.addColorStop(0.5, `rgba(59, 130, 246, ${glowIntensity * 0.15})`);
      glowGradient.addColorStop(1, "rgba(59, 130, 246, 0)");
      ctx.fillStyle = glowGradient;
      ctx.fillRect(0, 0, size, size);

      // Main orb with conic gradient simulation
      ctx.save();
      ctx.translate(centerX, centerY);
      ctx.rotate(angle);

      // Draw multiple overlapping radial gradients to simulate the conical effect
      const segments = 12;
      for (let i = 0; i < segments; i++) {
        const segAngle = (i / segments) * Math.PI * 2;
        const nextAngle = ((i + 1) / segments) * Math.PI * 2;

        // Alternate between blue and teal
        const hue = 190 + Math.sin(segAngle + angle * 2) * 30;
        const lightness = 45 + Math.sin(segAngle * 2 + angle) * 20;
        const saturation = 70 + Math.sin(segAngle * 3) * 20;

        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.arc(0, 0, radius, segAngle, nextAngle);
        ctx.closePath();

        const grad = ctx.createRadialGradient(0, 0, 0, 0, 0, radius);
        grad.addColorStop(0, `hsla(${hue + 20}, ${saturation}%, ${lightness + 30}%, 0.95)`);
        grad.addColorStop(0.4, `hsla(${hue}, ${saturation}%, ${lightness}%, 0.9)`);
        grad.addColorStop(0.8, `hsla(${hue - 10}, ${saturation + 10}%, ${lightness - 10}%, 0.85)`);
        grad.addColorStop(1, `hsla(${hue - 20}, ${saturation}%, ${lightness - 20}%, 0.7)`);
        ctx.fillStyle = grad;
        ctx.fill();
      }

      // Center highlight (white reflection)
      const highlightGrad = ctx.createRadialGradient(
        -radius * 0.2, -radius * 0.2, 0,
        0, 0, radius * 0.7
      );
      highlightGrad.addColorStop(0, "rgba(255, 255, 255, 0.25)");
      highlightGrad.addColorStop(0.5, "rgba(255, 255, 255, 0.05)");
      highlightGrad.addColorStop(1, "rgba(255, 255, 255, 0)");
      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, Math.PI * 2);
      ctx.fillStyle = highlightGrad;
      ctx.fill();

      ctx.restore();

      // Circular clip to make it a clean sphere
      ctx.save();
      ctx.globalCompositeOperation = "destination-in";
      ctx.beginPath();
      ctx.arc(centerX, centerY, radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      animationRef.current = requestAnimationFrame(animate);
    };

    animate();

    return () => {
      cancelAnimationFrame(animationRef.current);
    };
  }, [state, size]);

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <canvas
        ref={canvasRef}
        style={{ width: size, height: size }}
        className="rounded-full"
      />
      {/* State ring indicator */}
      <div
        className={`absolute inset-0 rounded-full border-2 transition-all duration-500 ${
          state === "speaking"
            ? "border-blue-400/40 shadow-[0_0_30px_rgba(56,189,248,0.3)]"
            : state === "listening"
            ? "border-green-400/30 shadow-[0_0_20px_rgba(74,222,128,0.2)]"
            : state === "processing"
            ? "border-yellow-400/30 shadow-[0_0_20px_rgba(250,204,21,0.2)]"
            : "border-white/10"
        }`}
      />
    </div>
  );
}
