# Mar WebGL

Escena de mar + cielo + nubes volumétricas en tiempo real.
Un solo HTML, WebGL2, sin librerías ni assets externos.

## Correr
    python3 -m http.server 8445
    # abrir http://localhost:8445/

## Controles
- Arrastrar: girar la cámara
- Rueda / pinza: zoom (FOV)
- Slider: hora del día (0–24 h)
- Selector: calidad (pasos de raymarch: 24 / 42 / 64 / 96)

## Técnica
- Nubes: raymarch volumétrico en el fragment shader sobre una textura 3D de ruido
  (96³, R8, generada en JS al inicio); sombras internas por 5 muestras hacia la luz,
  Beer-Lambert y dispersión con fase.
- Cielo: modelo analítico (gradiente + glow solar + luna + estrellas).
- Océano: altura por suma de senos + fbm, normal por diferencias finitas, Fresnel,
  reflejo del cielo/nubes, destello solar y espuma.
- Post: ACES + gamma 2.2 + dithering.

La versión anterior con nubes horneadas offline (panoramas) vive en la rama
`nubes-volumetricas`.
