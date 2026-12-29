# Crear anime con IA

Skill para Claude que convierte una idea, o una partida grabada, en un corto de anime original con dibujo 2D, música, efectos y subtítulos. Todo se dibuja y suena con código: no necesita servicios de pago ni claves.

![Fotogramas del corto de ejemplo](docs/ejemplo.jpg)

Hecha para el canal de YouTube [Aprendiendo de los Mejores](https://www.youtube.com/@InstintoDExito07).

## Instalar

**En la web de Claude**
1. Descarga el archivo `crear-anime-con-ia.skill` desde [Releases](https://github.com/alberbrown17-dev/crear-anime-con-ia/releases/latest).
2. Entra en Plugins > Add > Upload plugin y elige el archivo.
3. Activa la ejecución de código en Settings > Capabilities.

**En Claude Code**
```
/plugin marketplace add alberbrown17-dev/crear-anime-con-ia
/plugin install crear-anime-con-ia@aprendiendo-de-los-mejores
```

## Usar

Escribe, por ejemplo: «Quiero crear un anime de 20 segundos sobre una guardiana del desierto y un gigante de arena».

Claude te guía en 6 pasos: guion, personajes propios, imágenes de prueba, animación por escenas, sonido y revisión.

## Qué incluye

- `anime2d.py`: motor de dibujo, con un personaje expresivo, fondos, efectos, subtítulos y render.
- `sonido.py`: música y efectos sintetizados.
- `ejemplo.py`: un corto completo de 14 segundos para empezar.
- Guías de guion y de paso a 3D.

## Qué ejecuta

Los scripts funcionan en local, con Python y ffmpeg. Crean imágenes, audio y vídeo en la carpeta de trabajo. No envían datos ni se conectan a internet. Requisitos: `skia-python`, `numpy`, `scipy`, `soundfile` y `opencv-python-headless`.

## Licencia

MIT: puedes usarla, modificarla y compartirla, también con fines comerciales, si mantienes el aviso de licencia. Los personajes de la serie «La última escarcha» no están incluidos.
