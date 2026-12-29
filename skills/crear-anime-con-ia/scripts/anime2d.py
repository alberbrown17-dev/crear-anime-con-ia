"""Motor de anime 2D. Una escena es una función escena(c, t, d): lienzo, segundo actual y duración."""
import math, os, random, subprocess
from functools import lru_cache
import cv2, numpy as np, skia

W, H, FPS = 1920, 1080, 24
BARRA = 132                       # franja negra de cine, arriba y abajo
TINTA = 0x0D0A1E
SUAVE = skia.SamplingOptions(skia.FilterMode.kLinear)

# ---------- utilidades
q12 = lambda t: int(t * 12) / 12                      # 12 dibujos por segundo
lim = lambda u: max(0.0, min(1.0, u))
ease = lambda u: lim(u) ** 2 * (3 - 2 * lim(u))       # entrada y salida suaves
mix = lambda a, b, k: a + (b - a) * k

def col(h, a=1.0):
    return skia.Color(h >> 16 & 255, h >> 8 & 255, h & 255, int(255 * lim(a)))

def P(color, a=1.0, borde=0, blur=0, modo=None):
    """Pintura. borde>0 dibuja solo el contorno. modo: 'sumar' (luz) o 'multiplicar' (sombra)."""
    p = skia.Paint(AntiAlias=True, Color=col(color, a))
    if borde:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(borde)
        p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if modo: p.setBlendMode({'sumar': skia.BlendMode.kPlus, 'multiplicar': skia.BlendMode.kMultiply}[modo])
    return p

def degradado(p0, p1, colores, pos=None):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], [col(c) for c in colores], pos))
    return p

def luz(c, x, y, r, color, fuerza=1.0):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [col(color, fuerza), col(color, fuerza * .3), col(color, 0)], [0, .35, 1]))
    p.setBlendMode(skia.BlendMode.kPlus); c.drawCircle(x, y, r, p)

def curva(pts, cerrada=True, n=10):
    p = [np.array(x, float) for x in pts]; N = len(p); o = []
    g = (lambda k: p[k % N]) if cerrada else (lambda k: p[max(0, min(N - 1, k))])
    for i in range(N if cerrada else N - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for s in np.linspace(0, 1, n, endpoint=False):
            o.append(.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3))
    return o if cerrada else o + [p[-1]]

def poli(pts, cerrada=True):
    q = skia.Path(); q.moveTo(*map(float, pts[0]))
    for x in pts[1:]: q.lineTo(*map(float, x))
    if cerrada: q.close()
    return q

suave = lambda pts, cerrada=True: poli(curva(pts, cerrada), cerrada)

def forma(c, camino, relleno, borde=5, tinta=TINTA):
    """Relleno plano y contorno de tinta: la base del aspecto anime."""
    c.drawPath(camino, relleno if isinstance(relleno, skia.Paint) else P(relleno))
    if borde: c.drawPath(camino, P(tinta, 1, borde))

def mechon(c, pts, ancho, relleno, borde=4, punta=.02):
    """Cinta que se afila: pelo, bufandas, cuernos, garras, llamas."""
    a = curva(pts, False, 9); N = len(a); L, R = [], []
    for i, p in enumerate(a):
        u = i / (N - 1); d = a[min(i + 1, N - 1)] - a[max(0, i - 1)]; d = d / (np.hypot(*d) + 1e-6)
        n = np.array([d[1], -d[0]]); w = ancho / 2 * ((1 - u) ** .75 * (1 - punta) + punta) * (.65 + .35 * math.sin(min(1, u * 2.4) * 1.57))
        L.append(p + n * w); R.append(p - n * w)
    forma(c, poli(L + R[::-1]), relleno, borde)

@lru_cache(None)
def fuente(tam, titular=True):
    fm = skia.FontMgr()
    for f in (('Anton',) if titular else ()) + ('Poppins', 'Montserrat', 'Arial', 'DejaVu Sans', 'Liberation Sans'):
        tf = fm.matchFamilyStyle(f, skia.FontStyle.Bold())
        if tf and tf.getFamilyName() == f: return skia.Font(tf, tam)
    return skia.Font(skia.Typeface.MakeDefault(), tam)

def rotulo(c, s, x, y, tam, color=0xFFFFFF, a=1.0, borde=0, titular=True):
    f = fuente(tam, titular)
    while f.measureText(s) > W * .92 and tam > 20: tam -= 4; f = fuente(tam, titular)
    x -= f.measureText(s) / 2
    if borde: c.drawString(s, x, y, f, P(TINTA, a, borde))
    c.drawString(s, x, y, f, P(color, a))

# ---------- cámara
class camara:
    """with camara(c, zoom=1.1, cx=960, cy=540, sacudida=8, t=t): ..."""
    def __init__(s, c, zoom=1.0, cx=W / 2, cy=H / 2, sacudida=0, t=0): s.a = (c, zoom, cx, cy, sacudida, q12(t) * 2)
    def __enter__(s):
        c, z, x, y, k, t = s.a; c.save(); c.translate(x + k * math.sin(t * 71), y + k * math.cos(t * 57)); c.scale(z, z); c.translate(-x, -y)
    def __exit__(s, *_): s.a[0].restore()

# ---------- fondos
def capa(f, w=W, h=H):
    s = skia.Surface(w, h); s.getCanvas().clear(0); f(s.getCanvas()); return s.makeImageSnapshot()

CIELOS = {'dia': [0x3E8FE0, 0x7CC0F4, 0xCDEBFB, 0xFFF6E2], 'tarde': [0x3A2A6E, 0xA8487E, 0xF08A5A, 0xFFD79A],
          'noche': [0x070B24, 0x122252, 0x2D5796, 0x86B7DA], 'fuego': [0x12071C, 0x3A1130, 0x8E2A2C, 0xF08A3C]}

@lru_cache(None)
def _cielo(tipo):
    def f(c):
        c.drawPaint(degradado((0, 0), (0, H * .85), CIELOS[tipo], [0, .4, .75, 1])); r = random.Random(3)
        if tipo in ('noche', 'fuego'):
            for _ in range(320): z = r.random() ** 4; c.drawCircle(r.uniform(0, 2300), r.uniform(0, 640), .7 + 2.2 * z, P(0xFFFFFF, .25 + .6 * z))
        A, B, k = {'dia': (0xFFFFFF, 0xB9D6F0, .9), 'tarde': (0xFFC090, 0xB45A80, .85), 'noche': (0x4A70B0, 0x1B2E63, .22), 'fuego': (0xB04A38, 0x4A1630, .3)}[tipo]
        bl = 4 if tipo in ('dia', 'tarde') else 26
        for _ in range(9):
            x, y, s = r.uniform(0, 2300), r.uniform(200, 560), r.uniform(.6, 1.4)
            b = [(r.gauss(0, 130) * s, -abs(r.gauss(0, 40)) * s, r.uniform(34, 84) * s) for _ in range(20)]
            for dx, dy, q in b: c.drawCircle(x + dx, y + dy + 16, q, P(B, k * .9, blur=bl))
            for dx, dy, q in b: c.drawCircle(x + dx - 6, y + dy - 4, q * .92, P(A, k, blur=bl))
    return capa(f, 2300)

def cielo(c, tipo='noche', x=0): c.drawImage(_cielo(tipo), -180 + x, 0, SUAVE)

def luna(c, x, y, r):
    luz(c, x, y, r * 3.4, 0x8FC4FF, .6); c.drawCircle(x, y, r, P(0xDCEBFA)); g = random.Random(3)
    c.save(); q = skia.Path(); q.addCircle(x, y, r); c.clipPath(q, doAntiAlias=True)
    for _ in range(11): c.drawCircle(x + g.uniform(-r, r), y + g.uniform(-r, r), g.uniform(.07, .25) * r, P(0x8FB4DC, .45))
    c.restore()

@lru_cache(None)
def _bosque(semilla, alto, color, hueco):
    def f(c):
        r = random.Random(semilla); x = -40
        while x < 2340:
            h = alto * r.uniform(.6, 1); w = h * .24; n = 12; L, R = [(x, 900 - h)], []
            for i in range(1, n + 1):
                u = i / n; y = 900 - h + h * u; ww = w * u ** .85 * r.uniform(.85, 1.1)
                L += [(x - ww, y + h * .018), (x - ww * .42, y - h * .004)]; R += [(x + ww, y + h * .018), (x + ww * .42, y - h * .004)]
            c.drawPath(poli(L + R[::-1]), P(color)); x += hueco * r.uniform(.5, 1.5)
        c.drawRect(skia.Rect(0, 890, 2340, 1100), P(color))
    return capa(f, 2340, 1100)

def bosque(c, y, alto, color, semilla=1, x=0): c.drawImage(_bosque(semilla, alto, color, alto * .3), -200 + x, y - 900, SUAVE)

def suelo(c, y, claro=0xF4FAFF, sombra=0xC4DCF2):
    c.drawPath(suave([(-60, 1200), (-60, y + 20), (500, y - 6), (1100, y + 10), (1980, y - 10), (1980, 1200)]), P(claro))
    c.drawPath(suave([(-60, 1200), (-60, y + 90), (600, y + 60), (1300, y + 96), (1980, y + 70), (1980, 1200)]), P(sombra))

def nieve(c, t, n=120, viento=50, caida=80, color=0xFFFFFF, semilla=1):
    """Con caida negativa y color naranja sirve como brasas."""
    r = random.Random(semilla)
    for _ in range(n):
        z, x0, y0, f = r.random(), r.uniform(0, W + 200), r.uniform(0, H), r.uniform(0, 6.28)
        x = (x0 - viento * t * (.5 + z) + 22 * math.sin(t * 1.3 + f)) % (W + 120) - 60; y = (y0 + caida * t * (.4 + z * 1.2)) % (H + 60) - 30
        q = 1.3 + z ** 3 * 6.5; c.drawCircle(x, y, q, P(color, .35 + .6 * z, blur=q * .4 if z > .8 else 0))

def velocidad(c, t, x=W / 2, y=H / 2, n=80, r0=600, color=0xFFFFFF, a=.5):
    r = random.Random(int(t * 12) * 7 + 1)
    for _ in range(n):
        g, w, q = r.uniform(0, 6.283), r.uniform(.0015, .008), r0 * r.uniform(1, 1.55)
        f = lambda R, A: (x + R * math.cos(A) * 1.25, y + R * math.sin(A) * .72)
        c.drawPath(poli([f(q, g), f(2300, g - w), f(2300, g + w)]), P(color, a))

def impacto(c, x=W / 2, y=H / 2, fondo=0xFFF6E0, tinta=0x180818):
    """Fotograma de golpe. Úsalo UNA vez, unos 0,12 s y sin parpadeo."""
    c.drawPaint(P(fondo)); r = random.Random(5)
    for i in range(34):
        a = i / 34 * 6.283 + r.uniform(-.07, .07); L = r.uniform(500, 1400); w = r.uniform(20, 64); nx, ny = -math.sin(a) * w, math.cos(a) * w
        tx, ty = x + L * 1.35 * math.cos(a), y + L * .8 * math.sin(a); mx, my = mix(x, tx, .35), mix(y, ty, .35)
        c.drawPath(poli([(x, y), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)]), P(tinta))

def esquirlas(c, x, y, u, color=0xF2FDFF, n=110, alcance=1100):
    r = random.Random(8); e = 1 - (1 - lim(u)) ** 3
    for _ in range(n):
        a, R, z = r.uniform(0, 6.283), r.uniform(80, alcance) * e, r.uniform(4, 16); c.save()
        c.translate(x + R * math.cos(a), y + R * .7 * math.sin(a) + 260 * u * u); c.rotate(r.uniform(0, 360) + 300 * u)
        c.drawPath(poli([(0, -z * 1.8), (z * .7, 0), (0, z * 1.8), (-z * .7, 0)]), P(color, 1 - .5 * u)); c.restore()

# ---------- personaje (cambia estos valores para crear el tuyo)
PERSONAJE = dict(pelo=(0x3A1420, 0x7A2A34, 0xC8564A), mechon=None, ojos=(0x0B4A3A, 0x2FBF8A, 0xC8FFE0), piel=(0xFADFCE, 0xD59AA6),
                 ropa=0x2E4A46, bufanda=(0xF0B83C, 0xB47A1E, 0xFFE08A), orejas_largas=False)

def _ojo(c, k, abierto, iris, pupila, mx, my, parpado, piel):
    if abierto < .12:
        c.drawPath(poli(curva([(k * -66, 20), (k * -24, 42), (k * 26, 40), (k * 78, 10)], False) + curva([(k * 84, 2), (k * 26, 29), (k * -24, 31), (k * -66, 20)], False)), P(TINTA)); return
    T = -70 * abierto; w = suave([(k * -64, 20), (k * -50, T * .5), (k * -8, T), (k * 42, T * .86), (k * 76, -8), (k * 62, 40), (k * 14, 60), (k * -40, 52)])
    c.drawPath(w, P(0xF4F8FF)); c.save(); c.clipPath(w, doAntiAlias=True); c.drawRect(skia.Rect(-100, -100, 100, T + 40), P(0x5A6AA8, .35))
    ix, iy = k * 3 + mx, -2 + my; rx, ry = 45 * (.55 + .45 * pupila), 62 * (.55 + .45 * pupila); r = skia.Rect(ix - rx, iy - ry, ix + rx, iy + ry)
    c.drawOval(r, degradado((0, iy - ry), (0, iy + ry), list(iris))); c.drawOval(r, P(TINTA, 1, 7)); c.drawOval(skia.Rect(ix - 19 * pupila, iy - 28 * pupila, ix + 19 * pupila, iy + 28 * pupila), P(TINTA))
    if parpado: c.drawRect(skia.Rect(-100, -100, 100, T + 110 * abierto * parpado), P(piel))
    c.restore()
    if parpado < .5: c.drawOval(skia.Rect(ix - 30, iy - 44, ix - 4, iy - 12), P(0xFFFFFF)); c.drawCircle(ix + 17, iy + 24, 8, P(0xFFFFFF))
    if parpado: y = T + 110 * abierto * parpado; c.drawLine(k * -60, y + 4, k * 78, y - 4, P(TINTA, 1, 11))
    c.drawPath(poli(curva([(k * -72, 24), (k * -54, T * .54), (k * -8, T - 4), (k * 44, T * .9), (k * 84, -8), (k * 106, -28)], False) + curva([(k * 88, 8), (k * 46, T * .9 + 17), (k * -6, T + 13), (k * -46, T * .46 + 10), (k * -72, 24)], False)), P(TINTA))

def _boca(c, tipo, k):
    y = 214
    lineas = {'normal': [(-30, y), (0, y + 3), (32, y - 2)], 'sonrisa': [(-36, y - 6), (0, y + 10), (38, y - 8)], 'temblor': [(-40, y + 4), (-22, y - 6), (0, y + 5), (20, y - 6), (42, y + 4)]}
    if tipo in lineas: c.drawPath(suave(lineas[tipo], False), P(0x6B2A3C, 1, 6))
    elif tipo == 'dientes':
        q = suave([(-50, y - 14), (0, y - 8), (52, y - 16), (46, y + 18), (0, y + 24), (-44, y + 18)]); forma(c, q, 0xFFFFFF); c.drawLine(-44, y + 4, 46, y + 3, P(0x8FA0C8, 1, 4))
    else:
        q = suave([(-32, y - 8), (0, y - 14), (32, y - 8), (24, y + 38 * k), (0, y + 50 * k), (-24, y + 38 * k)]); forma(c, q, 0x6E1F35)
        c.save(); c.clipPath(q); c.drawOval(skia.Rect(-24, y + 20 * k, 24, y + 70 * k), P(0xE77A86)); c.restore()

def cara(c, x, y, s, t, quien=PERSONAJE, abierto=1.0, boca='normal', fuerza=.6, cejas=0.0, giro=0, mirada=(0, 0), pupila=1.0, parpado=0.0, viento=1.0, sudor=0, lagrima=0.0, tinte=None):
    """boca: normal, sonrisa, temblor, dientes, abierta. cejas: -1 triste, 1 enfado. pupila<1: miedo.
    parpado .4: cara de aburrimiento. tinte: color de la luz (0x8FA8E8 noche, 0xFFD2B4 tarde)."""
    tt = q12(t); PO, PM, PC = quien['pelo']; piel, som = quien['piel']; b1, b2, b3 = quien['bufanda']; c.save(); c.translate(x, y); c.rotate(giro); c.scale(s, s)
    if tinte: lp = skia.Paint(); lp.setColorFilter(skia.ColorFilters.Blend(col(tinte), skia.BlendMode.kModulate)); c.saveLayer(None, lp)
    for i in range(11):                                                     # pelo de atrás, al viento
        y0 = -250 + i * 52; pts = [(90 - 30 * (i % 3), y0)] + [(90 + j * 150 * viento + (1 - viento) * 60 * (j > 1), y0 + (1 - viento) * j * 110 + 36 * math.sin(tt * 3.2 - j * .8 + i * .55) * (.3 + j * .25) + j * 9) for j in range(1, 6)]
        mechon(c, pts, 120, [PO, PM][i % 2])
    c.drawPath(suave([(-262, -90), (-236, -300), (-90, -420), (100, -420), (240, -290), (268, -60), (236, 330), (-226, 330)]), P(PO))
    forma(c, suave([(-760, 940), (-620, 600), (-320, 450), (0, 420), (320, 450), (620, 600), (760, 940)]), quien['ropa'], 6)
    for k in (-1, 1):                                                       # orejas
        o = [(k * 196, -4), (k * 262, -66), (k * 404, -150), (k * 346, -14), (k * 266, 86), (k * 204, 104)] if quien['orejas_largas'] else [(k * 200, 0), (k * 244, -30), (k * 256, 30), (k * 232, 92), (k * 202, 100)]
        forma(c, suave(o), piel)
    c.drawPath(poli([(-78, 220), (78, 220), (96, 470), (-96, 470)]), P(som))
    F = suave([(-212, -70), (-208, 60), (-176, 168), (-104, 248), (-34, 300), (0, 308), (34, 300), (104, 248), (176, 168), (208, 60), (212, -70), (150, -270), (0, -330), (-150, -270)])
    c.drawPath(F, P(piel)); c.save(); c.clipPath(F, doAntiAlias=True)       # sombra de lado y del flequillo
    c.drawPath(suave([(230, -110), (150, -20), (168, 90), (120, 196), (36, 292), (60, 350), (300, 300)]), P(som, .62))
    c.drawPath(suave([(-230, -120), (-190, 10), (-120, -30), (-40, 18), (20, -20), (90, 20), (150, -30), (210, 30), (240, -200), (0, -380), (-240, -300)]), P(som, .62))
    for k in (-1, 1): c.drawOval(skia.Rect(k * 122 - 46, 118, k * 122 + 46, 150), P(0xF0808C, .33, blur=12))
    c.restore(); c.drawPath(F, P(TINTA, 1, 6))
    for k in (-1, 1):
        c.save(); c.translate(k * 103, 60); _ojo(c, k, abierto, quien['ojos'], pupila, *mirada, parpado, som); c.restore()
        yi, yo = -42 + 22 * cejas, -46 - 22 * cejas
        c.drawPath(poli(curva([(k * 36, yi + 7), (k * 92, (yi + yo) / 2 - 16), (k * 182, yo + 4)], False) + curva([(k * 182, yo + 4), (k * 92, (yi + yo) / 2 - 2), (k * 38, yi + 20)], False)), P(PO))
    c.drawPath(poli([(0, 146), (14, 170), (-6, 172)]), P(som)); _boca(c, boca, fuerza)
    if lagrima: forma(c, suave([(-128, 130), (-114, 176), (-126, 204), (-140, 176)]), 0xBFEFFF, 3)
    if sudor: forma(c, suave([(196, -64), (213, -26), (196, -8), (179, -26)]), 0xBFEFFF, 4)
    on = lambda j, a=6: a * math.sin(tt * 3 + j) * viento
    for k, f in ((-1, 0), (1, 1.3)): mechon(c, [(k * 214, -210), (k * 240, -20), (k * 216 + on(f), 170), (k * 230 + on(f + 1, 12), 360)], 74, PM)
    G = degradado((0, -430), (0, 60), [PC, PM, PO]); forma(c, suave([(-236, -110), (-226, -280), (-110, -408), (40, -430), (180, -370), (244, -230), (238, -110), (120, -190), (0, -170), (-120, -190)]), G, 6)
    for i, (a, b, m, w) in enumerate((((-60, -392), (-216, 66), (-190, -170), 92), ((180, -330), (216, 54), (224, -140), 92), ((-50, -400), (-138, 36), (-150, -200), 96), ((130, -370), (142, 24), (176, -180), 96), ((-20, -410), (-62, 20), (-74, -190), 90), ((90, -400), (80, 40), (110, -190), 92), ((24, -412), (4, 58), (52, -190), 58))):
        mechon(c, [a, ((a[0] + m[0]) / 2, (a[1] + m[1]) / 2 - 16), m, ((m[0] + b[0]) / 2 + 4, (m[1] + b[1]) / 2), (b[0] + on(i, 5), b[1])], w, quien['mechon'] if i == 6 and quien['mechon'] else G, 5)
    q = suave([(-250, 340), (-150, 300), (0, 344), (160, 298), (258, 336), (296, 450), (190, 552), (0, 590), (-200, 552), (-296, 450)]); c.drawPath(q, P(b1)); c.save(); c.clipPath(q, doAntiAlias=True)
    c.drawPath(suave([(-300, 480), (-90, 480), (110, 450), (320, 390), (320, 650), (-320, 650)]), P(b2)); c.drawPath(suave([(-240, 352), (-100, 340), (30, 372), (-90, 376), (-200, 394)]), P(b3)); c.restore(); c.drawPath(q, P(TINTA, 1, 6))
    if tinte: c.restore()
    c.restore()

# ---------- acabado, hoja de prueba y render
_y, _x = np.mgrid[0:H, 0:W]
_VI = (1 - np.clip(((_x - W / 2) / (W * .62)) ** 2 + ((_y - H / 2) / (H * .72)) ** 2, 0, 1) * .32).astype(np.float32)[..., None]

def acabado(a, brillo=.28, semilla=0):
    a = a.astype(np.float32); s = cv2.resize(a, (480, 270), interpolation=cv2.INTER_AREA); h = np.clip(s - 160, 0, None)
    a += cv2.resize(cv2.GaussianBlur(h, (0, 0), 7) + cv2.GaussianBlur(h, (0, 0), 20) * .7, (W, H)) * brillo; a *= _VI
    a += np.random.default_rng(semilla).normal(0, 2.6, (H // 2, W // 2)).astype(np.float32).repeat(2, 0).repeat(2, 1)[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)

def tiempos(escenas):
    """{nombre: segundo de inicio} y duración total."""
    r, x = {}, 0.0
    for n, d, _ in escenas: r[n] = x; x += d
    return r, x

def fotograma(escenas, i, t, subs=(), brillo=.28):
    n, d, f = escenas[i]; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(0xFF000000); c.save(); f(c, t, d); c.restoreToCount(1)
    a = acabado(s.toarray(colorType=skia.kBGRA_8888_ColorType)[..., :3], brillo, int(t * FPS) + i * 997); a[:BARRA] = 0; a[-BARRA:] = 0
    L = [q for e, a0, b0, q in subs if e == n and a0 <= t < b0]
    if not L: return a
    s = skia.Surface(np.ascontiguousarray(np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])), colorType=skia.kBGRA_8888_ColorType)
    rotulo(s.getCanvas(), L[0], W / 2, H - 50, 46, 0xFFFFFF, 1, 8, False); return s.toarray(colorType=skia.kBGRA_8888_ColorType)[..., :3]

def hoja(escenas, momentos=None, subs=(), salida='hoja.jpg', columnas=3):
    """Un fotograma por escena. momentos: [(nombre, segundo)] para elegirlos."""
    N = [e[0] for e in escenas]; momentos = momentos or [(n, d * .6) for n, d, _ in escenas]
    o = [cv2.resize(fotograma(escenas, N.index(n), t, subs), (640, 360), interpolation=cv2.INTER_AREA) for n, t in momentos]
    while len(o) % columnas: o.append(o[0] * 0)
    cv2.imwrite(salida, np.vstack([np.hstack(o[i:i + columnas]) for i in range(0, len(o), columnas)])); return salida

def render(escenas, salida, audio=None, subs=(), carpeta='planos'):
    """Un archivo por escena. Para rehacer una sola, borra su archivo en la carpeta."""
    os.makedirs(carpeta, exist_ok=True); lista = []
    for i, (n, d, _) in enumerate(escenas):
        v = f'{carpeta}/{i:02d}_{n}.mp4'; lista.append(v)
        if os.path.exists(v): continue
        tmp = f'{carpeta}/tmp_{i:02d}.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for k in range(round(d * FPS)): p.stdin.write(np.ascontiguousarray(fotograma(escenas, i, k / FPS, subs)).tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError(f'ffmpeg falló en la escena {n}')
        os.replace(tmp, v); print('escena lista:', n, flush=True)
    with open(f'{carpeta}/lista.txt', 'w') as f: f.writelines(f"file '{os.path.basename(v)}'\n" for v in lista)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{carpeta}/lista.txt']
    if audio: cmd += ['-i', audio, '-map', '0:v', '-map', '1:a', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=14,aresample=48000', '-c:a', 'aac', '-b:a', '192k']
    subprocess.run(cmd + ['-c:v', 'copy', '-movflags', '+faststart', salida], check=True); return salida
