# Mar WebGL

Escena de mar + cielo + nubes en un solo HTML (WebGL2, sin librerías).

## Contenido
- index.html        — escena completa (cielo analítico, nubes, mar, UI con slider de hora)
- pano_*.webp       — 4 panoramas de nubes (7:00, 13:00, 18:12, 23:00), volumétricos
                      horneados offline (raymarch perlin-worley con auto-sombra)
- bake/bake_clouds.py — el horneador en numpy (CPU). Uso:
                      python3 bake_clouds.py <ancho> <alto> <hora> <salida.png> <pasos>

## Cómo correr
Necesita servirse por HTTP (no file://) para cargar las texturas:

    python3 -m http.server 8445
    # abrir http://localhost:8445/

Controles: arrastrar = mirar, rueda/pinza = zoom, slider = hora del día.
