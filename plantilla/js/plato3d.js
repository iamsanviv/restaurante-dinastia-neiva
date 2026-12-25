// Plato 3D armado por piezas a partir de UNA foto en ángulo. Requiere THREE (r128) y volumen.js.
// Uso: const p = Plato3D.montar(canvas, 'clientes/<cliente>/3d/plato.json'); await p.listo; p.destruir();
// Unidades: radio del plato = 1; x derecha, y arriba, z hacia la cámara.
// Piezas (plato.json → piezas):
//   plato   perfil [[r, alto]…] y borde (radio por ángulo); textura vista desde arriba
//   relieve comida sobre el plato: textura con alfa + mapa de alturas, vistos desde arriba
//   superficie comida medida en 3D (altura por punto, vista desde arriba) en un recuadro x/z
//   calco   dibujo plano sobre la vajilla (el logo del plato)
//   domo    medio elipsoide (burrata, bola de helado…): textura en (azimut, ángulo polar)
//   torno   vajilla (platos hondos, sartenes, salseras): perfil [[r, alto, color]…]; `borde` opcional la hace ovalada u ondulada
//           y `parejo` (radio medio) mantiene el mismo ancho de filo en toda la vuelta
//   recorte ingrediente recortado de la foto e inflado: máscara (rojo) y relieve (verde) en un atlas; o, ex, ey, n lo ubican en 3D
//   tubo    asas: puntos y grosor
//   lamina  silueta → volumen (volumen.js) puesta sobre un plano inclinado (pan, hojas, tallos)
(function (root) {
  'use strict';
  const lerp = (a, b, t) => a + (b - a) * t, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const img = (src) => new Promise((ok, no) => { const i = new Image(); i.crossOrigin = 'anonymous'; i.onload = () => ok(i); i.onerror = () => no(new Error('No cargó ' + src)); i.src = src; });

  // Canal rojo (0..1) de una imagen, con lectura bilineal en uv (v hacia abajo); g: canal verde
  function mapa(im) {
    const c = document.createElement('canvas'), W = (c.width = im.naturalWidth), H = (c.height = im.naturalHeight);
    const x = c.getContext('2d'); x.drawImage(im, 0, 0);
    const d = x.getImageData(0, 0, W, H).data, a = new Uint8Array(W * H), g = new Uint8Array(W * H);
    for (let i = 0; i < a.length; i++) { a[i] = d[i * 4]; g[i] = d[i * 4 + 1]; }
    const leer = (u, v) => {
      const fx = clamp(u * W - 0.5, 0, W - 1), fy = clamp(v * H - 0.5, 0, H - 1), x0 = fx | 0, y0 = fy | 0, x1 = Math.min(x0 + 1, W - 1), y1 = Math.min(y0 + 1, H - 1);
      return lerp(lerp(a[y0 * W + x0], a[y0 * W + x1], fx - x0), lerp(a[y1 * W + x0], a[y1 * W + x1], fx - x0), fy - y0) / 255;
    };
    return { a, g, W, H, leer };
  }
  function geo(pos, uv, index) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    if (uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(index); g.computeVertexNormals(); return g;
  }
  // Malla polar cerrada: f(anillo 0..A, ángulo) → [x, y, z, u, v]
  function polar(A, S, f, voltear) {
    const pos = [], uv = [], ix = [];
    for (let j = 0; j <= A; j++) for (let i = 0; i <= S; i++) { const p = f(j / A, (i / S) * 2 * Math.PI, j); pos.push(p[0], p[1], p[2]); uv.push(p[3], p[4]); }
    for (let j = 0; j < A; j++) for (let i = 0; i < S; i++) {
      const a = j * (S + 1) + i, b = a + 1, c = a + S + 1, d = c + 1;
      if (voltear) ix.push(a, c, b, b, c, d); else ix.push(a, b, c, b, d, c);
    }
    const g = geo(pos, uv, ix), n = g.attributes.normal; // sin costura donde se cierra la vuelta
    for (let j = 0; j <= A; j++) {
      const a = j * (S + 1), b = a + S, v = new THREE.Vector3(n.getX(a) + n.getX(b), n.getY(a) + n.getY(b), n.getZ(a) + n.getZ(b)).normalize();
      n.setXYZ(a, v.x, v.y, v.z); n.setXYZ(b, v.x, v.y, v.z);
    }
    return g;
  }

  const armar = {
    plato(p, cam, T, M) {
      const n = p.borde.length, per = p.perfil, g = new THREE.Group();
      // borde[0] corresponde al ángulo -π (atan2(z, x))
      const rb = (t) => { const f = ((((t + Math.PI) / (2 * Math.PI)) % 1) + 1) % 1 * n, i = f | 0; return lerp(p.borde[i % n], p.borde[(i + 1) % n], f - i); };
      const h = (r) => { for (let i = 1; i < per.length; i++) if (r <= per[i][0]) return lerp(per[i - 1][1], per[i][1], (r - per[i - 1][0]) / (per[i][0] - per[i - 1][0])); return per[per.length - 1][1]; };
      const cara = polar(48, 180, (r, t) => { const c = Math.cos(t), s = Math.sin(t), b = rb(t); return [c * r * b, h(r), s * r * b, (c * r + 1) / 2, 1 - (s * r + 1) / 2]; });
      g.add(new THREE.Mesh(cara, new THREE.MeshStandardMaterial({ map: T[p.textura], roughness: 0.42, metalness: 0 })));
      const e = p.espesor || 0.03; // canto redondeado y reverso
      const abajo = polar(20, 180, (q, t) => {
        const c = Math.cos(t), s = Math.sin(t), b = rb(t); let r, y;
        if (q < 0.3) { const a = (q / 0.3) * Math.PI; r = 1 + Math.sin(a) * e * 0.5; y = h(1) - (1 - Math.cos(a)) * e * 0.5; }
        else { r = lerp(1, 0, (q - 0.3) / 0.7); y = Math.max(h(r) - e, -e * 1.6); if (r < 0.5) y = -e * 1.6; }
        return [c * r * b, y, s * r * b, 0, 0];
      });
      g.add(new THREE.Mesh(abajo, new THREE.MeshStandardMaterial({ color: new THREE.Color(p.color).convertSRGBToLinear(), roughness: 0.5 })));
      return g;
    },
    torno(p, cam, T, M, amb) {
      const per = p.perfil, n = p.borde && p.borde.length, c = p.centro || [0, 0, 0], S = 160, col = [], k = new THREE.Color();
      const rb = (t) => { if (!n) return 1; const f = ((((t + Math.PI) / (2 * Math.PI)) % 1) + 1) % 1 * n, i = f | 0; return lerp(p.borde[i % n], p.borde[(i + 1) % n], f - i); };
      const g = polar(per.length - 1, S, (q, t, j) => { const [r, y] = per[j], b = rb(t), R = p.parejo ? (r < 0.6 ? (r / 0.6) * (b - 0.4 * p.parejo) : b - (1 - r) * p.parejo) : r * b; return [c[0] + Math.cos(t) * R, c[1] + y, c[2] + Math.sin(t) * R, 0, 0]; });
      per.forEach((q) => { k.set(q[2] || p.color).convertSRGBToLinear(); for (let i = 0; i <= S; i++) col.push(k.r, k.g, k.b); });
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
      return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: p.aspero == null ? 0.35 : p.aspero, metalness: p.metal || 0, envMap: amb(), envMapIntensity: p.reflejo == null ? 0.35 : p.reflejo }));
    },
    tubo(p, cam, T, M, amb) {
      const c = new THREE.CatmullRomCurve3(p.puntos.map((q) => new THREE.Vector3(...q)));
      return new THREE.Mesh(new THREE.TubeGeometry(c, 48, p.grosor, 10), new THREE.MeshStandardMaterial({ color: new THREE.Color(p.color).convertSRGBToLinear(), roughness: p.aspero || 0.3, metalness: p.metal || 0, envMap: amb(), envMapIntensity: p.reflejo || 1 }));
    },
    recorte(p, cam, T, M) {
      const at = M[p.mascara], [x0, y0, w, h] = p.caja, m = new Uint8Array(w * h), rel = new Float32Array(w * h); // caja: px del atlas
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y0 + y) * at.W + x0 + x; m[y * w + x] = at.a[i]; rel[y * w + x] = at.g[i] / 255; }
      const H = p.cuerpo, V = root.Volumen.build(m, w, h, p.malla || 56, { cuerpo: H, borde: p.borde || H, delgado: p.delgado || H, bordeDelgado: p.delgado || H, pared: p.pared == null ? 0.5 : p.pared, relieve: p.realce ? rel : null, relieveAlto: p.realce || 0 });
      const N = V.pos.length / 3, pos = new Float32Array(N * 3), o = p.o, a = p.ex, b = p.ey, n = p.n, cv = p.curva || 0;
      for (let i = 0; i < N; i++) {
        const u = V.pos[i * 3] / V.aspect, v = V.pos[i * 3 + 1], z = V.pos[i * 3 + 2] - cv * (u * u + v * v) * 4; // ex/ey: ancho y alto completos; n: profundidad por alto de foto
        for (let k = 0; k < 3; k++) pos[i * 3 + k] = o[k] + a[k] * u + b[k] * v + n[k] * z;
      }
      const uv = new Float32Array(N * 2);
      for (let i = 0; i < N; i++) { uv[i * 2] = (x0 + V.uv[i * 2] * w) / at.W; uv[i * 2 + 1] = 1 - (y0 + (1 - V.uv[i * 2 + 1]) * h) / at.H; }
      return new THREE.Mesh(geo(pos, uv, Array.from(V.index)), new THREE.MeshStandardMaterial({ map: T[p.textura], roughness: p.aspero || 0.5 }));
    },
    relieve(p, cam, T, M) {
      const al = M[p.relieve], [cx, cz] = p.centro, [rx, rz] = p.radio;
      const g = polar(90, 200, (r, t) => {
        const X = Math.cos(t) * r, Z = Math.sin(t) * r, u = (X + 1) / 2, v = (Z + 1) / 2;
        return [cx + X * rx, p.base + p.alto * al.leer(u, v), cz + Z * rz, u, 1 - v];
      });
      return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: T[p.textura], transparent: true, alphaTest: 0.35, roughness: 0.42 }));
    },
    superficie(p, cam, T, M) { // caja: [x0, z0, x1, z1]; relieve: rojo = altura, verde = dónde hay comida
      const m = M[p.relieve], [x0, z0, x1, z1] = p.caja, nx = p.malla || 220, nz = Math.round((nx * (z1 - z0)) / (x1 - x0)), pos = [], uv = [], hay = [], ix = [];
      const f = { a: m.g, W: m.W, H: m.H }, ver = (u, v) => f.a[Math.min(f.H - 1, (v * f.H) | 0) * f.W + Math.min(f.W - 1, (u * f.W) | 0)];
      for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const u = i / nx, v = j / nz; pos.push(lerp(x0, x1, u), p.base + p.alto * m.leer(u, v), lerp(z0, z1, v)); uv.push(u, 1 - v); hay.push(ver(u, v) > 60); }
      for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; if (hay[a] || hay[b] || hay[c] || hay[d]) ix.push(a, c, b, b, c, d); }
      return new THREE.Mesh(geo(pos, uv, ix), new THREE.MeshStandardMaterial({ map: T[p.textura], transparent: true, alphaTest: 0.4, roughness: 0.42 }));
    },
    calco(p, cam, T) { // dibujo sobre la vajilla (logo): o centro, ex y ey completos
      const o = p.o, a = p.ex, b = p.ey, pos = [], uv = [[0, 0], [1, 0], [1, 1], [0, 1]];
      uv.forEach(([u, v]) => { for (let k = 0; k < 3; k++) pos.push(o[k] + a[k] * (u - 0.5) + b[k] * (v - 0.5)); });
      return new THREE.Mesh(geo(pos, uv.flat(), [0, 1, 2, 0, 2, 3]), new THREE.MeshStandardMaterial({ map: T[p.textura], transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, roughness: 0.4 }));
    },
    domo(p, cam, T, M) {
      const al = p.relieve && M[p.relieve], [cx, cy, cz] = p.centro, [rx, ry, rz] = p.radio, fin = p.hasta || 0.62;
      const g = polar(64, 128, (q, t) => {
        const po = q * Math.PI * fin, u = t / (2 * Math.PI), k = 1 + (al ? al.leer(u, q) * p.relieveAlto * Math.min(1, q * 8) : 0);
        return [cx + Math.sin(po) * Math.cos(t) * rx * k, cy + Math.cos(po) * ry * k, cz + Math.sin(po) * Math.sin(t) * rz * k, u, 1 - q];
      });
      if (p.caja) { // la textura es un recuadro del atlas
        const a = M[p.mascara], [x, y, w, h] = p.caja, uv = g.attributes.uv;
        for (let i = 0; i < uv.count; i++) uv.setXY(i, (x + uv.getX(i) * w) / a.W, 1 - (y + (1 - uv.getY(i)) * h) / a.H);
      }
      return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: T[p.textura], roughness: p.aspero || 0.38 }));
    },
    lamina(p, cam, T, M) {
      const m = M[p.mascara], H = p.cuerpo || 0.1, bd = p.costado ? 0.22 : 0.8;
      const V = root.Volumen.build(m.a, m.W, m.H, p.malla || 90, { cuerpo: H, borde: H * bd, delgado: H, bordeDelgado: H * bd, pared: 0.4 });
      const n = new THREE.Vector3(...p.normal).normalize(), P0 = new THREE.Vector3(...p.punto), nv = n.dot(cam.v), d = n.dot(P0);
      const [rx, ry, rw, rh] = p.recorte, N = V.pos.length / 3, P = new THREE.Vector3();
      const enPlano = (u, v, z) => {
        const x = (rx + u * rw - cam.cx) / cam.radio, s = (ry + v * rh - cam.cy) / cam.radio;
        P.set(x, -s * cam.u.y, -s * cam.u.z); P.addScaledVector(cam.v, (d - n.dot(P)) / nv);
        return P.addScaledVector(n, ((z / H - 1) / 2) * p.grosor);
      };
      const pos = new Float32Array(N * 3);
      for (let i = 0; i < N; i++) { enPlano(V.pos[i * 3] / V.aspect + 0.5, 0.5 - V.pos[i * 3 + 1], V.pos[i * 3 + 2]); pos.set([P.x, P.y, P.z], i * 3); }
      const g = geo(pos, V.uv, Array.from(V.index)), uv = g.attributes.uv;
      const mat = (t) => new THREE.MeshStandardMaterial({ map: T[t], roughness: 0.75 });
      if (!p.costado) return new THREE.Mesh(g, mat(p.textura));
      // Costados con su propia textura (la corteza): a lo largo del contorno y a lo alto del grosor
      const [ini, cuantos] = V.grupos.paredes, ya = new Set(), c = new THREE.Vector3(), e1 = new THREE.Vector3(1, 0, 0).addScaledVector(n, -n.x).normalize(), e2 = new THREE.Vector3().crossVectors(n, e1);
      for (let k = ini; k < ini + cuantos; k++) ya.add(V.index[k]);
      ya.forEach((i) => c.add(P.fromBufferAttribute(g.attributes.position, i))); c.multiplyScalar(1 / ya.size);
      ya.forEach((i) => { // |ángulo| y espejo: sin costura al cerrar la vuelta
        P.fromBufferAttribute(g.attributes.position, i).sub(c);
        uv.setXY(i, (Math.abs(Math.atan2(P.dot(e2), P.dot(e1))) / Math.PI) * 0.96 + 0.02, clamp(0.5 + P.dot(n) / p.grosor, 0.02, 0.98));
      });
      g.addGroup(0, ini, 0); g.addGroup(ini, cuantos, 1);
      return new THREE.Mesh(g, [mat(p.textura), mat(p.costado)]);
    },
  };

  function montar(canvas, url, op) {
    op = Object.assign({ girar: true, velocidad: 0.22 }, op);
    const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const base = new URL(typeof url === 'string' ? url : '.', document.baseURI); // también acepta el objeto ya cargado
    let vivo = true, visible = true, raf = 0, ren, obs, ro; const escena = new THREE.Scene(), limpiar = [];
    const listo = (async () => {
      let cfg = url;
      if (typeof url === 'string') { const r = await fetch(base); if (!r.ok) throw new Error('No cargó ' + base); cfg = await r.json(); }
      const ruta = (f) => cfg.archivos && cfg.archivos[f] ? cfg.archivos[f] : f.startsWith('data:') ? f : new URL(f, base).href + (cfg.version ? '?v=' + cfg.version : '');
      const T = {}, M = {}, tareas = [];
      ren = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
      ren.outputEncoding = THREE.sRGBEncoding; ren.shadowMap.enabled = true; ren.shadowMap.type = THREE.PCFSoftShadowMap; ren.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
      let entorno = null; // reflejos de salón: cielo cálido y dos lámparas (solo si hay vajilla)
      const amb = () => {
        if (entorno) return entorno.texture;
        const e = new THREE.Scene(), caja = (c, i, x, y, z, s) => { const m = new THREE.Mesh(new THREE.BoxGeometry(s, s * 0.3, s), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i) })); m.position.set(x, y, z); e.add(m); };
        const s = new THREE.Mesh(new THREE.SphereGeometry(20, 24, 16), new THREE.MeshBasicMaterial({ side: THREE.BackSide, vertexColors: true })), q = s.geometry.attributes.position, k = [];
        for (let i = 0; i < q.count; i++) { const t = clamp(q.getY(i) / 40 + 0.5, 0, 1); k.push(lerp(0.32, 0.95, t), lerp(0.27, 0.88, t), lerp(0.24, 0.82, t)); }
        s.geometry.setAttribute('color', new THREE.Float32BufferAttribute(k, 3)); e.add(s);
        caja('#fff2d8', 5, 6, 9, 5, 5); caja('#ffe0b0', 3, -8, 6, -4, 4);
        const g = new THREE.PMREMGenerator(ren); entorno = g.fromScene(e, 0.03); g.dispose(); limpiar.push(() => entorno.dispose()); return entorno.texture;
      };
      const aniso = ren.capabilities.getMaxAnisotropy();
      for (const p of cfg.piezas) {
        for (const k of ['textura', 'costado']) if (p[k] && !(p[k] in T)) { const n = p[k]; T[n] = null; tareas.push(img(ruta(n)).then((i) => { const t = new THREE.Texture(i); t.encoding = THREE.sRGBEncoding; t.anisotropy = aniso; t.needsUpdate = true; T[n] = t; })); }
        for (const k of ['relieve', 'mascara']) if (p[k] && !(p[k] in M)) { const n = p[k]; M[n] = null; tareas.push(img(ruta(n)).then((i) => { M[n] = mapa(i); })); }
      }
      await Promise.all(tareas); if (!vivo) return;
      const E = (cfg.camara.elevacion * Math.PI) / 180, cam = Object.assign({}, cfg.camara, { v: new THREE.Vector3(0, Math.sin(E), Math.cos(E)), u: new THREE.Vector3(0, Math.cos(E), -Math.sin(E)) });
      const plato = new THREE.Group(); for (const p of cfg.piezas) plato.add(armar[p.tipo](p, cam, T, M, amb));
      plato.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); escena.add(plato);
      const L = Object.assign({ ambiente: 0.82, sol: 0.42 }, cfg.luz);
      escena.add(new THREE.HemisphereLight(0xffffff, 0xd8c8b8, L.ambiente));
      const sol = new THREE.DirectionalLight(0xfff1dd, L.sol); sol.position.set(1.8, 3, 1.2);
      sol.castShadow = true; sol.shadow.mapSize.set(1024, 1024); sol.shadow.radius = 5; sol.shadow.bias = -0.0008; sol.shadow.normalBias = 0.012;
      const sb = cfg.sombra || 1.2; Object.assign(sol.shadow.camera, { left: -sb, right: sb, top: sb, bottom: -sb, near: 0.5, far: 7 }); escena.add(sol);
      const C = new THREE.PerspectiveCamera(24, 1, 0.1, 50);
      const V3 = Object.assign({ giro: 0, encuadre: 1.16, altura: 0.07 }, cfg.vista, op); // por plato (plato.json → vista) o por página (op)
      let giro = V3.giro, vel = 0, elev = E, meta = E, arr = null, sueltoEn = -1e9, antes = performance.now();
      const medir = () => {
        const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
        ren.setSize(w, h, false); C.aspect = w / h; C.updateProjectionMatrix(); pintar();
      };
      const pintar = () => {
        const mitad = Math.tan((C.fov * Math.PI) / 360), dist = V3.encuadre / (mitad * Math.min(C.aspect, lerp(1.25, 0.98, clamp((elev - 0.66) / 0.5, 0, 1))));
        C.position.set(0, V3.altura + Math.sin(elev) * dist, Math.cos(elev) * dist); C.lookAt(0, V3.altura, 0);
        plato.rotation.y = giro; ren.render(escena, C);
      };
      const cuadro = (t) => {
        raf = 0; if (!vivo || !visible) return; const dt = Math.min(0.05, (t - antes) / 1000); antes = t;
        if (!arr) { giro += vel * dt; vel *= Math.exp(-dt * 3); if (op.girar && !quieto && t - sueltoEn > 1800) giro += op.velocidad * dt; }
        elev += (meta - elev) * Math.min(1, dt * 10); pintar(); raf = requestAnimationFrame(cuadro);
      };
      const seguir = () => { if (!raf && vivo && visible) { antes = performance.now(); raf = requestAnimationFrame(cuadro); } };
      const on = (e, f) => { canvas.addEventListener(e, f); limpiar.push(() => canvas.removeEventListener(e, f)); };
      canvas.style.touchAction = 'pan-y'; canvas.style.cursor = 'grab'; // en el celular, arrastrar vertical sigue siendo scroll
      on('pointerdown', (e) => { arr = { x: e.clientX, y: e.clientY, t: e.timeStamp }; vel = 0; canvas.setPointerCapture(e.pointerId); canvas.style.cursor = 'grabbing'; });
      on('pointermove', (e) => {
        if (!arr) return; const dx = e.clientX - arr.x, dy = e.clientY - arr.y, dt = Math.max(1, e.timeStamp - arr.t) / 1000, k = 3.2 / canvas.clientWidth;
        giro += dx * k; vel = clamp((dx * k) / dt, -6, 6); meta = clamp(meta + dy * k * 0.6, 0.3, 1.25); arr = { x: e.clientX, y: e.clientY, t: e.timeStamp };
      });
      const soltar = () => { if (arr) { arr = null; sueltoEn = performance.now(); canvas.style.cursor = 'grab'; } };
      on('pointerup', soltar); on('pointercancel', soltar);
      ro = new ResizeObserver(medir); ro.observe(canvas);
      obs = new IntersectionObserver((e) => { visible = e[0].isIntersecting; seguir(); }); obs.observe(canvas);
      medir(); seguir();
      api.vista = (g, el) => { op.girar = false; vel = 0; giro = (g * Math.PI) / 180; elev = meta = el == null ? E : (el * Math.PI) / 180; pintar(); };
    })();
    const api = { listo, destruir() {
      vivo = false; cancelAnimationFrame(raf); if (ro) ro.disconnect(); if (obs) obs.disconnect(); limpiar.forEach((f) => f());
      escena.traverse((o) => { if (o.geometry) o.geometry.dispose(); for (const m of [].concat(o.material || [])) { if (m.map) m.map.dispose(); m.dispose(); } }); if (ren) ren.dispose();
    } };
    return api;
  }
  root.Plato3D = { montar };
})(window);
