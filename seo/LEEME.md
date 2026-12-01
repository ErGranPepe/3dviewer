# Páginas para buscadores

Todo lo que hay en `circuitos/`, `en/`, `reglamento-2026.html`, `sitemap.xml` y las imágenes para compartir se genera con estos guiones.

- `circdata.json`: datos por circuito. Salen de `pruebas/js/circdata.js` ejecutado con el banco de Node
  (`REGS=2025 TRK=0 node run.js ../tests/js/circdata.js`): planta, curvas numeradas, telemetría real de referencia de 2024
  (velocidad, acelerador, freno y marcha) y vuelta lanzada del simulador. `circdata26.json`: la misma vuelta con el reglamento de 2026.
- `gen.py [carpeta]`: las 17 páginas de circuito, el índice y `circuitos/c.css`. Lee además `tools/out/valid.json` (la tabla de
  validación que publica el simulador). Lo único escrito a mano son las longitudes oficiales y las dos frases de «Cómo es el circuito».
- `ogimg.py [carpeta]`: imagen 1200×630 de cada circuito; con `--home fotograma.jpg`, la general (`og.jpg`) sobre una toma del juego.
  Necesita las fuentes Barlow y Barlow Condensed en `fonts/` (paquetes `@fontsource/barlow` y `@fontsource/barlow-condensed`, licencia OFL).
- `en.py`: página de aterrizaje en inglés. `reg2026.py`: el reglamento de 2026 explicado, con sus fuentes enlazadas.
- `home.py`: los cambios de la portada (título, descripción, datos estructurados, tráiler, enlaces). Se aplicó una vez el 1-12-2026.
- `sitemap.py`: `sitemap.xml`. `check.py`: enlaces internos, imágenes, datos estructurados, título, descripción, h1 y canónica.

Orden: `gen.py`, `ogimg.py`, `en.py`, `reg2026.py`, `sitemap.py`, `check.py`.
