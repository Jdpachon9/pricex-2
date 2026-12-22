"""Música de fondo del video, hecha con código: arpegio de cuerdas pulsadas, bajo y un pulso suave a 96 pulsos por minuto.

Es original y sin derechos de terceros. Suena bajo para que se le pueda poner voz encima.
Uso: python3 tienda/video/musica.py  ->  tienda/video/musica.wav (60 s, estéreo, 44,1 kHz)
"""
import wave
from pathlib import Path

import numpy as np

SR, DUR, PPM = 44100, 60.0, 96
CORCHEA = 60 / PPM / 2
midi = lambda n: 440 * 2 ** ((n - 69) / 12)
ACORDES = [(41, [65, 69, 72, 76]), (45, [64, 69, 72, 76]), (38, [62, 65, 69, 74]), (46, [62, 65, 70, 74])]  # Fa, La m, Re m, Si b
PATRON = [0, 2, 1, 3, 2, 1, 3, 2]
rng = np.random.default_rng(3)


def cuerda(f, dur, brillo=.5):
    t = np.arange(int(SR * dur)) / SR
    y = sum(brillo ** k / (k + 1) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (3.2 + 2.2 * k)) for k in range(6))
    return y * np.minimum(1, t / .004)


def poner(mezcla, y, inicio, vol, pan=0.0):
    a = int(inicio * SR)
    y = y[:max(0, mezcla.shape[1] - a)] * vol
    mezcla[0, a:a + len(y)] += y * (1 - pan) ** .5
    mezcla[1, a:a + len(y)] += y * (1 + pan) ** .5


m = np.zeros((2, int(SR * DUR)))
compas = CORCHEA * 8
for c in range(int(DUR / compas) + 1):
    bajo, notas = ACORDES[c % 4]
    t0 = c * compas
    fuerza = .55 if t0 < 5 else 1
    for i, k in enumerate(PATRON):
        poner(m, cuerda(midi(notas[k]), 1.6), t0 + i * CORCHEA, .16 * fuerza * (1.15 if i % 4 == 0 else .9), .35 if i % 2 else -.35)
    for g in (0, 3 * CORCHEA, 4 * CORCHEA):
        poner(m, cuerda(midi(bajo), 1.1, .32), t0 + g, .3 * fuerza)
    if t0 >= 21:  # el pulso entra cuando aparece Lili
        for g in range(4):
            t = np.arange(int(SR * .22)) / SR
            poner(m, np.sin(2 * np.pi * (52 * t + 9 * (1 - np.exp(-t * 32)))) * np.exp(-t * 17), t0 + g * 2 * CORCHEA, .34)
            r = rng.standard_normal(int(SR * .05)) * np.exp(-np.arange(int(SR * .05)) / SR * 95)
            poner(m, np.diff(r, prepend=0), t0 + (g * 2 + 1) * CORCHEA, .05, .2)
eco = np.zeros_like(m)
for k, g in ((.31, .28), (.47, .17), (.71, .1)):
    n = int(k * SR)
    eco[:, n:] += m[::-1, :-n] * g
m += eco
n = np.arange(m.shape[1]) / SR
m *= np.clip(n / .4, 0, 1) * np.clip((DUR - n) / 2.4, 0, 1)
m *= .5 / np.abs(m).max()
with wave.open(str(Path(__file__).with_name("musica.wav")), "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((m.T * 32767).astype("<i2").tobytes())
