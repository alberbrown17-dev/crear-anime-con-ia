"""Corto de ejemplo: calma, amenaza, pausa, golpe y rótulo. Cópialo y cambia personaje, textos y escenas.
Uso: python ejemplo.py hoja | video"""
import sys
from anime2d import *
import sonido as S

def paisaje(c, t, d):
    with camara(c, 1.1 - .06 * ease(t / d), cy=700):
        cielo(c, 'noche', -8 * t); luna(c, 1350, 340, 130); bosque(c, 900, 230, 0x1A3566, 1, -10 * t); bosque(c, 960, 380, 0x0F2148, 2, -18 * t); suelo(c, 900, 0xA8C6F0, 0x6C92D0)
    nieve(c, t)

def presenta(c, t, d):
    cielo(c, 'noche', -12 * t); bosque(c, 1010, 460, 0x142A58, 2, 14 * t)
    abierto = 0 if t < .5 else (0 if 1.9 < t < 2.0 else ease((t - .5) / .2)); habla = t > 1.0 and math.sin(t * 22) > 0
    cara(c, 940, 480, 1.05 + .04 * t / d, t, abierto=abierto, boca='abierta' if habla else 'normal', fuerza=.5, tinte=0xC0D0F6); nieve(c, t, 60, 200, 100)

def ojos_enemigo(c, x, y, s, a):
    for k in (-1, 1):
        luz(c, x + k * 70 * s, y, 190 * s, 0xFF7A1E, .8 * a)
        c.drawPath(suave([(x + k * 26 * s, y + 10 * s), (x + k * 70 * s, y - 26 * s * a), (x + k * 126 * s, y - 24 * s), (x + k * 78 * s, y + 16 * s * a)]), P(0xFFE07A, a))

def amenaza(c, t, d):
    with camara(c, 1 + .10 * ease(t / d)):
        cielo(c, 'fuego'); a = ease((t - .5) / .3); k = ease(t / 2)
        c.drawPath(suave([(560, 1100), (620, 700 - 60 * k), (780, 470 - 80 * k), (960, 420 - 80 * k), (1140, 470 - 80 * k), (1300, 700 - 60 * k), (1360, 1100)]), P(0x0A0510))
        for s in (-1, 1): mechon(c, [(960 + s * 110, 480 - 80 * k), (960 + s * 210, 330 - 80 * k), (960 + s * 170, 200 - 80 * k)], 70, 0x0A0510, 0)
        if a > 0: ojos_enemigo(c, 960, 520 - 80 * k, 1.0, a)
        bosque(c, 1030, 420, 0x140818, 5)
    nieve(c, t, 90, -40, -150, 0xFF9A4A, 4)

def pausa(c, t, d):
    c.drawPaint(P(0x0A1236)); velocidad(c, t, 960, 540, 60, 760, 0x9FE4FF, .35)
    cara(c, 960, 480, 1.35 + .10 * t / d, t, abierto=.85, boca='dientes', cejas=1.1, pupila=.9, viento=1.1, tinte=0xB8CCF8)

def golpe(c, t, d):
    if t < .12: impacto(c); return
    u = lim((t - .12) / 1.6)
    with camara(c, 1.0, sacudida=14 * (1 - u), t=t):
        cielo(c, 'noche'); bosque(c, 960, 380, 0x0F2148, 2); suelo(c, 900, 0xA8C6F0, 0x6C92D0); luz(c, 960, 540, 900, 0x9FE8FF, 1 - u); esquirlas(c, 960, 540, u)
        for i in range(5): a = -.9 + i * .45; L = 700 * ease(u * 1.8); mechon(c, [(960, 620), (960 + L * .5 * math.sin(a), 620 - L * .55 * math.cos(a)), (960 + L * math.sin(a * 1.2), 620 - L * math.cos(a))], 130 * (1 - .4 * u), 0xD8F6FF, 5)

def titulo(c, t, d):
    c.drawPaint(P(0x050918)); k = ease(t / .5); nieve(c, t, 80, 30, 50)
    with camara(c, 1.2 - .2 * k): rotulo(c, 'MI PRIMER ANIME', W / 2, 580, 170, 0xFFFFFF, k)
    rotulo(c, 'CONTINUARÁ...', W / 2, 690, 52, 0x8FE4FF, ease((t - .8) / .5))

ESCENAS = [('paisaje', 2.6, paisaje), ('presenta', 3.0, presenta), ('amenaza', 2.8, amenaza), ('pausa', 1.4, pausa), ('golpe', 2.0, golpe), ('titulo', 2.6, titulo)]
SUBS = [('presenta', 1.0, 2.9, 'Sé que estás ahí.'), ('amenaza', 1.0, 2.7, 'Y yo sé que tienes miedo.')]     # escena, inicio, fin, texto

def audio():
    A, total = tiempos(ESCENAS); p = S.Pista(total); p.viento(0, A['amenaza'], .12)
    for i, n in enumerate((62, 69, 67, 65, 62, 57)): p.pon(.2 + i * .85, S.pulsada(n, .2, 2.4))
    for n in (38, 45, 53): p.pon(0, S.cuerdas(n, A['amenaza'], .035, 1.2))
    for n in (26, 27, 38): p.pon(A['amenaza'], S.cuerdas(n, 2.8, .07, 1.0))
    p.pon(A['amenaza'] + .4, S.rugido(2.0, .28, .8)); p.pon(A['amenaza'], S.latidos(4.0, .6, .7)); p.pon(A['pausa'] + .1, S.soplo(1.1, .5, 900, 9000, True))
    p.silencio(A['golpe'] - .16, A['golpe']); p.pon(A['golpe'], S.golpe())               # silencio justo antes del golpe
    for n in (38, 50, 57, 62, 65): p.pon(A['golpe'], S.cuerdas(n, 4.4, .06, .05))
    for i, n in enumerate((74, 77, 81, 86)): p.pon(A['golpe'] + .8 + i * .5, S.campana(n, .1))
    return p.guarda('audio.wav')

if __name__ == '__main__':
    if sys.argv[1:] == ['video']: print(render(ESCENAS, 'mi_anime.mp4', audio(), SUBS))
    else: print(hoja(ESCENAS, [('paisaje', 1.5), ('presenta', 1.4), ('amenaza', 2.0), ('pausa', .8), ('golpe', .05), ('golpe', .7), ('titulo', 2.0)], SUBS))
