---
name: crear-anime-con-ia
description: Crea cortos y episodios de anime originales paso a paso, desde una idea o una partida grabada hasta el vídeo final con dibujo 2D animado, música, efectos y subtítulos. Úsala cuando alguien pida hacer un anime, un episodio, un tráiler o un corto animado, convertir su gameplay o su historia en anime, crear personajes de anime propios o animar una escena, aunque no diga la palabra "skill". También en inglés (make an anime, animate my gameplay).
---

# Crear un anime con IA

Guía para llevar a una persona sin experiencia desde una idea hasta un vídeo terminado. Todo se dibuja y suena con código, así que no hace falta ningún servicio de pago.

Habla en el idioma de la persona y con palabras sencillas. Quiere ver su anime, no detalles técnicos.

## Qué trae

- `scripts/anime2d.py`: motor de dibujo. Personaje con expresiones, fondos, nieve, líneas de velocidad, golpe de impacto, rótulos, subtítulos y render por escenas.
- `scripts/sonido.py`: música y efectos sintetizados (cuerdas, tambores, campanas, viento, golpes, rugidos).
- `scripts/ejemplo.py`: corto completo de unos 14 segundos. Es el mejor punto de partida: cópialo y cámbialo.
- `references/guion.md`: plantilla de guion y de ritmo. Léela antes de escribir la historia.
- `references/3d.md`: cómo pasar a 3D. Léela solo si lo piden.

Requisitos: `ffmpeg` y `pip install skia-python numpy scipy soundfile opencv-python-headless`.

## Los 6 pasos

### 1. Idea y guion corto
Si envían un vídeo, míralo entero y apunta los momentos fuertes con su segundo. Úsalo como guion, no como imagen: los mismos momentos, con personajes nuevos.

Si no hay material, pregunta solo lo imprescindible: quién es el protagonista, qué quiere y qué se lo impide. Propón el resto. Empieza con 15 a 40 segundos: es mejor un corto terminado que un episodio a medias.

### 2. Personajes propios
Da a cada uno un nombre, un rasgo que se reconozca en silueta, dos colores y un defecto. El protagonista y el enemigo deben chocar en color (por ejemplo, azul frío contra rojo fuego) para que se distingan de un vistazo.

En `anime2d.py` un personaje es un diccionario de colores y rasgos (`PERSONAJE`). Cambia ahí pelo, ojos, piel, bufanda, orejas y mechón. Para criaturas, dibuja formas nuevas con `mechon`, `suave` y `forma`.

### 3. Imágenes de prueba
Dibuja una hoja con un fotograma de cada escena (`hoja`) y **mírala** antes de generar el vídeo. Aquí se cazan casi todos los fallos: algo tapa la cara, un borde sin fondo, texto cortado, un objeto que ya se rompió y reaparece. Corregir una imagen cuesta segundos; un vídeo entero, minutos.

Enseña la hoja a la persona si el estilo es nuevo.

### 4. Animar por escenas
Cada escena es una función `escena(c, t, d)`: lienzo, segundo actual y duración. `render` guarda un archivo por escena, así que cambiar una no obliga a repetir las demás: borra solo su archivo.

Lo que hace que parezca anime:
- **Doce dibujos por segundo** en personajes (`q12`) y cámara fluida.
- **Algo se mueve siempre**: pelo, tela, nieve, respiración.
- **Cámara con intención**: acercamiento lento en la tensión, sacudida solo en el golpe.
- **Una idea por plano.** Entre 1,5 y 5 segundos; la acción, más corta.
- **Todos actúan a la vez.** Si uno espera a que el otro termine, parece un juego por turnos.

### 5. Música y sonido
Usa los tiempos reales de las escenas (`tiempos(ESCENAS)`) para colocar cada sonido. Deja un instante de **silencio justo antes del golpe**: es lo que hace que pegue fuerte. Si no puedes oír el resultado, dilo y pide a la persona que lo escuche con auriculares.

### 6. Revisar, corregir y repetir
Saca fotogramas del vídeo final y revísalos: duración, subtítulos legibles y finales de escena. Entrega, di con honestidad qué no quedó perfecto y haz **una** pregunta concreta para seguir. Si alguien dice "no me gusta", pregunta qué parte, o cambia lo más evidente.

## Originalidad
Si piden "como" una serie conocida, quédate con lo que se puede aprender (ritmo, contraste, encuadre, uso de la pausa) y crea personajes, técnicas, música y escenas nuevas. No copies personajes, escenas, logotipos ni nombres de otras obras: la serie dejaría de ser suya y podrían bloquearle el vídeo. El arte antiguo, como el grabado japonés, sí es una buena fuente de estilo.

Recuérdales que revisen si la plataforma pide marcar el vídeo como hecho con IA, y las normas del juego si usan partidas grabadas.

## Seguridad visual
Evita los destellos repetidos: pueden provocar crisis en personas con epilepsia fotosensible. Un solo fotograma de impacto sostenido (`impacto`) funciona mejor que un parpadeo.

## Primer uso
```bash
cd scripts
python ejemplo.py hoja     # hoja.jpg: un fotograma por escena
python ejemplo.py video    # mi_anime.mp4
```
