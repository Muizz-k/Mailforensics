/* MailForensics: animated particle-wave background (decorative only).
 * Draws a 3D wave of purple and lime dots on <canvas id="bg">.
 *   mode "hero"    → full-strength, animated (login screen)
 *   mode "ambient" → faint, animated slowly (inside the app)
 * Loaded from our own origin, so it complies with the CSP (script-src 'self').
 * Honours prefers-reduced-motion (draws one still frame instead of animating).
 */
"use strict";
(function () {
  const canvas = document.getElementById("bg");
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let mode = "hero", w = 0, h = 0, dpr = 1, t = 0, raf = 0, last = 0;

  // Grid of points on a plane (x, z). Height (y) comes from overlapping sine waves.
  const COLS = 120, ROWS = 46;
  const pts = [];
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      // deterministic "random" so the lime sparkle pattern is stable
      const n = Math.sin(r * 12.9898 + c * 78.233) * 43758.5453;
      pts.push({ x: c / (COLS - 1) - 0.5, z: r / (ROWS - 1), lime: (n - Math.floor(n)) > 0.86 });
    }
  }

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = window.innerWidth; h = window.innerHeight;
    canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr);
    canvas.style.width = w + "px"; canvas.style.height = h + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function frame(now) {
    const dt = last ? Math.min(now - last, 50) : 16; last = now;
    t += dt * (mode === "hero" ? 0.00035 : 0.00012);
    ctx.clearRect(0, 0, w, h);
    const alphaScale = mode === "hero" ? 1 : 0.24;
    const horizon = h * (mode === "hero" ? 0.08 : 0.18);
    const spread = w * 1.9;
    for (const p of pts) {
      const z = p.z;                                  // 0 = far, 1 = near
      const depth = 0.35 + z * 1.65;
      const y = Math.sin(p.x * 6.0 + t * 3.0 + z * 2.2) * 0.55
              + Math.sin(p.x * 13.0 - t * 2.0 + z * 5.0) * 0.22
              + Math.cos(z * 6.5 + t * 1.6) * 0.35;
      const sx = w * 0.5 + p.x * spread * depth * 0.55;
      const sy = horizon + z * h * (mode === "hero" ? 0.78 : 0.62) - y * (mode === "hero" ? 110 : 70) * depth;
      if (sx < -10 || sx > w + 10 || sy < -10 || sy > h + 10) continue;
      const crest = (y + 1.1) / 2.2;                  // 0..1, brighter on wave crests
      const size = (p.lime ? 1.5 : 1.15) * depth * (0.7 + crest * 0.6) * (mode === "hero" ? 1.35 : 1);
      const a = Math.min(1, (0.35 + z * 0.65) * (0.45 + crest * 0.8)) * alphaScale;
      ctx.fillStyle = p.lime ? `rgba(214,240,96,${a})` : `rgba(${140 + crest * 40 | 0},${70 + crest * 30 | 0},255,${a})`;
      ctx.beginPath(); ctx.arc(sx, sy, size, 0, Math.PI * 2); ctx.fill();
    }
    if (!reduce) raf = requestAnimationFrame(frame);
  }

  function start(m) {
    mode = m || "hero";
    canvas.dataset.mode = mode;
    cancelAnimationFrame(raf); last = 0;
    raf = requestAnimationFrame(frame);
  }

  window.addEventListener("resize", () => { resize(); if (reduce) frame(performance.now()); });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) cancelAnimationFrame(raf); else if (!reduce) { last = 0; raf = requestAnimationFrame(frame); }
  });
  resize();
  window.mfWave = start;   // called by app.js when the view changes
  start("hero");
})();
