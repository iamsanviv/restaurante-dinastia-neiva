// Volumen 3D a partir de la silueta de una foto (producto o plato visto de frente o de lado).
// Código puro (sin DOM): sirve en un Worker, en la página o en Node. Unidades: alto de la foto = 1.
// La silueta da la forma; la foto es la textura (adelante y, reflejada, atrás); los costados "doblan"
// la foto hacia adentro. Las partes delgadas (palitos, cucharas, hojas, asas) quedan como láminas.
// Uso: Volumen.build(mask, W, H, G, opciones) → { pos, uv, normal, index, aspect, grupos: {frente, atras, paredes} }
//   opciones (unidades del modelo, alto de la foto = 1):
//     cuerpo: media profundidad del cuerpo grueso (0.23 ≈ casi un cubo; 0.12 sándwich; 0.04 galleta)
//     borde:  radio del redondeo del canto (0.075)
//     delgado / bordeDelgado: media profundidad y redondeo de las partes delgadas (0.017)
//     pared:  cuánto dobla la foto hacia los costados (0.5; 0 = estira el color del filo)
//     nucleo: tamaño del disco que separa cuerpo y partes delgadas, en fracción del alto (0.11)
//     relieve: Float32Array W×H opcional (0..1) que suma altura (platos vistos desde arriba)
//     relieveAlto: cuánto suma el relieve (0.05)
(function (root) {
  'use strict';
  const WALL_ROWS = 10;
  const DEF = { cuerpo: 0.23, borde: 0.075, delgado: 0.017, bordeDelgado: 0.017, pared: 0.5, nucleo: 0.11, relieve: null, relieveAlto: 0.05 };
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = (t) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };

  // Distancia euclidiana exacta (Felzenszwalb) de cada píxel "dentro" al borde.
  function edt(inside, W, H) {
    const INF = 1e20, n = Math.max(W, H), f = new Float64Array(n), d = new Float64Array(n), v = new Int32Array(n), z = new Float64Array(n + 1);
    const out = new Float64Array(W * H);
    for (let i = 0; i < W * H; i++) out[i] = inside[i] ? INF : 0;
    const pass = (len, off, stride) => {
      for (let q = 0; q < len; q++) f[q] = out[off + q * stride];
      let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
      for (let q = 1; q < len; q++) {
        let s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
        while (s <= z[k]) { k--; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); }
        k++; v[k] = q; z[k] = s; z[k + 1] = INF;
      }
      k = 0;
      for (let q = 0; q < len; q++) { while (z[k + 1] < q) k++; d[q] = (q - v[k]) ** 2 + f[v[k]]; }
      for (let q = 0; q < len; q++) out[off + q * stride] = d[q];
    };
    for (let x = 0; x < W; x++) pass(H, x, W);
    for (let y = 0; y < H; y++) pass(W, y * W, 1);
    for (let i = 0; i < W * H; i++) out[i] = Math.sqrt(out[i]);
    return out;
  }
  function boxBlur(src, W, H, r) {
    const tmp = new Float32Array(W * H), out = new Float32Array(W * H), n = 2 * r + 1;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let a = 0; for (let k = -r; k <= r; k++) a += src[y * W + clamp(x + k, 0, W - 1)]; tmp[y * W + x] = a / n; }
    for (let x = 0; x < W; x++) for (let y = 0; y < H; y++) { let a = 0; for (let k = -r; k <= r; k++) a += tmp[clamp(y + k, 0, H - 1) * W + x]; out[y * W + x] = a / n; }
    return out;
  }

  // mask: Uint8Array (0–255) de MW×MH. G: filas de la malla (104 móvil, 144 escritorio).
  function build(mask, MW, MH, G, opciones) {
    const o = Object.assign({}, DEF, opciones || {});
    const BODY_HALF = o.cuerpo, BODY_ROUND = Math.min(o.borde, o.cuerpo * 0.95), STICK_HALF = o.delgado, STICK_ROUND = Math.min(o.bordeDelgado, o.delgado), WALL_DEPTH = o.pared;
    const aspect = MW / MH, NPX = MW * MH;
    const A = new Float32Array(NPX), inside = new Uint8Array(NPX);
    for (let i = 0; i < NPX; i++) {
      const x = i % MW, y = (i / MW) | 0;
      A[i] = mask[i] / 255;
      inside[i] = A[i] >= 0.5 && x > 0 && y > 0 && x < MW - 1 && y < MH - 1 ? 1 : 0;
    }
    let D = edt(inside, MW, MH);
    // Cuerpo vs. palito: "apertura" con un disco; lo que sobrevive es el cuerpo grueso.
    let maxD = 0; for (let i = 0; i < NPX; i++) if (D[i] > maxD) maxD = D[i];
    const r0 = Math.min(o.nucleo * MH, maxD * 0.6);
    const notCore = new Uint8Array(NPX);
    for (let i = 0; i < NPX; i++) notCore[i] = D[i] > r0 ? 0 : 1;
    const D2 = edt(notCore, MW, MH);
    let S = new Float32Array(NPX);
    for (let i = 0; i < NPX; i++) { const dist = Math.max(0, D2[i] - r0) / MH; S[i] = 1 - smooth((dist - 0.03) / 0.05); }
    S = boxBlur(S, MW, MH, 3);


    // muestreo bilineal en coordenadas de píxel
    const at = (arr, fx, fy) => {
      fx = clamp(fx, 0, MW - 1); fy = clamp(fy, 0, MH - 1);
      const x0 = fx | 0, y0 = fy | 0, x1 = Math.min(x0 + 1, MW - 1), y1 = Math.min(y0 + 1, MH - 1), tx = fx - x0, ty = fy - y0;
      return lerp(lerp(arr[y0 * MW + x0], arr[y0 * MW + x1], tx), lerp(arr[y1 * MW + x0], arr[y1 * MW + x1], tx), ty);
    };
    const sample = (arr, u, v) => at(arr, u * MW - 0.5, v * MH - 0.5);

    const GH = G, GW = Math.max(8, Math.round(G * aspect)), NV = (GW + 1) * (GH + 1);
    const vu = new Float32Array(NV), vv = new Float32Array(NV), va = new Float32Array(NV), vin = new Uint8Array(NV);
    for (let j = 0; j <= GH; j++) for (let i = 0; i <= GW; i++) {
      const k = j * (GW + 1) + i; vu[k] = i / GW; vv[k] = j / GH; va[k] = sample(A, vu[k], vv[k]);
      vin[k] = va[k] >= 0.5 && i > 0 && j > 0 && i < GW && j < GH ? 1 : 0;
    }
    // Vértices de fuera vecinos de la silueta: se pegan al contorno exacto (alfa = 0.5)
    const active = new Uint8Array(NV), U = new Float32Array(NV), V = new Float32Array(NV), edge = new Uint8Array(NV);
    const nb = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let j = 0; j <= GH; j++) for (let i = 0; i <= GW; i++) {
      const k = j * (GW + 1) + i;
      U[k] = vu[k]; V[k] = vv[k];
      if (vin[k]) { active[k] = 1; continue; }
      let su = 0, sv = 0, c = 0;
      for (const [di, dj] of nb) {
        const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii > GW || jj > GH) continue;
        const q = jj * (GW + 1) + ii; if (!vin[q]) continue;
        const tt = clamp((0.5 - va[k]) / Math.max(va[q] - va[k], 1e-4), 0, 1);
        su += lerp(vu[k], vu[q], tt); sv += lerp(vv[k], vv[q], tt); c++;
      }
      if (c) { active[k] = 1; edge[k] = 1; U[k] = su / c; V[k] = sv / c; }
    }
    // Altura (media) de cada vértice: pared recta + borde redondeado
    const Zf = new Float32Array(NV), Zr = new Float32Array(NV); // Zr: relieve, solo en la cara delantera
    for (let k = 0; k < NV; k++) {
      if (!active[k]) continue;
      const s = sample(S, U[k], V[k]);
      const H = lerp(STICK_HALF, BODY_HALF, s), R = lerp(STICK_ROUND, BODY_ROUND, s), Wl = H - R;
      const d = edge[k] ? 0 : Math.max(0, sample(D, U[k], V[k]) - 0.5) / MH;
      const q = Math.min(d / R, 1);
      Zf[k] = Wl + R * Math.sqrt(1 - (1 - q) * (1 - q));
      if (o.relieve) Zr[k] = sample(o.relieve, U[k], V[k]) * o.relieveAlto * q;
    }
    // Triángulos de la cara frontal
    const tris = [];
    for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
      const tl = j * (GW + 1) + i, tr = tl + 1, bl = tl + GW + 1, br = bl + 1;
      const a = active[tl], b = active[tr], c = active[bl], d = active[br], n = a + b + c + d;
      if (n === 4) tris.push(tl, bl, tr, tr, bl, br);
      else if (n === 3) {
        if (!a) tris.push(tr, bl, br); else if (!b) tris.push(tl, bl, br); else if (!c) tris.push(tl, br, tr); else tris.push(tl, bl, tr);
      }
    }
    // Bordes libres → paredes laterales
    const count = new Map(), dirEdge = new Map();
    for (let t = 0; t < tris.length; t += 3) for (let e = 0; e < 3; e++) {
      const a = tris[t + e], b = tris[t + (e + 1) % 3], key = a < b ? a * NV + b : b * NV + a;
      count.set(key, (count.get(key) || 0) + 1); dirEdge.set(key, [a, b]);
    }
    const used = new Map(), wall = [];
    for (const [key, c] of count) if (c === 1) {
      const [a, b] = dirEdge.get(key);
      if (!used.has(a)) used.set(a, used.size);
      if (!used.has(b)) used.set(b, used.size);
      wall.push(a, b);
    }
    const RW = WALL_ROWS, NW = used.size, total = NV * 2 + NW * (RW + 1);
    const pos = new Float32Array(total * 3), uv = new Float32Array(total * 2);
    const setV = (idx, u, v, z, tu, tv) => {
      pos[idx * 3] = (u - 0.5) * aspect; pos[idx * 3 + 1] = 0.5 - v; pos[idx * 3 + 2] = z;
      uv[idx * 2] = tu; uv[idx * 2 + 1] = 1 - tv;
    };
    for (let k = 0; k < NV; k++) { setV(k, U[k], V[k], Zf[k] + Zr[k], U[k], V[k]); setV(NV + k, U[k], V[k], -Zf[k], U[k], V[k]); }
    // Paredes: la foto continúa hacia adentro, como si la cara delantera "doblara" la esquina.
    // A media profundidad se muestra la foto a una distancia igual al grosor desde el borde.
    // Dirección hacia adentro por vértice del borde, suavizada a lo largo del contorno (sin rayas)
    const dir = new Float32Array(NW * 2), adj = Array.from({ length: NW }, () => []);
    for (let e = 0; e < wall.length; e += 2) { const a = used.get(wall[e]), b = used.get(wall[e + 1]); adj[a].push(b); adj[b].push(a); }
    for (const [k, w] of used) {
      const px = U[k] * MW - 0.5, py = V[k] * MH - 0.5;
      let gx = at(A, px + 1.5, py) - at(A, px - 1.5, py), gy = at(A, px, py + 1.5) - at(A, px, py - 1.5);
      let gl = Math.hypot(gx, gy);
      if (gl < 1e-5) { gx = MW / 2 - px; gy = MH / 2 - py; gl = Math.hypot(gx, gy) || 1; }
      dir[w * 2] = gx / gl; dir[w * 2 + 1] = gy / gl;
    }
    for (let it = 0; it < 6; it++) {
      const nd = new Float32Array(dir);
      for (let w = 0; w < NW; w++) {
        let x = dir[w * 2] * 2, y = dir[w * 2 + 1] * 2;
        for (const o of adj[w]) { x += dir[o * 2]; y += dir[o * 2 + 1]; }
        const l = Math.hypot(x, y) || 1; nd[w * 2] = x / l; nd[w * 2 + 1] = y / l;
      }
      dir.set(nd);
    }
    for (const [k, w] of used) {
      const px = U[k] * MW - 0.5, py = V[k] * MH - 0.5, gx = dir[w * 2], gy = dir[w * 2 + 1];
      for (let r = 0; r <= RW; r++) {
        const z = Zf[k] * (1 - (2 * r) / RW), depth = (Zf[k] - Math.abs(z)) * MH * WALL_DEPTH;
        let dpx = depth, sx = px, sy = py;
        for (let tries = 0; tries < 8; tries++) {
          sx = px + gx * dpx; sy = py + gy * dpx;
          if (dpx < 0.5 || at(A, sx, sy) >= 0.6) break;
          dpx *= 0.7;
        }
        setV(2 * NV + w * (RW + 1) + r, U[k], V[k], z, (sx + 0.5) / MW, (sy + 0.5) / MH);
      }
    }
    // Orden: cara delantera, cara trasera, paredes (los grupos permiten otro material atrás, p. ej. un plato liso)
    const index = [];
    for (let t = 0; t < tris.length; t += 3) index.push(tris[t], tris[t + 1], tris[t + 2]);
    for (let t = 0; t < tris.length; t += 3) index.push(NV + tris[t], NV + tris[t + 2], NV + tris[t + 1]);
    for (let e = 0; e < wall.length; e += 2) {
      const A0 = 2 * NV + used.get(wall[e]) * (RW + 1), B0 = 2 * NV + used.get(wall[e + 1]) * (RW + 1);
      for (let r = 0; r < RW; r++) {
        const a = A0 + r, a1 = a + 1, b = B0 + r, b1 = b + 1;
        index.push(a, a1, b, b, a1, b1);
      }
    }
    // Normales suaves
    const normal = new Float32Array(total * 3);
    for (let t = 0; t < index.length; t += 3) {
      const a = index[t] * 3, b = index[t + 1] * 3, c = index[t + 2] * 3;
      const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2];
      const wx = pos[c] - pos[a], wy = pos[c + 1] - pos[a + 1], wz = pos[c + 2] - pos[a + 2];
      const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
      for (const o of [a, b, c]) { normal[o] += nx; normal[o + 1] += ny; normal[o + 2] += nz; }
    }
    for (let i = 0; i < total; i++) {
      const o = i * 3, l = Math.hypot(normal[o], normal[o + 1], normal[o + 2]) || 1;
      normal[o] /= l; normal[o + 1] /= l; normal[o + 2] /= l;
    }
    // Normales de la pared y del canto a partir de la dirección suavizada: sin bandas de luz
    for (const [k, w] of used) {
      const ox = -dir[w * 2], oy = dir[w * 2 + 1];
      for (let r = 0; r <= RW; r++) { const o = (2 * NV + w * (RW + 1) + r) * 3; normal[o] = ox; normal[o + 1] = oy; normal[o + 2] = 0; }
      for (const [v, sz] of [[k, 1], [NV + k, -1]]) {
        const o = v * 3, x = ox * 0.9, y = oy * 0.9, z = sz * 0.44, l = Math.hypot(x, y, z);
        normal[o] = x / l; normal[o + 1] = y / l; normal[o + 2] = z / l;
      }
    }
    const nf = tris.length;
    return { pos, uv, normal, index: new Uint32Array(index), aspect, grupos: { frente: [0, nf], atras: [nf, nf], paredes: [2 * nf, index.length - 2 * nf] } };
  }

  root.Volumen = { build };
  if (typeof module !== 'undefined') module.exports = root.Volumen;
})(typeof self !== 'undefined' ? self : typeof window !== 'undefined' ? window : globalThis);
