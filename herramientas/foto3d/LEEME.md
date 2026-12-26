Plato 3D a partir de un video que lo rodee (fotogrametría, sin modelar a mano).

Orden: `sfm2.py` (cámaras) → `mvs.sh` (OpenMVS: nube, malla, textura provisional) → `marco.py` → `limpiar.py` → `plato.py` → `armar3d.py` (separa comida y plato) → `hornear.py` (textura) → `exp.py` (GLB) → `empaca.py` (visor en un solo HTML).

Usado una vez, con la burrata: 29 tomas, giro de 192°. Las rutas `bur/`, el centro y el radio del plato en `plato.py` y los filtros de color de `armar3d.py` y `hornear.py` son de ese plato: hay que ajustarlos para otro.
Necesita: openmvs 2.4 (conda-forge), pycolmap, xatlas, embreex, trimesh, fast-simplification, numba, opencv, three.js r128 en `v3/three.min.js`.
Con menos de unos 120° de giro no sale la parte de atrás.
