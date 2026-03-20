"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef } from "react";

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
  baseOpacity: number;
  pulseSpeed: number;
  pulsePhase: number;
  tier: 0 | 1 | 2;
}

interface Wave {
  baseY: number;
  speed: number;
  amplitude: number;
  frequency: number;
  phase: number;
  opacity: number;
  lineWidth: number;
  color: [number, number, number];
  drift: number;
  driftSpeed: number;
}

const PARTICLE_COUNT = 120;
const CONNECTION_DISTANCE = 180;
const MOUSE_RADIUS = 250;

function NetworkBackgroundCanvas() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animationRef = useRef<number>(0);
  const mouseRef = useRef({ x: -1000, y: -1000 });
  const particlesRef = useRef<Particle[]>([]);
  const wavesRef = useRef<Wave[]>([]);
  const dimensionsRef = useRef({ w: 0, h: 0 });

  const initParticles = useCallback((w: number, h: number) => {
    const particles: Particle[] = [];
    for (let i = 0; i < PARTICLE_COUNT; i++) {
      const tier = i < 12 ? 0 : i < 40 ? 1 : 2;
      particles.push({
        x: Math.random() * w,
        y: Math.random() * h,
        vx: (Math.random() - 0.5) * (tier === 0 ? 0.2 : 0.35),
        vy: (Math.random() - 0.5) * (tier === 0 ? 0.2 : 0.35),
        radius: tier === 0 ? 3.0 + Math.random() * 1.5 : tier === 1 ? 1.5 + Math.random() * 1.0 : 0.6 + Math.random() * 0.8,
        baseOpacity: tier === 0 ? 0.8 : tier === 1 ? 0.5 : 0.3,
        pulseSpeed: Math.random() * 0.003 + 0.001,
        pulsePhase: Math.random() * Math.PI * 2,
        tier,
      });
    }
    particlesRef.current = particles;

    // ── Many flowing waves across the entire screen ──
    const greens: [number, number, number][] = [
      [28, 124, 84],   // signal-green
      [42, 157, 110],  // mint-glow
      [20, 90, 61],    // emerald-deep
      [60, 180, 120],  // bright green
      [35, 140, 95],   // mid green
    ];

    const waves: Wave[] = [];
    const waveCount = 18;
    for (let i = 0; i < waveCount; i++) {
      const t = i / waveCount;
      const isBold = i % 4 === 0;
      waves.push({
        baseY: h * (0.05 + t * 0.9),
        speed: 0.4 + Math.random() * 0.8,
        amplitude: 20 + Math.random() * 60,
        frequency: 0.001 + Math.random() * 0.003,
        phase: Math.random() * Math.PI * 2,
        opacity: isBold ? 0.18 + Math.random() * 0.12 : 0.06 + Math.random() * 0.08,
        lineWidth: isBold ? 1.8 + Math.random() * 0.8 : 0.6 + Math.random() * 0.6,
        color: greens[i % greens.length],
        drift: 0,
        driftSpeed: (Math.random() - 0.5) * 0.15,
      });
    }
    wavesRef.current = waves;
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) return;

    const resize = () => {
      const dpr = window.devicePixelRatio || 1;
      const w = window.innerWidth;
      const h = window.innerHeight;
      canvas.width = w * dpr;
      canvas.height = h * dpr;
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      dimensionsRef.current = { w, h };

      if (particlesRef.current.length === 0) {
        initParticles(w, h);
      }
    };

    resize();
    window.addEventListener("resize", resize);

    const onMouseMove = (e: MouseEvent) => {
      mouseRef.current = { x: e.clientX, y: e.clientY };
    };
    const onMouseLeave = () => {
      mouseRef.current = { x: -1000, y: -1000 };
    };
    window.addEventListener("mousemove", onMouseMove);
    window.addEventListener("mouseleave", onMouseLeave);

    let time = 0;

    const render = () => {
      const { w, h } = dimensionsRef.current;
      const particles = particlesRef.current;
      const waves = wavesRef.current;
      const mouse = mouseRef.current;
      time++;

      // ── Dark base ──
      ctx.fillStyle = "#060808";
      ctx.fillRect(0, 0, w, h);

      // ── Ambient gradient blobs ──
      const blob1X = w * 0.3 + Math.sin(time * 0.0008) * w * 0.1;
      const blob1Y = h * 0.4 + Math.cos(time * 0.0006) * h * 0.1;
      const g1 = ctx.createRadialGradient(blob1X, blob1Y, 0, blob1X, blob1Y, w * 0.45);
      g1.addColorStop(0, "rgba(28, 124, 84, 0.14)");
      g1.addColorStop(0.4, "rgba(20, 90, 61, 0.07)");
      g1.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = g1;
      ctx.fillRect(0, 0, w, h);

      const blob2X = w * 0.75 + Math.cos(time * 0.0007) * w * 0.08;
      const blob2Y = h * 0.6 + Math.sin(time * 0.0009) * h * 0.08;
      const g2 = ctx.createRadialGradient(blob2X, blob2Y, 0, blob2X, blob2Y, w * 0.35);
      g2.addColorStop(0, "rgba(42, 157, 110, 0.1)");
      g2.addColorStop(0.5, "rgba(28, 124, 84, 0.04)");
      g2.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = g2;
      ctx.fillRect(0, 0, w, h);

      // ── Flowing waves — persistent and very visual ──
      for (let wi = 0; wi < waves.length; wi++) {
        const wave = waves[wi];
        wave.phase += wave.speed * 0.012;
        wave.drift += wave.driftSpeed * 0.03;
        const [cr, cg, cb] = wave.color;

        // Vertical oscillation so waves breathe up and down
        const breathe = Math.sin(time * 0.001 + wi * 0.7) * 15;
        const currentY = wave.baseY + breathe + Math.sin(wave.drift) * 8;

        // Build the wave path
        const points: { x: number; y: number }[] = [];
        for (let x = -10; x <= w + 10; x += 3) {
          const y =
            currentY +
            Math.sin(x * wave.frequency + wave.phase) * wave.amplitude +
            Math.sin(x * wave.frequency * 2.3 + wave.phase * 0.7) * wave.amplitude * 0.3 +
            Math.sin(x * wave.frequency * 0.4 + wave.phase * 1.6) * wave.amplitude * 0.5;
          points.push({ x, y });
        }

        // Main wave stroke
        ctx.beginPath();
        for (let p = 0; p < points.length; p++) {
          if (p === 0) ctx.moveTo(points[p].x, points[p].y);
          else ctx.lineTo(points[p].x, points[p].y);
        }
        ctx.strokeStyle = `rgba(${cr}, ${cg}, ${cb}, ${wave.opacity})`;
        ctx.lineWidth = wave.lineWidth;
        ctx.stroke();

        // Glow bloom on bold waves
        if (wave.lineWidth > 1.5) {
          ctx.beginPath();
          for (let p = 0; p < points.length; p++) {
            if (p === 0) ctx.moveTo(points[p].x, points[p].y);
            else ctx.lineTo(points[p].x, points[p].y);
          }
          ctx.strokeStyle = `rgba(${cr}, ${cg}, ${cb}, ${wave.opacity * 0.25})`;
          ctx.lineWidth = wave.lineWidth * 5;
          ctx.stroke();
        }

        // Gradient fill below bold waves for depth
        if (wave.lineWidth > 1.5) {
          ctx.beginPath();
          for (let p = 0; p < points.length; p++) {
            if (p === 0) ctx.moveTo(points[p].x, points[p].y);
            else ctx.lineTo(points[p].x, points[p].y);
          }
          ctx.lineTo(w + 10, currentY + wave.amplitude + 80);
          ctx.lineTo(-10, currentY + wave.amplitude + 80);
          ctx.closePath();
          const fillGrad = ctx.createLinearGradient(0, currentY, 0, currentY + wave.amplitude + 80);
          fillGrad.addColorStop(0, `rgba(${cr}, ${cg}, ${cb}, ${wave.opacity * 0.08})`);
          fillGrad.addColorStop(1, "rgba(0, 0, 0, 0)");
          ctx.fillStyle = fillGrad;
          ctx.fill();
        }

        // Echo line (offset) for visual depth
        ctx.beginPath();
        for (let p = 0; p < points.length; p++) {
          const offsetY = points[p].y + 8 + Math.sin(points[p].x * 0.01 + wave.phase) * 4;
          if (p === 0) ctx.moveTo(points[p].x, offsetY);
          else ctx.lineTo(points[p].x, offsetY);
        }
        ctx.strokeStyle = `rgba(${cr}, ${cg}, ${cb}, ${wave.opacity * 0.3})`;
        ctx.lineWidth = wave.lineWidth * 0.5;
        ctx.stroke();
      }

      // ── Grid overlay ──
      const gridSpacing = 60;
      ctx.strokeStyle = "rgba(28, 124, 84, 0.025)";
      ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += gridSpacing) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y < h; y += gridSpacing) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }

      // ── Update particles ──
      for (const p of particles) {
        const dx = p.x - mouse.x;
        const dy = p.y - mouse.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < MOUSE_RADIUS && dist > 0) {
          const force = ((MOUSE_RADIUS - dist) / MOUSE_RADIUS) * 0.015;
          p.vx += (dx / dist) * force;
          p.vy += (dy / dist) * force;
        }
        p.vx *= 0.998;
        p.vy *= 0.998;
        p.x += p.vx;
        p.y += p.vy;
        // Wrap around edges seamlessly
        if (p.x < -40) p.x += w + 80;
        if (p.x > w + 40) p.x -= w + 80;
        if (p.y < -40) p.y += h + 80;
        if (p.y > h + 40) p.y -= h + 80;
      }

      // ── Connections ──
      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const a = particles[i];
          const b = particles[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < CONNECTION_DISTANCE) {
            const strength = 1 - dist / CONNECTION_DISTANCE;
            const tierBoost = (a.tier === 0 || b.tier === 0) ? 2.0 : (a.tier === 1 || b.tier === 1) ? 1.3 : 1.0;
            const alpha = strength * 0.25 * tierBoost;

            ctx.strokeStyle = `rgba(42, 157, 110, ${alpha})`;
            ctx.lineWidth = strength * 1.2 * (tierBoost > 1.5 ? 1.5 : 1.0);
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();

            if (a.tier === 0 && b.tier === 0 && strength > 0.4) {
              const pulsePos = Math.sin(time * 0.02 + i) * 0.5 + 0.5;
              const px = a.x + (b.x - a.x) * pulsePos;
              const py = a.y + (b.y - a.y) * pulsePos;
              const pg = ctx.createRadialGradient(px, py, 0, px, py, 6);
              pg.addColorStop(0, `rgba(42, 157, 110, ${strength * 0.6})`);
              pg.addColorStop(1, "rgba(42, 157, 110, 0)");
              ctx.fillStyle = pg;
              ctx.beginPath();
              ctx.arc(px, py, 6, 0, Math.PI * 2);
              ctx.fill();
            }
          }
        }
      }

      // ── Draw particles ──
      for (const p of particles) {
        const pulse = Math.sin(time * p.pulseSpeed + p.pulsePhase) * 0.35 + 0.65;
        const alpha = p.baseOpacity * pulse;

        if (p.tier <= 1) {
          const glowSize = p.tier === 0 ? p.radius * 12 : p.radius * 8;
          const glowAlpha = p.tier === 0 ? alpha * 0.25 : alpha * 0.12;
          const gg = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, glowSize);
          gg.addColorStop(0, `rgba(42, 157, 110, ${glowAlpha})`);
          gg.addColorStop(0.4, `rgba(28, 124, 84, ${glowAlpha * 0.3})`);
          gg.addColorStop(1, "rgba(0, 0, 0, 0)");
          ctx.fillStyle = gg;
          ctx.beginPath();
          ctx.arc(p.x, p.y, glowSize, 0, Math.PI * 2);
          ctx.fill();
        }

        const coreColor = p.tier === 0
          ? `rgba(120, 220, 170, ${alpha})`
          : p.tier === 1
            ? `rgba(70, 190, 140, ${alpha})`
            : `rgba(42, 157, 110, ${alpha * 0.8})`;
        ctx.fillStyle = coreColor;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
        ctx.fill();

        if (p.tier === 0) {
          ctx.fillStyle = `rgba(180, 255, 220, ${alpha * 0.6})`;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.radius * 0.35, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // ── Mouse glow ──
      if (mouse.x > 0 && mouse.y > 0) {
        const mg = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, 200);
        mg.addColorStop(0, "rgba(42, 157, 110, 0.08)");
        mg.addColorStop(0.5, "rgba(28, 124, 84, 0.03)");
        mg.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = mg;
        ctx.beginPath();
        ctx.arc(mouse.x, mouse.y, 200, 0, Math.PI * 2);
        ctx.fill();
      }

      // ── Scan line ──
      const scanY = (time * 0.4) % (h + 120) - 60;
      const scanGrad = ctx.createLinearGradient(0, scanY - 40, 0, scanY + 40);
      scanGrad.addColorStop(0, "rgba(42, 157, 110, 0)");
      scanGrad.addColorStop(0.5, "rgba(42, 157, 110, 0.04)");
      scanGrad.addColorStop(1, "rgba(42, 157, 110, 0)");
      ctx.fillStyle = scanGrad;
      ctx.fillRect(0, scanY - 40, w, 80);

      animationRef.current = requestAnimationFrame(render);
    };

    animationRef.current = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(animationRef.current);
      window.removeEventListener("resize", resize);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("mouseleave", onMouseLeave);
    };
  }, [initParticles]);

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 -z-10"
      aria-hidden="true"
    />
  );
}

export const NetworkBackground = dynamic(
  () => Promise.resolve(NetworkBackgroundCanvas),
  { ssr: false },
);
