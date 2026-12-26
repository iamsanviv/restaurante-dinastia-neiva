# Sitios web para restaurantes

```
plantilla/              código común a todos los restaurantes
  index.html, css/, js/sitio.js   el sitio: carta, pedido por WhatsApp y reservas
  js/plato3d.js         plato 3D por piezas (Three.js r128), lee 3d/plato.json
  js/volumen.js         silueta → volumen (de la skill fotos-a-3d de Helados Nini)
  destacados.html       prueba con los modelos 3D; el sitio no la usa
  visor-3d.html         para revisar un plato: visor-3d.html?cliente=dinastia&plato=paella
herramientas/armar.py   arma dist/<cliente>/ para publicar
clientes/<cliente>/
  config.json           datos, colores, WhatsApp y carta
  fotos/                <id del plato>.webp
  vivas/<plato>/        cuadros del video real para la portada
  3d/                   burrata: texturas, plato.json y fuente/generar.py
  3d/<plato>/           paella, entrana, carpaccio: texturas y plato.json
```

Ver en local: `python3 -m http.server 8000` en la raíz y abrir `/plantilla/index.html?cliente=dinastia`.

Publicar: `python3 herramientas/armar.py dinastia` y subir `dist/dinastia/`. Con `--suelto` sale además un solo archivo para mostrar.

GitHub Pages (https://iamsanviv.github.io/restaurante-dinastia-neiva/) muestra el `index.html` de la raíz, que sale de `--raiz`. Volver a correrlo si cambia `plantilla/index.html`.

Cliente nuevo: copiar la estructura de `clientes/dinastia/` con su propio `config.json`.

## config.json

- `precio` en pesos (la carta impresa dice `$38` = 38000). `available: false` = agotado.
- `foto` solo en los platos que tienen una; `fotoPorConfirmar: true` = falta verificar que sea ese plato.
- `destacados`: los más pedidos, por `puesto`. `viva` es la carpeta de cuadros de la portada y `cuadros`, cuántos hay (`vivas-fuente.py` los saca del video). `sentido: 1` si la comida se mueve a la derecha al avanzar los cuadros. `ilustrativa: true` = toma generada con IA; muestra el rótulo «Imagen ilustrativa».
- `demo: true` marca los pedidos como prueba y muestra `porConfirmar` en la carta. Quitarlo al entregar.
- `precioPorConfirmar: true` en un destacado = falta confirmar a qué plato de la carta corresponde.
- `alcohol: true` en las categorías de licor.
- `null` = dato pendiente. `whatsappEsDePrueba: true` = cambiarlo antes de entregar.

## Platos 3D desde el video

`3d/fuente/video/` tiene los scripts que armaron los tres destacados (`g_pael.py`, `g_entr.py`, `g_carp.py`). Para volver a correrlos hacen falta, en la carpeta de trabajo:

- los fotogramas del video como `f0001.jpg…` (720×1280) y la reconstrucción de cámaras en `j/` (`joint.py`, pycolmap);
- `../mod/`: SAM (`enc.onnx`, `dec.onnx`) y Depth-Anything-V2-small (`das.onnx`), ambos Apache 2.0;
- para la entraña, correr antes `sup.py`, que guarda `sup.npz`.

El video muestra cada plato solo por algunos lados. Lo que no se ve está completado con piezas del mismo plato.

## Pendiente

- Confirmar con Dinastía si la paella del video es la mediterránea ($78.900) o la clásica de mariscos y res ($70.900): el rótulo dice mediterránea, pero no se ven la tinta de calamar ni el pulpo que describe la carta.
- Confirmar dirección, horario, pedido mínimo y domicilio: vienen del demo.
- Permiso de Dinastía para usar las fotos y el video.
- Fotos de los platos que no tienen.
