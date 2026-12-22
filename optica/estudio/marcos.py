"""Imágenes de los marcos de ejemplo: cada uno se modela aquí a partir de su forma, material y color.

No reproducen el diseño de ninguna marca. Cuando la óptica entregue sus fotos, se reemplazan con el mismo nombre.
Uso (necesita `pip install bpy shapely pillow`):
  python3 optica/estudio/marcos.py            # todos -> optica/marcos/<id>.webp y <id>-f.webp (de frente, para el probador)
  python3 optica/estudio/marcos.py cocora     # solo uno
"""
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from PIL import Image
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

RAIZ = Path(__file__).resolve().parents[1]
MUESTRAS, ESCALA = int(os.environ.get("MUESTRAS", 28)), float(os.environ.get("ESCALA", 1))
CURVA = .011  # la leve curva del frente

# color: (hex, transparencia del acetato)
COLORES = {
    "negro": ("#121214", 0), "carey": ("carey", .12), "carey oscuro": ("carey2", .08), "vino": ("#5A0F26", .15),
    "verde botella": ("#1F4A38", .55), "gris humo": ("#8E959B", .72), "rosa cuarzo": ("#E7A9A6", .7),
    "azul noche": ("#152A4E", .3), "miel": ("#C77A22", .62), "cristal": ("#F3F4F2", .85), "azul": ("#1C4E8C", 0),
    "dorado": ("#D9B062", 0), "plata": ("#D5D8DC", 0), "oro rosa": ("#DDA08A", 0), "grafito": ("#4A4E55", 0),
}


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def material(color, metal=False):
    h, trans = COLORES[color]
    m = bpy.data.materials.new(color)
    m.use_nodes = True
    n, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    e = b.inputs
    e["Roughness"].default_value, e["Metallic"].default_value = (.2, 1) if metal else (.13, 0)
    e["Transmission Weight"].default_value = 0 if metal else trans
    e["IOR"].default_value = 1.49
    e["Coat Weight"].default_value = 0 if metal else .5
    if h.startswith("carey"):
        t = n.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = 1.05, 3, 1.5
        r = n.nodes.new("ShaderNodeValToRGB")
        tonos = [(.36, "#1B0E07"), (.47, "#4A2410"), (.56, "#A4601F"), (.68, "#D3933F")] if h == "carey" else \
                [(.42, "#0F0906"), (.55, "#2E170B"), (.66, "#6E3B14"), (.76, "#9C5F22")]
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = tonos[0][0], rgb(tonos[0][1])
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = tonos[-1][0], rgb(tonos[-1][1])
        for p, c in tonos[1:-1]:
            r.color_ramp.elements.new(p).color = rgb(c)
        co = n.nodes.new("ShaderNodeTexCoord")
        n.links.new(co.outputs["Object"], t.inputs["Vector"])
        n.links.new(t.outputs["Fac"], r.inputs["Fac"])
        n.links.new(r.outputs["Color"], e["Base Color"])
    else:
        e["Base Color"].default_value = rgb(h)
    return m


def cristal():
    """La lente de muestra: casi invisible, con un reflejo suave."""
    m = bpy.data.materials.new("lente")
    m.use_nodes = True
    n = m.node_tree
    sal = n.nodes["Material Output"]
    a, g, x, f = (n.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeMixShader", "ShaderNodeFresnel"))
    g.inputs["Roughness"].default_value = .03
    f.inputs["IOR"].default_value = 1.16
    n.links.new(f.outputs[0], x.inputs[0]); n.links.new(a.outputs[0], x.inputs[1]); n.links.new(g.outputs[0], x.inputs[2])
    n.links.new(x.outputs[0], sal.inputs[0])
    return m


def canto():
    m = bpy.data.materials.new("canto")
    m.use_nodes = True
    e = m.node_tree.nodes["Principled BSDF"].inputs
    e["Base Color"].default_value, e["Roughness"].default_value = rgb("#8FA0A8"), .1
    e["Transmission Weight"].default_value, e["Alpha"].default_value = .4, .75
    return m


# ---------------------------------------------------------------- formas de la lente (lado derecho de la imagen: +x es la sien)
def suave_cerrada(p, n=16):
    out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                   + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out


def supere(n, N=160):
    s = lambda v, e: math.copysign(abs(v) ** (2 / e), v)
    return [(s(math.cos(2 * math.pi * i / N), n), s(math.sin(2 * math.pi * i / N), n)) for i in range(N)]


FORMAS = {  # puntos entre -1 y 1, y la proporción alto/ancho
    "redondo": (supere(2.05), .94), "ovalado": (supere(2.15), .74),
    "rectangular": (suave_cerrada([(-.96, .45), (-.84, .88), (0, .98), (.8, .96), (1, .66), (.97, 0), (.85, -.72), (.45, -.98), (-.35, -.98), (-.78, -.76), (-.95, -.1)]), .62),
    "cuadrado": (suave_cerrada([(-.96, .5), (-.8, .9), (-.1, .98), (.72, .97), (1, .7), (.97, .05), (.8, -.66), (.36, -.98), (-.22, -.98), (-.68, -.74), (-.92, -.08)]), .8),
    "aviador": (suave_cerrada([(-.86, .7), (-.35, .92), (.4, .95), (.93, .72), (1, .1), (.82, -.6), (.24, -1), (-.38, -.88), (-.8, -.26), (-.92, .28)]), .86),
    "ojo de gato": (suave_cerrada([(-.92, .38), (-.5, .74), (.25, .9), (.93, 1), (1, .62), (.86, -.1), (.5, -.78), (-.15, -.97), (-.72, -.66), (-.97, -.08)]), .74),
    "mariposa": (suave_cerrada([(-.86, .52), (-.35, .86), (.42, .98), (.95, .86), (1, .3), (.92, -.45), (.52, -.93), (-.18, -.95), (-.74, -.55), (-.9, .02)]), .84),
    "hexagonal": (None, .88),
}


def lente(forma, w):
    if forma == "hexagonal":
        p = Polygon([(-.98, 0), (-.56, .98), (.56, .98), (.98, 0), (.56, -.98), (-.56, -.98)])
        h = FORMAS[forma][1]
        p = Polygon([(x * w / 2, y * w * h / 2) for x, y in p.exterior.coords])
        return p.buffer(-.42).buffer(.42, quad_segs=16), h * w
    pts, h = FORMAS["cuadrado" if forma == "ceja" else forma]
    return Polygon([(x * w / 2, y * w * h / 2) for x, y in pts]).buffer(0), h * w


def nasal(l, z):
    """Dónde está el borde del lente del lado de la nariz, a esa altura."""
    c = l.intersection(LineString([(0, z), (20, z)]))
    return c.bounds[0] if not c.is_empty else l.bounds[0]


def mover(p, dx, esp=1):
    from shapely.affinity import scale, translate
    return translate(scale(p, esp, 1, origin=(0, 0)), dx)


# ---------------------------------------------------------------- de contorno a sólido
def poner(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


def enlazar(nombre, datos, m):
    o = bpy.data.objects.new(nombre, datos)
    bpy.context.collection.objects.link(o)
    return poner(o, m)


def a_malla(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    n = bpy.data.objects.new(o.name, me)
    bpy.context.collection.objects.link(n)
    bpy.data.objects.remove(o)
    return n


def lamina(poli, grueso, m, bisel=.07, y=0.0):
    """Extruye un contorno, lo pone de pie y le da la curva del frente."""
    c = bpy.data.curves.new("l", "CURVE")
    c.dimensions, c.fill_mode, c.extrude = "2D", "BOTH", max(.001, grueso / 2 - bisel)
    c.bevel_depth, c.bevel_resolution, c.offset = bisel, 5, -bisel
    for g in (poli.geoms if hasattr(poli, "geoms") else [poli]):
        for anillo in [g.exterior, *g.interiors]:
            q = list(anillo.simplify(.002).segmentize(.07).coords)[:-1]
            s = c.splines.new("POLY")
            s.points.add(len(q) - 1)
            for a, b in zip(s.points, q):
                a.co = (b[0], b[1], 0, 1)
            s.use_cyclic_u = True
    o = a_malla(enlazar("l", c, m))
    for v in o.data.vertices:
        x, z, p = v.co
        v.co = (x, y - p + CURVA * x * x, z)
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.data.set_sharp_from_angle(angle=math.radians(38))
    return o


def alambre(pts, r, m, cerrado=False, curva=True, plano=1.0):
    c = bpy.data.curves.new("a", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 8, True
    s = c.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        x, y, z = q
        p.co = (x, y + (CURVA * x * x if curva else 0), z, 1)
    s.use_cyclic_u, s.use_smooth = cerrado, True
    return enlazar("a", c, m)


def bola(loc, esc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, rotation=rot, segments=40, ring_count=20)
    o = bpy.context.object
    o.scale = esc
    bpy.ops.object.shade_smooth()
    return poner(o, m)


def bezier(a, b, c, d, n=24):
    return [tuple((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i] + 3 * (1 - t) * t * t * c[i] + t ** 3 * d[i]
                  for i in range(len(a))) for t in (k / n for k in range(n + 1))]


def varilla(lado, x, z, largo, m, alto, ancho, y0):
    """La patilla: sale recta de la bisagra y baja detrás de la oreja."""
    c = bpy.data.curves.new("v", "CURVE")
    c.dimensions, c.use_fill_caps, c.twist_mode = "3D", True, "Z_UP"
    forma = bpy.data.curves.new("f", "CURVE")
    forma.dimensions = "2D"
    q = list(box(-ancho / 2, -alto / 2, ancho / 2, alto / 2).buffer(-ancho * .42).buffer(ancho * .42, quad_segs=6).exterior.coords)[:-1]
    s = forma.splines.new("POLY")
    s.points.add(len(q) - 1)
    for a, b in zip(s.points, q):
        a.co = (*b, 0, 1)
    s.use_cyclic_u = True
    of = bpy.data.objects.new("f", forma)
    bpy.context.collection.objects.link(of)
    of.hide_render = True
    c.bevel_mode, c.bevel_object = "OBJECT", of
    recta = [(x + lado * .18 * math.sin(math.pi * t), y0 + t * largo * .68, z) for t in (k / 20 for k in range(21))]
    fin = bezier((x, y0 + largo * .68, z), (x, y0 + largo * .8, z - .02), (x - lado * .1, y0 + largo * .88, z - .8), (x - lado * .3, y0 + largo * .97, z - 2.6))
    pts = recta + fin[1:]
    s = c.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(s.points, pts)):
        p.co = (*q, 1)
        p.radius = 1.12 - .32 * math.sin(math.pi * min(1, i / 30)) if i < 30 else 1.05
    s.use_smooth = True
    return enlazar("v", c, m)


def plaquetas(l, h, m, met):
    z = -h * .02
    n = nasal(l, z)
    for s in (-1, 1):
        x = s * (n - .2)
        alambre([(s * (n - .02), .02, z), (s * (n - .02), .34, z + .06), (s * (n - .1), .48, z - .02), (x, .5, z - .16)], .03, met, curva=False)
        bola((x, .5, z - .24), (.08, .16, .34), m, (0, s * -.3, s * .5))


# ---------------------------------------------------------------- los marcos
def armar(p, varillas=True):
    w, puente, largo = (v / 10 for v in p["medidas"])
    forma, mat = p["forma"], p["material"]
    L, h = lente(forma, w)
    cx = w / 2 + puente / 2
    der, izq = mover(L, cx), mover(L, -cx, -1)
    vid = cristal()
    metal = mat in ("metal", "titanio", "al aire")
    borde = cx + w / 2
    zb = h * (.34 if forma not in ("redondo", "ovalado", "hexagonal") else .16)  # altura de la bisagra
    if forma == "ojo de gato":
        zb = h * .4
    pads = material("cristal")

    if not metal:  # acetato, flexible y ceja: una sola pieza
        col = material(p["color"])
        g = {"acetato": .42, "flexible": .3, "combinado": .4}[mat]
        r = {"acetato": .37, "flexible": .24, "combinado": .3}[mat]
        if p.get("grueso"):
            r = p["grueso"] / 10
        fuera = [x.buffer(r, quad_segs=24) for x in (der, izq)]
        zp = h * (.2 if forma in ("redondo", "ovalado", "hexagonal") else .27)
        arco = bezier((-puente / 2 - .28, zp - .1), (-puente * .22, zp + .34), (puente * .22, zp + .34), (puente / 2 + .28, zp - .1))
        pte = LineString(arco).buffer(.27 if mat == "acetato" else .2, cap_style="flat")
        orejas = [box(min(a, b), zb - .24, max(a, b), zb + .26) for a, b in ((borde - .5, borde + r + .2), (-borde + .5, -borde - r - .2))]
        if mat == "combinado":  # ceja de acetato y aro de metal
            met = material(p["metal"], True)
            corte = box(-20, h * .13, 20, 20)
            cejas = unary_union([f.intersection(corte).difference(l.buffer(-.02)) for f, l in zip(fuera, (der, izq))] + orejas)
            cejas = cejas.buffer(.1).buffer(-.2).buffer(.1)
            lamina(cejas, g, col, .07)
            for l in (der, izq):
                alambre([(x, 0, z) for x, z in l.buffer(.03).exterior.segmentize(.08).coords[:-1]], .055, met, True)
            alambre([(x, -.02, z + .08) for x, z in arco], .085, met)
            plaquetas(der, h, pads, met)
        else:
            f = unary_union(fuera + [pte] + orejas).buffer(.16, quad_segs=12).buffer(-.32, quad_segs=12).buffer(.16, quad_segs=12)
            f = f.difference(unary_union([der, izq]))
            lamina(f, g, col, .085)
            for s in (-1, 1):  # apoyos de la nariz, de la misma pieza
                bola((s * (puente / 2 + .02), .3, -h * .1), (.1, .2, .4), col, (0, s * -.25, s * .35))
        remache = material(p.get("metal", "plata"), True)
        for s in (-1, 1):
            for dz in (-.1, .1):
                bola((s * (borde + r - .02), -g / 2 + CURVA * borde ** 2 + .005, zb + dz * .7), (.045, .02, .045), remache)
        if varillas:
            for s in (-1, 1):
                varilla(s, s * (borde + r + .02), zb, largo, col, .62 if mat == "acetato" else .46, .3 if mat == "acetato" else .2, CURVA * borde ** 2 + .1)
    else:
        met = material(p["color"], True)
        punta = material(p.get("puntas", "negro"))
        if mat != "al aire":
            for l in (der, izq):
                alambre([(x, 0, z) for x, z in l.buffer(.03).exterior.segmentize(.07).coords[:-1]], p.get("grueso", .75) / 10, met, True)
        zp = h * .2
        n = nasal(der, zp - .1) - .02
        alambre([(x, -.03, z) for x, z in bezier((-n, zp - .1), (-n * .55, zp + .3), (n * .55, zp + .3), (n, zp - .1))], .075, met)
        if forma == "aviador":
            a = nasal(der, h * .4) + .1
            alambre([(x, -.03, z) for x, z in bezier((-a, h * .41), (-a * .5, h * .44), (a * .5, h * .44), (a, h * .41))], .07, met)
        plaquetas(der, h, pads, met)
        for s in (-1, 1):
            if mat == "al aire":
                for x in (cx - w / 2 + .28, cx + w / 2 - .28):
                    bola((s * x, -.08 + CURVA * x * x, zp - .1 if x < cx else zb), (.09, .05, .09), met)
                alambre([(s * (n - .04), -.05, zp - .1), (s * (cx - w / 2 + .28), -.05, zp - .1)], .05, met)
                alambre([(s * (cx + w / 2 - .28), -.05, zb), (s * (borde + .2), -.05, zb)], .055, met)
            alambre([(s * (borde - .02), -.02, zb), (s * (borde + .16), -.02, zb), (s * (borde + .26), .12, zb), (s * (borde + .27), .3, zb)], .085, met)
        if varillas:
            for s in (-1, 1):
                varilla(s, s * (borde + .27), zb, largo, met, .26, .1, CURVA * borde ** 2 + .2)
                x, y0 = s * (borde + .27), CURVA * borde ** 2 + .2
                fin = bezier((x, y0 + largo * .68, zb), (x, y0 + largo * .8, zb - .02), (x - s * .1, y0 + largo * .88, zb - .8), (x - s * .3, y0 + largo * .97, zb - 2.6))
                alambre(fin[5:], .16, punta, curva=False)
    for l in (der, izq):
        if varillas:
            lamina(l.buffer(.01), .16, vid, .02)
        if mat == "al aire":  # sin aro, lo que se ve es el canto del lente
            alambre([(x, 0, z) for x, z in l.exterior.segmentize(.07).coords[:-1]], .05, canto(), True)
    return h, borde


def escena(vista):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = MUESTRAS, True, 6
    s.cycles.transparent_max_bounces = 12
    s.render.film_transparent = vista == "frente"
    s.render.resolution_percentage = int(100 * ESCALA)
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    s.view_settings.view_transform = "Standard"
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .75
    for loc, tam, pot in (((-9, -13, 15), (12, 5), 1500), ((13, -7, 9), (3, 11), 800), ((0, 16, 12), (18, 4), 900)):
        l = bpy.data.lights.new("l", "AREA")
        l.shape, l.size, l.size_y, l.energy = "RECTANGLE", *tam, pot
        o = bpy.data.objects.new("l", l)
        o.location = loc
        o.rotation_euler = (Vector((0, 2, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(o)
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    s.camera = o
    if vista == "frente":
        c.type, c.ortho_scale = "ORTHO", 16
        o.location, o.rotation_euler = (0, -40, 0), (math.pi / 2, 0, 0)
        s.render.resolution_x, s.render.resolution_y = 1000, 440
    else:
        c.lens, s.render.resolution_x, s.render.resolution_y = 80, 960, 640
        o.rotation_euler = Vector((12.5, 37, -14)).to_track_quat("-Z", "Y").to_euler()
        dg = bpy.context.evaluated_depsgraph_get()
        pts = [k for b in s.objects if b.type in ("MESH", "CURVE") and not b.hide_render for e in b.evaluated_get(dg).bound_box for k in b.matrix_world @ Vector(e)]
        o.location, _ = o.camera_fit_coords(dg, pts)
        o.location += o.rotation_euler.to_matrix() @ Vector((0, 0, 7))


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hacer(p):
    for vista in ("tres", "frente"):
        limpiar()
        h, _ = armar(p, vista == "tres")
        escena(vista)
        if vista == "tres":  # fondo de estudio, claro y continuo
            bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -h / 2 - .45))
            f = bpy.data.materials.new("fondo")
            f.use_nodes = True
            f.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.86, .845, .85, 1)
            f.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
            poner(bpy.context.object, f)
        tmp = f"/tmp/{p['id']}-{vista}.png"
        bpy.context.scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = Image.open(tmp)
        (im if vista == "frente" else im.convert("RGB")).save(Path(os.environ.get("SALIDA", RAIZ / "marcos")) / f"{p['id']}{'-f' if vista == 'frente' else ''}.webp", quality=86, method=5)


if __name__ == "__main__":
    ps = json.loads((RAIZ / "catalogo.json").read_text(encoding="utf-8"))["productos"]
    solo = [a for a in sys.argv[1:] if not a.startswith("-")]
    for p in ps:
        if not solo or p["id"] in solo:
            hacer(p)
            print("listo", p["id"], flush=True)
