"""Música y efectos sintetizados. Las notas son números MIDI: 60 es do central, 69 es la."""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
_r = np.random.default_rng(1)
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
_eje = lambda d: np.arange(int(d * SR)) / SR
def _filtro(x, lo, hi): return sosfilt(butter(3, [lo, hi], 'band', fs=SR, output='sos'), x)

def cuerdas(nota, d, g=.06, ataque=.35):
    q = _eje(d); e = np.minimum(1, q / ataque) * np.clip((d - q) / .6, 0, 1)
    return sum(np.sin(2 * np.pi * hz(nota + x) * h * q + h * x) / h ** 1.2 for x in (-.07, .06) for h in range(1, 9)) * e * g
def pulsada(nota, g=.18, d=1.8):
    N = int(SR / hz(nota)); b = _r.uniform(-1, 1, N); M = int(d * SR); y = np.zeros(M)
    for i in range(0, M, N): y[i:i + N] = b[:min(N, M - i)]; b = .5 * (b + np.roll(b, 1)) * .995
    return np.tanh(y * 2) * g * np.clip((d - np.arange(M) / SR) / .2, 0, 1)
def campana(nota, g=.1):
    q = _eje(2.6); return g * sum(a * np.sin(2 * np.pi * hz(nota) * h * q) * np.exp(-q * k) for h, a, k in ((1, 1, 1.7), (2, .45, 2.6), (3.01, .2, 4)))
def tambor(g=.8, tono=46, seco=6):
    q = _eje(1.3); return g * (np.sin(2 * np.pi * (tono * q + 2.6 * (1 - np.exp(-q * 20)))) * np.exp(-q * seco) + .25 * _filtro(_r.normal(size=len(q)), 80, 900) * np.exp(-q * 26))
def soplo(d=.6, g=.7, lo=300, hi=7000, sube=False):
    q = np.linspace(0, 1, int(d * SR)); return _filtro(_r.normal(size=len(q)), lo, hi) * (q ** 2.2 if sube else np.exp(-q * 5)) * g
def golpe(g=1.4):
    a, b = tambor(g, 36, 2.4), soplo(1.6, g, 60, 6000); b[:len(a)] += a; return b
def rugido(d=1.8, g=.4, tono=1.0):
    q = _eje(d); e = np.minimum(1, q / .12) * np.clip((d - q) / (d * .45), 0, 1); f = 2 * np.pi * np.cumsum(tono * (78 - 26 * q / d + 5 * np.sin(2 * np.pi * 19 * q))) / SR
    return np.tanh(3 * (sum(np.sin(f * h) / h for h in range(1, 14)) * .5 + _filtro(_r.normal(size=len(q)), 120, 1500) * (.9 + .6 * np.sin(2 * np.pi * 27 * q)))) * e * g
def latidos(d, g=.7, cada=.9):
    y = np.zeros(int((d + 1.6) * SR))
    for k in range(int(d / cada)):
        for x, v, n in ((0, g, 52), (.17, g * .65, 48)): i = int((k * cada + x) * SR); s = tambor(v, n, 13); y[i:i + len(s)] += s[:len(y) - i]
    return y

class Pista:
    """p = Pista(duracion); p.pon(segundo, sonido); p.silencio(a, b); p.guarda('audio.wav')"""
    def __init__(s, d): s.n = int(d * SR); s.x = np.zeros(s.n); s.g = np.ones(s.n)
    def pon(s, t, y):
        i = int(t * SR); y = y[max(0, -i):]; i = max(0, i); y = y[:max(0, s.n - i)]; s.x[i:i + len(y)] += y
    def viento(s, a, b, g=.1):
        t = np.arange(s.n) / SR; e = np.clip((t - a) / .4, 0, 1) * np.clip((b - t) / .4, 0, 1); s.x += _filtro(_r.normal(size=s.n), 180, 900) * (.55 + .45 * np.sin(t * .9)) * g * e
    def silencio(s, a, b): s.g[max(0, int(a * SR)):int(b * SR)] = 0
    def guarda(s, ruta):
        c = []; g = np.convolve(s.g, np.ones(480) / 480, 'same')
        for k in (1, 2):      # sala: un eco distinto en cada oído
            h = np.random.default_rng(k).normal(size=int(1.6 * SR)); h *= np.exp(-np.arange(len(h)) / SR * 3.4); h /= np.sqrt((h ** 2).sum()); N = 1 << int(np.ceil(np.log2(s.n + len(h))))
            c.append((s.x + .35 * np.fft.irfft(np.fft.rfft(s.x, N) * np.fft.rfft(h, N), N)[:s.n]) * g)
        x = np.tanh(np.stack(c, 1) / 1.5) * 1.5; f = min(s.n, int(.8 * SR)); x[-f:] *= np.linspace(1, 0, f)[:, None]
        sf.write(ruta, x / (np.abs(x).max() + 1e-9) * .9, SR); return ruta
