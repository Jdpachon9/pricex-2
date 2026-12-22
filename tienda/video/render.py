"""Arma el video de un minuto a partir de video.html: un MP4 vertical de 1080x1920 a 30 cuadros por segundo.

Uso
  python3 tienda/video/render.py                 # todo el video -> tienda/video-1min.mp4
  python3 tienda/video/render.py --cuadros 2 9 33  # solo unas imágenes de control, en tienda/video/cuadros/
  python3 tienda/video/render.py --escena F       # vuelve a hacer una escena (por ejemplo, al poner el número)

Necesita Playwright con Chromium y ffmpeg. Cada escena se codifica aparte y luego se unen sin recodificar.
La música de fondo la genera musica.py (sin derechos de terceros).
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
FPS = 30
CRF = "20"


def abrir(p):
    navegador = os.environ.get("CHROME") or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)
    b = p.chromium.launch(executable_path=navegador, args=["--no-sandbox"]) if navegador else p.chromium.launch()
    pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    pg.goto((AQUI / "video.html").as_uri())
    pg.wait_for_timeout(300)
    return b, pg


def escenas(pg):
    return pg.evaluate("window.ESCENAS")


def cuadro(pg, t):
    pg.evaluate(f"pintar({t})")
    return pg.screenshot(type="jpeg", quality=92)


def render_escena(pg, inicio, dur, salida):
    n = round(dur * FPS)
    tmp = salida.with_name(salida.stem + ".tmp.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                           "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", CRF,
                           "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", str(tmp)],
                          stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(cuadro(pg, inicio + i / FPS))
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit(f"ffmpeg falló en {salida.name}")
    tmp.rename(salida)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cuadros", nargs="*", type=float)
    ap.add_argument("--escena")
    args = ap.parse_args()
    trabajo = AQUI / "escenas"
    trabajo.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b, pg = abrir(p)
        lista = escenas(pg)
        if args.cuadros:
            (AQUI / "cuadros").mkdir(exist_ok=True)
            for t in args.cuadros:
                pg.evaluate(f"pintar({t})")
                pg.screenshot(path=str(AQUI / "cuadros" / f"t{t:05.1f}.png"))
            b.close()
            return
        inicio = 0.0
        for nombre, dur in lista:
            destino = trabajo / f"{nombre}.mp4"
            if not args.escena or args.escena == nombre:
                print(f"Escena {nombre} ({dur} s)…", flush=True)
                render_escena(pg, inicio, dur, destino)
            inicio += dur
        b.close()
    lista_txt = trabajo / "lista.txt"
    lista_txt.write_text("".join(f"file '{n}.mp4'\n" for n, _ in lista), encoding="utf-8")
    mudo = trabajo / "mudo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista_txt),
                    "-c", "copy", str(mudo)], check=True)
    musica = AQUI / "musica.wav"
    if not musica.exists():
        subprocess.run([sys.executable, str(AQUI / "musica.py")], check=True)
    final = RAIZ / "video-1min.mp4"
    final.parent.mkdir(exist_ok=True)
    tmp = final.with_name("video-1min.tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mudo), "-i", str(musica), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(tmp)],
                   check=True)
    shutil.move(tmp, final)
    print(f"Listo: {final} ({final.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
