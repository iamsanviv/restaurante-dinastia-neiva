# Sitios web para restaurantes

```
plantilla/              código común a todos los restaurantes
  js/plato3d.js         plato 3D por piezas (Three.js r128), lee 3d/plato.json
  js/volumen.js         silueta → volumen (de la skill fotos-a-3d de Helados Nini)
  visor-3d.html         para revisar un plato: visor-3d.html?cliente=dinastia
clientes/<cliente>/
  config.json           datos, colores, WhatsApp y carta
  fotos/                <id del plato>.webp
  3d/                   texturas, plato.json y fuente/generar.py
```

Ver en local: `python3 -m http.server 8000` en la raíz y abrir `/plantilla/visor-3d.html?cliente=dinastia`.

## config.json

- `precio` en pesos (la carta impresa dice `$38` = 38000). `available: false` = agotado.
- `foto` solo en los platos que tienen una; `fotoPorConfirmar: true` = falta verificar que sea ese plato.
- `alcohol: true` en las categorías de licor.
- `null` = dato pendiente. `whatsappEsDePrueba: true` = cambiarlo antes de entregar.

## Pendiente

- Falta `dinastia-demo.html`: al recibirlo se separa en `plantilla/` y se conecta a `config.json`.
- Dirección, horario, pedido mínimo y domicilio de Dinastía.
