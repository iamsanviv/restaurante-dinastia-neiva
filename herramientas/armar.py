"""Arma el sitio de un cliente.
  python3 herramientas/armar.py dinastia            → dist/dinastia/ (lo que se sube al hosting)
  python3 herramientas/armar.py dinastia --suelto   → además dist/dinastia.html, un solo archivo para mostrar"""
import base64, html, json, pathlib, shutil, sys
R = pathlib.Path(__file__).resolve().parent.parent; cl = sys.argv[1]; O = R / 'clientes' / cl; D = R / 'dist' / cl
c = json.loads((O / 'config.json').read_text())
usa = [p['foto'] for g in c['categorias'] for p in g['platos'] if p.get('foto')]
usa += [f"{d['viva']}/{i:02d}.webp" for d in c.get('destacados', []) if d.get('viva') for i in range(d['cuadros'])]
falta = [f for f in usa if not (O / f).exists()]
if falta: sys.exit('Faltan archivos: ' + ', '.join(falta))
nom = f"{c['nombre']} {c['subtitulo']}"; P = R / 'plantilla'
h = (P / 'index.html').read_text().replace('<title>Restaurante</title>', f'<title>{html.escape(nom)}</title>').replace('name="description" content=""', f'name="description" content="{html.escape(c["lema"], True)}"')
if D.exists(): shutil.rmtree(D)
for a, b in [(P / 'css/sitio.css', 'css/sitio.css'), (P / 'js/sitio.js', 'js/sitio.js'), (O / 'config.json', 'config.json')] + [(O / f, f) for f in usa]:
    (D / b).parent.mkdir(parents=True, exist_ok=True); shutil.copy(a, D / b)
(D / 'index.html').write_text(h); print(D.relative_to(R), len(usa), 'imágenes')
if '--suelto' in sys.argv:
    dat = json.dumps(dict(config=c, archivos={f: 'data:image/webp;base64,' + base64.b64encode((O / f).read_bytes()).decode() for f in usa}), ensure_ascii=False).replace('</', '<\\/')
    h = h.replace('<link rel="stylesheet" href="css/sitio.css">', '<style>' + (P / 'css/sitio.css').read_text() + '</style>')
    h = h.replace('<script src="js/sitio.js"></script>', f'<script>window.DATOS={dat}</script>\n<script>' + (P / 'js/sitio.js').read_text() + '</script>')
    f = R / 'dist' / f'{cl}.html'; f.write_text(h); print(f.relative_to(R), f.stat().st_size // 1024, 'KB')
