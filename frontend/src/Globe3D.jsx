import { useEffect, useRef } from 'react';

const DEG = Math.PI / 180;

// Polygons simplifies (lon, lat) pour generer une carte terrestre 3D dense et precise
const LAND_POLYGONS = [
  // Amerique du Nord
  [[-168, 65], [-160, 71], [-140, 70], [-125, 71], [-110, 73], [-95, 74], [-80, 70], [-65, 62], [-55, 52], [-64, 44], [-75, 36], [-81, 25], [-83, 29], [-90, 29], [-97, 26], [-96, 19], [-88, 16], [-84, 10], [-78, 8], [-82, 9], [-92, 14], [-105, 20], [-112, 27], [-117, 32], [-124, 42], [-125, 49], [-135, 57], [-152, 60], [-165, 61]],
  // Groenland
  [[-52, 60], [-42, 60], [-24, 70], [-18, 81], [-45, 83], [-68, 77], [-56, 68]],
  // Amerique du Sud
  [[-78, 9], [-72, 11], [-62, 10], [-50, 1], [-35, -6], [-39, -15], [-42, -23], [-52, -33], [-63, -41], [-68, -54], [-73, -53], [-75, -44], [-71, -30], [-70, -18], [-77, -12], [-81, -5], [-79, 2]],
  // Europe
  [[-9, 37], [-9, 43], [-2, 43], [-4, 48], [2, 51], [8, 54], [9, 58], [5, 61], [15, 68], [28, 71], [42, 67], [58, 68], [60, 56], [48, 46], [38, 45], [29, 41], [23, 38], [18, 40], [15, 38], [12, 42], [9, 44], [3, 42], [-5, 36]],
  // Royaume-Uni / Irlande
  [[-6, 50], [1, 51], [-2, 58], [-6, 57]],
  // Afrique
  [[-17, 15], [-13, 28], [-6, 36], [10, 37], [12, 33], [25, 32], [33, 31], [39, 20], [43, 12], [51, 11], [46, 2], [40, -10], [35, -24], [28, -33], [18, -34], [14, -22], [12, -6], [9, 4], [2, 6], [-8, 5], [-16, 11]],
  // Madagascar
  [[44, -25], [47, -25], [50, -15], [49, -12], [44, -18]],
  // Asie
  [[27, 41], [36, 37], [35, 31], [44, 29], [56, 24], [59, 22], [52, 15], [44, 13], [55, 25], [67, 24], [73, 18], [77, 8], [82, 16], [89, 22], [97, 16], [103, 2], [105, 10], [109, 14], [108, 21], [120, 25], [122, 31], [120, 38], [127, 36], [129, 40], [140, 48], [142, 58], [160, 60], [175, 66], [165, 69], [135, 72], [105, 76], [75, 72], [60, 69], [58, 54], [50, 46], [42, 42]],
  // Japon
  [[130, 32], [136, 34], [141, 38], [145, 44], [140, 42], [135, 36]],
  // Indonesie / Borneo / Sumatra
  [[96, 5], [105, -6], [114, -8], [118, -2], [117, 5], [109, 1]],
  // Australie
  [[114, -22], [122, -17], [131, -12], [137, -14], [142, -11], [146, -18], [153, -27], [150, -37], [140, -38], [131, -32], [121, -34], [115, -34], [113, -26]],
];

const CITIES = [
  { name: 'Casablanca', lat: 33.57, lon: -7.59, main: true },
  { name: 'Marrakech', lat: 31.63, lon: -7.98 },
  { name: 'Fès', lat: 34.03, lon: -5.0 },
  { name: 'Paris', lat: 48.86, lon: 2.35 },
  { name: 'Lisbonne', lat: 38.72, lon: -9.14 },
  { name: 'Istanbul', lat: 41.01, lon: 28.98 },
  { name: 'Dubai', lat: 25.2, lon: 55.27 },
  { name: 'Tokyo', lat: 35.68, lon: 139.65 },
  { name: 'New York', lat: 40.71, lon: -74.01 },
  { name: 'Rio', lat: -22.91, lon: -43.17 },
];

const ROUTES = [
  [0, 3], [0, 4], [0, 6], [0, 8], [3, 5], [6, 7], [4, 9],
];

function pointInPoly(lon, lat, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0], yi = poly[i][1];
    const xj = poly[j][0], yj = poly[j][1];
    const intersect = ((yi > lat) !== (yj > lat)) && (lon < ((xj - xi) * (lat - yi)) / (yj - yi + 1e-9) + xi);
    if (intersect) inside = !inside;
  }
  return inside;
}

function buildLandDots() {
  const dots = [];
  for (let lat = -60; lat <= 80; lat += 4) {
    const stepLon = Math.max(4, Math.round(4 / Math.max(0.25, Math.cos(lat * DEG))));
    for (let lon = -180; lon < 180; lon += stepLon) {
      if (LAND_POLYGONS.some((p) => pointInPoly(lon, lat, p))) {
        const phi = (90 - lat) * DEG;
        const theta = (lon + 180) * DEG;
        dots.push([
          -Math.sin(phi) * Math.cos(theta),
          Math.cos(phi),
          Math.sin(phi) * Math.sin(theta),
        ]);
      }
    }
  }
  return dots;
}

const LAND_DOTS = buildLandDots();

function latLonToVec(lat, lon) {
  const phi = (90 - lat) * DEG;
  const theta = (lon + 180) * DEG;
  return [
    -Math.sin(phi) * Math.cos(theta),
    Math.cos(phi),
    Math.sin(phi) * Math.sin(theta),
  ];
}

function rotateVec([x, y, z], yaw, tilt) {
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const x1 = x * cy - z * sy;
  const z1 = x * sy + z * cy;
  const ct = Math.cos(tilt), st = Math.sin(tilt);
  const y2 = y * ct - z1 * st;
  const z2 = y * st + z1 * ct;
  return [x1, y2, z2];
}

function slerp(a, b, t) {
  const dot = Math.min(1, Math.max(-1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
  const omega = Math.acos(dot);
  if (omega < 0.001) return a;
  const so = Math.sin(omega);
  const s1 = Math.sin((1 - t) * omega) / so;
  const s2 = Math.sin(t * omega) / so;
  return [a[0] * s1 + b[0] * s2, a[1] * s1 + b[1] * s2, a[2] * s1 + b[2] * s2];
}

function drawJet(ctx, x, y, angle, scale, alpha, accent = '#38bdf8') {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.scale(scale, scale);
  ctx.globalAlpha = alpha;

  // Lueur moteur
  const glow = ctx.createRadialGradient(-13, 0, 1, -13, 0, 14);
  glow.addColorStop(0, 'rgba(251, 191, 36, 0.95)');
  glow.addColorStop(0.5, 'rgba(56, 189, 248, 0.45)');
  glow.addColorStop(1, 'rgba(56, 189, 248, 0)');
  ctx.fillStyle = glow;
  ctx.beginPath();
  ctx.arc(-13, 0, 14, 0, Math.PI * 2);
  ctx.fill();

  // Ombre legere
  ctx.fillStyle = 'rgba(2, 12, 27, 0.35)';
  ctx.beginPath();
  ctx.moveTo(15, 2);
  ctx.lineTo(-4, 15);
  ctx.lineTo(-8, 14);
  ctx.lineTo(-4, 2);
  ctx.lineTo(-14, 7);
  ctx.lineTo(-16, 6);
  ctx.lineTo(-11, 1);
  ctx.lineTo(-11, -1);
  ctx.lineTo(-16, -6);
  ctx.lineTo(-14, -7);
  ctx.lineTo(-4, -2);
  ctx.lineTo(-8, -14);
  ctx.lineTo(-4, -15);
  ctx.closePath();
  ctx.fill();

  // Fuselage + ailes 3D
  const bodyGrad = ctx.createLinearGradient(16, -12, -16, 12);
  bodyGrad.addColorStop(0, '#ffffff');
  bodyGrad.addColorStop(0.55, '#e0f2fe');
  bodyGrad.addColorStop(1, '#7dd3fc');
  ctx.fillStyle = bodyGrad;
  ctx.beginPath();
  ctx.moveTo(16, 0);
  ctx.quadraticCurveTo(10, -3.2, 2, -3.2);
  ctx.lineTo(-6, -15);
  ctx.lineTo(-10, -14.5);
  ctx.lineTo(-5, -3);
  ctx.lineTo(-13, -2.2);
  ctx.lineTo(-17, -7);
  ctx.lineTo(-19.5, -6.5);
  ctx.lineTo(-16, 0);
  ctx.lineTo(-19.5, 6.5);
  ctx.lineTo(-17, 7);
  ctx.lineTo(-13, 2.2);
  ctx.lineTo(-5, 3);
  ctx.lineTo(-10, 14.5);
  ctx.lineTo(-6, 15);
  ctx.lineTo(2, 3.2);
  ctx.quadraticCurveTo(10, 3.2, 16, 0);
  ctx.closePath();
  ctx.fill();

  // Cockpit
  ctx.fillStyle = '#0284c7';
  ctx.beginPath();
  ctx.ellipse(9.5, 0, 3.2, 1.4, 0, 0, Math.PI * 2);
  ctx.fill();

  // Liseré aile
  ctx.strokeStyle = accent;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(-6, -13);
  ctx.lineTo(-3, -3.5);
  ctx.moveTo(-6, 13);
  ctx.lineTo(-3, 3.5);
  ctx.stroke();

  ctx.restore();
}

export function Globe3D({ size = 420, className = '', interactive = true, showHint = true }) {
  const canvasRef = useRef(null);
  const stateRef = useRef({
    yaw: 0.35,
    tilt: 0.32,
    velYaw: 0.0038,
    dragging: false,
    lastX: 0,
    lastY: 0,
  });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const cityVecs = CITIES.map((c) => ({ ...c, vec: latLonToVec(c.lat, c.lon) }));
    const stars = Array.from({ length: 55 }, (_, i) => ({
      x: ((i * 73) % 100) / 100,
      y: ((i * 41 + 17) % 100) / 100,
      r: (i % 3) * 0.6 + 0.6,
      phase: i * 0.7,
    }));

    let raf = 0;
    let t = 0;
    const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

    const orbitPos = (angle, inc, yawOffset, radius) => {
      const x = Math.cos(angle) * radius;
      const y = Math.sin(angle) * Math.sin(inc) * radius;
      const z = Math.sin(angle) * Math.cos(inc) * radius;
      const cy = Math.cos(yawOffset), sy = Math.sin(yawOffset);
      return [x * cy - z * sy, y, x * sy + z * cy];
    };

    const drawOrbitPlane = (planeCfg, isBackPass, cx, cy, R, time) => {
      const { speed, inc, yawOff, radiusMult, phase, scaleBase, accent } = planeCfg;
      const orbitR = R * radiusMult;
      const aNow = time * speed + phase;

      // Trainée 3D
      const steps = 34;
      for (let i = 0; i < steps; i++) {
        const a0 = aNow - (i / steps) * 1.35;
        const a1 = aNow - ((i + 1) / steps) * 1.35;
        const p0 = orbitPos(a0, inc, yawOff, orbitR);
        const p1 = orbitPos(a1, inc, yawOff, orbitR);
        const midZ = (p0[2] + p1[2]) * 0.5;
        if (isBackPass ? midZ >= 0 : midZ < 0) continue;
        const fade = (1 - i / steps) * (midZ >= 0 ? 0.85 : 0.35);
        ctx.strokeStyle = `rgba(125, 211, 252, ${fade.toFixed(3)})`;
        ctx.lineWidth = Math.max(0.8, (1 - i / steps) * 2.8);
        ctx.beginPath();
        ctx.moveTo(cx + p0[0], cy - p0[1]);
        ctx.lineTo(cx + p1[0], cy - p1[1]);
        ctx.stroke();
      }

      const p = orbitPos(aNow, inc, yawOff, orbitR);
      if (isBackPass ? p[2] >= 0 : p[2] < 0) return;

      const pNext = orbitPos(aNow + 0.04, inc, yawOff, orbitR);
      const dx = pNext[0] - p[0];
      const dy = -(pNext[1] - p[1]);
      const angle = Math.atan2(dy, dx);
      const depth = (p[2] / orbitR + 1) * 0.5;
      const sc = scaleBase * (0.68 + depth * 0.55);
      const alpha = p[2] >= 0 ? 1 : 0.45;
      drawJet(ctx, cx + p[0], cy - p[1], angle, sc, alpha, accent);
    };

    const planes = [
      { speed: 0.95, inc: 0.42, yawOff: 0.35, radiusMult: 1.24, phase: 0.4, scaleBase: 1.15, accent: '#38bdf8' },
      { speed: -0.68, inc: -0.58, yawOff: -0.8, radiusMult: 1.17, phase: 2.8, scaleBase: 0.84, accent: '#fbbf24' },
    ];

    const render = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = canvas.clientWidth || size;
      const h = canvas.clientHeight || size;
      if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
        canvas.width = Math.round(w * dpr);
        canvas.height = Math.round(h * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      const cx = w * 0.5;
      const cy = h * 0.5;
      const R = Math.min(w, h) * 0.34;
      const st = stateRef.current;

      if (!reducedMotion) {
        t += 0.016;
        if (!st.dragging) {
          st.yaw += st.velYaw;
          st.velYaw += (0.0034 - st.velYaw) * 0.04;
        }
      }

      // Etoiles subtiles
      stars.forEach((s) => {
        const tw = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(t * 1.8 + s.phase));
        ctx.fillStyle = `rgba(224, 242, 254, ${tw.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(s.x * w, s.y * h, s.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // Halo atmospherique externe
      const halo = ctx.createRadialGradient(cx, cy, R * 0.86, cx, cy, R * 1.48);
      halo.addColorStop(0, 'rgba(56, 189, 248, 0.34)');
      halo.addColorStop(0.55, 'rgba(14, 165, 233, 0.10)');
      halo.addColorStop(1, 'rgba(14, 165, 233, 0)');
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(cx, cy, R * 1.48, 0, Math.PI * 2);
      ctx.fill();

      // Anneaux d'orbite subtils (arriere)
      planes.forEach((pl) => {
        ctx.save();
        ctx.strokeStyle = 'rgba(125, 211, 252, 0.14)';
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 6]);
        ctx.beginPath();
        for (let i = 0; i <= 72; i++) {
          const a = (i / 72) * Math.PI * 2;
          const p = orbitPos(a, pl.inc, pl.yawOff, R * pl.radiusMult);
          if (p[2] < 0) {
            if (i === 0) ctx.moveTo(cx + p[0], cy - p[1]);
            else ctx.lineTo(cx + p[0], cy - p[1]);
          }
        }
        ctx.stroke();
        ctx.restore();
      });

      // Passe arriere des avions (derriere la Terre)
      planes.forEach((pl) => drawOrbitPlane(pl, true, cx, cy, R, t));

      // Sphere ocean 3D
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.clip();

      const ocean = ctx.createRadialGradient(cx - R * 0.36, cy - R * 0.36, R * 0.1, cx + R * 0.15, cy + R * 0.15, R * 1.35);
      ocean.addColorStop(0, '#1e88c7');
      ocean.addColorStop(0.45, '#0b4f82');
      ocean.addColorStop(0.82, '#06264a');
      ocean.addColorStop(1, '#031227');
      ctx.fillStyle = ocean;
      ctx.fillRect(cx - R, cy - R, R * 2, R * 2);

      // Grille meridiens & paralleles 3D
      ctx.strokeStyle = 'rgba(148, 210, 255, 0.11)';
      ctx.lineWidth = 0.8;
      for (let lat = -60; lat <= 60; lat += 30) {
        ctx.beginPath();
        let started = false;
        for (let lon = -180; lon <= 180; lon += 8) {
          const v = rotateVec(latLonToVec(lat, lon), st.yaw, st.tilt);
          if (v[2] > 0) {
            const px = cx + v[0] * R;
            const py = cy - v[1] * R;
            if (!started) { ctx.moveTo(px, py); started = true; }
            else ctx.lineTo(px, py);
          } else {
            started = false;
          }
        }
        ctx.stroke();
      }
      for (let lon = -180; lon < 180; lon += 30) {
        ctx.beginPath();
        let started = false;
        for (let lat = -88; lat <= 88; lat += 6) {
          const v = rotateVec(latLonToVec(lat, lon), st.yaw, st.tilt);
          if (v[2] > 0) {
            const px = cx + v[0] * R;
            const py = cy - v[1] * R;
            if (!started) { ctx.moveTo(px, py); started = true; }
            else ctx.lineTo(px, py);
          } else {
            started = false;
          }
        }
        ctx.stroke();
      }

      // Continents 3D (points lumineux avec shading selon profondeur Z)
      for (let i = 0; i < LAND_DOTS.length; i++) {
        const v = rotateVec(LAND_DOTS[i], st.yaw, st.tilt);
        if (v[2] <= 0) continue;
        const depth = v[2];
        const px = cx + v[0] * R;
        const py = cy - v[1] * R;
        const dotR = 1.2 + depth * 1.15;
        ctx.fillStyle = `rgba(52, 211, 153, ${(0.28 + depth * 0.68).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(px, py, dotR, 0, Math.PI * 2);
        ctx.fill();
      }

      // Arcs de vol entre hubs
      ROUTES.forEach(([ia, ib], idx) => {
        const a = cityVecs[ia].vec;
        const b = cityVecs[ib].vec;
        ctx.beginPath();
        let started = false;
        const segs = 28;
        for (let i = 0; i <= segs; i++) {
          const u = i / segs;
          const p = slerp(a, b, u);
          const elev = 1 + Math.sin(u * Math.PI) * 0.13;
          const rv = rotateVec([p[0] * elev, p[1] * elev, p[2] * elev], st.yaw, st.tilt);
          if (rv[2] > 0) {
            const px = cx + rv[0] * R;
            const py = cy - rv[1] * R;
            if (!started) { ctx.moveTo(px, py); started = true; }
            else ctx.lineTo(px, py);
          } else {
            started = false;
          }
        }
        ctx.strokeStyle = idx % 2 === 0 ? 'rgba(251, 191, 36, 0.55)' : 'rgba(56, 189, 248, 0.55)';
        ctx.lineWidth = 1.4;
        ctx.stroke();

        // Impulsion lumineuse le long de l'arc
        const pulseT = (t * 0.35 + idx * 0.21) % 1;
        const p = slerp(a, b, pulseT);
        const elev = 1 + Math.sin(pulseT * Math.PI) * 0.13;
        const rv = rotateVec([p[0] * elev, p[1] * elev, p[2] * elev], st.yaw, st.tilt);
        if (rv[2] > 0.05) {
          ctx.fillStyle = '#fde68a';
          ctx.beginPath();
          ctx.arc(cx + rv[0] * R, cy - rv[1] * R, 2.3, 0, Math.PI * 2);
          ctx.fill();
        }
      });

      // Villes / hubs
      cityVecs.forEach((city, idx) => {
        const rv = rotateVec(city.vec, st.yaw, st.tilt);
        if (rv[2] <= 0.12) return;
        const px = cx + rv[0] * R;
        const py = cy - rv[1] * R;
        const pulse = 3 + Math.sin(t * 3 + idx) * 1.3;

        ctx.fillStyle = city.main ? 'rgba(251, 191, 36, 0.35)' : 'rgba(56, 189, 248, 0.28)';
        ctx.beginPath();
        ctx.arc(px, py, pulse + 2, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = city.main ? '#fbbf24' : '#e0f2fe';
        ctx.beginPath();
        ctx.arc(px, py, city.main ? 3 : 2.1, 0, Math.PI * 2);
        ctx.fill();

        if (rv[2] > 0.42 && (city.main || idx < 8)) {
          ctx.font = '600 10px "Plus Jakarta Sans", system-ui, sans-serif';
          ctx.fillStyle = `rgba(240, 249, 255, ${Math.min(1, (rv[2] - 0.35) * 1.8).toFixed(2)})`;
          ctx.fillText(city.name, px + 6, py + 3);
        }
      });

      // Reflet Fresnel / atmosphere interne sur le bord
      const rim = ctx.createRadialGradient(cx, cy, R * 0.72, cx, cy, R);
      rim.addColorStop(0, 'rgba(56, 189, 248, 0)');
      rim.addColorStop(0.85, 'rgba(56, 189, 248, 0.16)');
      rim.addColorStop(1, 'rgba(125, 211, 252, 0.55)');
      ctx.fillStyle = rim;
      ctx.fillRect(cx - R, cy - R, R * 2, R * 2);
      ctx.restore();

      // Contour fin brillant de la planete
      ctx.strokeStyle = 'rgba(125, 211, 252, 0.45)';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.stroke();

      // Passe avant des avions (devant la Terre)
      planes.forEach((pl) => drawOrbitPlane(pl, false, cx, cy, R, t));

      if (!reducedMotion) raf = requestAnimationFrame(render);
    };

    render();
    return () => cancelAnimationFrame(raf);
  }, [size]);

  const onPointerDown = (e) => {
    if (!interactive) return;
    stateRef.current.dragging = true;
    stateRef.current.lastX = e.clientX;
    stateRef.current.lastY = e.clientY;
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };

  const onPointerMove = (e) => {
    const st = stateRef.current;
    if (!st.dragging) return;
    const dx = e.clientX - st.lastX;
    const dy = e.clientY - st.lastY;
    st.lastX = e.clientX;
    st.lastY = e.clientY;
    st.yaw += dx * 0.008;
    st.velYaw = dx * 0.004;
    st.tilt = Math.max(-0.85, Math.min(0.85, st.tilt + dy * 0.006));
  };

  const onPointerUp = () => {
    stateRef.current.dragging = false;
  };

  return (
    <div className={`globe-wrap ${interactive ? 'interactive' : ''} ${className}`}>
      <canvas
        ref={canvasRef}
        style={{ width: size, height: size, maxWidth: '100%', aspectRatio: '1 / 1' }}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
        aria-label="Globe terrestre 3D interactif avec avion en orbite"
      />
      {interactive && showHint && <span className="globe-hint">Glissez pour faire tourner la Terre 3D</span>}
    </div>
  );
}
