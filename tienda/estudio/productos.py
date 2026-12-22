"""Imágenes de referencia del catálogo: cada producto se modela y se renderiza aquí, sin fotos de terceros.

Uso (necesita `pip install bpy pillow`, que trae Blender como módulo de Python):
  python3 tienda/estudio/productos.py            # todos -> tienda/productos/<id>.webp, con fondo transparente
  python3 tienda/estudio/productos.py licuadora  # solo uno
Cuando haya bodega aliada, estas imágenes se reemplazan por las fotos reales del proveedor, con el mismo nombre.
"""
import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SALIDA = Path(__file__).resolve().parents[1] / "productos"
LADO, MUESTRAS = int(os.environ.get("LADO", 800)), int(os.environ.get("MUESTRAS", 48))
BERRY, CREMA, MANGO, SALVIA = "#A1185F", "#F3ECE2", "#F0A21B", "#8FA58F"
GRAFITO, BLANCO, CIELO, MADERA = "#2B2D33", "#F4F4F3", "#8CC5DD", "#B98352"


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(color, rug=.38, metal=0.0, vidrio=0.0, luz=0.0, capa=0.0):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value = rgb(color)
    b["Roughness"].default_value = rug
    b["Metallic"].default_value = metal
    b["Transmission Weight"].default_value = vidrio
    b["Coat Weight"].default_value = capa
    b["IOR"].default_value = 1.25 if vidrio else 1.45
    if luz:
        b["Emission Color"].default_value = rgb(color)
        b["Emission Strength"].default_value = luz
    if vidrio:  # la luz atraviesa el vidrio sin sombra oscura: deja ver lo que hay adentro
        t = m.node_tree
        lp, tr, mx = (t.nodes.new(f"ShaderNode{x}") for x in ("LightPath", "BsdfTransparent", "MixShader"))
        t.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        t.links.new(t.nodes["Principled BSDF"].outputs[0], mx.inputs[1])
        t.links.new(tr.outputs[0], mx.inputs[2])
        t.links.new(mx.outputs[0], t.nodes["Material Output"].inputs[0])
    return m


def _poner(o, m, bisel=0.0, seg=5):
    o.data.materials.append(m)
    if bisel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bisel, seg, "ANGLE", .6
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.shade_smooth()
    if bisel:
        w = o.modifiers.new("w", "WEIGHTED_NORMAL")
        w.keep_sharp = False
    o.select_set(False)
    return o


def cil(r, h, loc, m, bisel=.03, rot=(0, 0, 0), r2=None, v=96):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=v)
    return _poner(bpy.context.object, m, bisel)


def caja(t, loc, m, bisel=.06, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = t
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _poner(o, m, bisel, 8)


def bola(r, loc, m, esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=64, ring_count=32)
    o = bpy.context.object
    o.scale = esc
    return _poner(o, m)


def aro(R, r, loc, m, rot=(0, 0, 0), esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=128, minor_segments=32)
    o = bpy.context.object
    o.scale = esc
    return _poner(o, m)


def suave(pts, n=10):
    """Curva Catmull-Rom por los puntos del perfil, para que el torno salga sin quiebres."""
    if n < 2:
        return pts
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * p[i][j] + (p[i + 1][j] - p[i - 1][j]) * t
                                   + (2 * p[i - 1][j] - 5 * p[i][j] + 4 * p[i + 1][j] - p[i + 2][j]) * t * t
                                   + (3 * p[i][j] - p[i - 1][j] - 3 * p[i + 1][j] + p[i + 2][j]) * t ** 3)
                             for j in (0, 1)))
    return out + [pts[-1]]


def torno(perfil, m, loc=(0, 0, 0), rot=(0, 0, 0), n=10, v=128, grosor=0.0):
    """Sólido de revolución: perfil = [(radio, altura), ...] de abajo hacia arriba."""
    pf = suave(perfil, n)
    verts, caras = [], []
    for r, z in pf:
        verts += [(max(r, 1e-4) * math.cos(2 * math.pi * i / v), max(r, 1e-4) * math.sin(2 * math.pi * i / v), z)
                  for i in range(v)]
    for a in range(len(pf) - 1):
        for i in range(v):
            j = (i + 1) % v
            caras.append((a * v + i, a * v + j, (a + 1) * v + j, (a + 1) * v + i))
    me = bpy.data.meshes.new("t")
    me.from_pydata(verts, [], caras)
    o = bpy.data.objects.new("t", me)
    o.location, o.rotation_euler = loc, rot
    bpy.context.collection.objects.link(o)
    if grosor:
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness = grosor
    return _poner(o, m)


def tubo(pts, r, m, cerrado=False):
    c = bpy.data.curves.new("c", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 10, True
    s = c.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.use_endpoint_u, s.use_cyclic_u, s.order_u, s.resolution_u = True, cerrado, 4, 16
    o = bpy.data.objects.new("c", c)
    c.materials.append(m)
    bpy.context.collection.objects.link(o)
    return o


def grupo(rot=(0, 0, 0), loc=(0, 0, 0)):
    """Gira o mueve todo lo que hay en escena como una sola pieza."""
    e = bpy.data.objects.new("e", None)
    bpy.context.collection.objects.link(e)
    for o in list(bpy.context.scene.objects):
        if o is not e and o.parent is None:
            o.parent = e
    e.rotation_euler, e.location = rot, loc
    return e


# ---------------------------------------------------------------- los productos
def licuadora():
    b, met = mat(BERRY, .3, capa=.4), mat("#C9CCD1", .25, 1)
    torno([(.02, 0), (.43, 0), (.47, .05), (.47, .72), (.44, .8), (.02, .8)], b, n=1)
    aro(.445, .022, (0, 0, .81), met)
    torno([(.40, .83), (.405, 1.1), (.43, 1.6), (.45, 1.93)], mat("#FFFFFF", .02, vidrio=1), grosor=.028, n=6)
    torno([(.01, .86), (.36, .86), (.375, 1.1), (.395, 1.5), (.01, 1.5)], mat("#E8637A", .35), n=1)
    aro(.33, .05, (0, 0, 1.5), mat("#F6B2BC", .5), esc=(1, 1, .5))
    torno([(.01, 1.9), (.49, 1.9), (.49, 2.08), (.44, 2.16), (.01, 2.16)], b, n=1)
    tubo([(-.3, 0, 2.12), (-.3, 0, 2.42), (0, 0, 2.5), (.3, 0, 2.42), (.3, 0, 2.12)], .05, b)
    cil(.12, .05, (0, -.465, .42), met, .015, (math.pi / 2, 0, 0))
    cil(.075, .05, (0, -.485, .42), mat("#FFFFFF", .3, luz=.8), .01, (math.pi / 2, 0, 0))


def lampara():
    m = mat(MANGO, .32, capa=.5)
    torno([(.01, 0), (.55, 0), (.58, .04), (.55, .1), (.2, .17), (.1, .32), (.085, .7), (.09, 1.15)], m, n=6)
    torno([(.3, 1.02), (.8, 1.06), (.92, 1.14), (.88, 1.4), (.66, 1.66), (.34, 1.78), (.01, 1.8)],
          mat("#FFD48A", .45, luz=.42), n=8)
    aro(.9, .02, (0, 0, 1.12), m)
    cil(.05, .03, (0, -.45, .11), mat("#FFFFFF", .3), .01)


def organizador():
    v, met = mat("#F7FBFC", .03, vidrio=.92), mat("#C9CCD1", .25, 1)
    for z in (.1, 1.05):
        cil(1.0 if z < 1 else .86, .05, (0, 0, z), mat(BLANCO, .3), .02)
        R = 1.0 if z < 1 else .86
        torno([(R, z), (R + .02, z + .24)], v, n=1, grosor=.03)
    cil(.75, .08, (0, 0, .04), mat(GRAFITO, .4), .02)
    cil(.05, 1.5, (0, 0, .8), met, .01)
    bola(.09, (0, 0, 1.6), met)
    random.seed(4)
    tapas = [BERRY, MANGO, SALVIA, GRAFITO, CIELO]
    relleno = ["#B5482E", "#D9A33B", "#6E7F4C", "#8B5A3A", "#D8CDBE"]
    for nivel, (z, R, n, h) in enumerate([(.13, .7, 8, .52), (1.08, .56, 6, .4)]):
        for i in range(n):
            a = 2 * math.pi * i / n + .3 + nivel * .4
            x, y = R * math.cos(a), R * math.sin(a)
            hh = h * random.choice([1, 1, .82])
            cil(.18, hh, (x, y, z + hh / 2), mat("#FFFFFF", .04, vidrio=.9), .03)
            cil(.155, hh * .7, (x, y, z + hh * .38), mat(relleno[(i + nivel) % 5], .8), .02)
            cil(.185, .11, (x, y, z + hh + .05), mat(tapas[(i * 2 + nivel) % 5], .4), .02)


def humidificador():
    cil(.62, .3, (0, 0, .15), mat(MADERA, .55), .03)
    aro(.6, .022, (0, 0, .32), mat("#FFD9A0", .3, luz=3))
    torno([(.6, .34), (.66, .55), (.66, .95), (.52, 1.5), (.3, 1.86), (.17, 1.96), (.14, 1.93), (.12, 1.8)],
          mat(CREMA, .5), n=8)
    aro(.15, .02, (0, 0, 1.95), mat("#C9CCD1", .25, 1))
    cil(.06, .04, (0, -.62, .16), mat(BLANCO, .3), .01, (math.pi / 2, 0, 0))


def cuello():
    b, n = mat(BLANCO, .35, capa=.3), mat(BERRY, .45)
    arco = [(.98 * math.sin(a), -.98 * math.cos(a), 0) for a in
            [math.radians(38 + 284 * i / 19) for i in range(20)]]
    tubo(arco, .19, b)
    tubo([(x * .93, y * .93, z) for x, y, z in arco[4:-4]], .165, n)
    met = mat("#D5D8DC", .22, 1)
    for g in (128, 158, 202, 232):
        a = math.radians(g)
        cil(.12, .09, (.74 * math.sin(a), -.74 * math.cos(a), 0), met, .03, (math.pi / 2, 0, a))
    for s in (-1, 1):
        a = math.radians(180 + s * 142)
        bola(.2, (.98 * math.sin(a), -.98 * math.cos(a), 0), b)
    for k, g in enumerate((56, 66)):
        a = math.radians(g)
        cil(.05, .03, (.98 * math.sin(a), -.98 * math.cos(a), .19), n if k else met, .01)
    grupo((math.radians(58), 0, math.radians(14)), (0, 0, .95))


def pistola():
    g, b, met = mat(GRAFITO, .42), mat(BERRY, .35, capa=.3), mat("#BFC3C9", .25, 1)
    y = (math.pi / 2, 0, 0)
    cil(.36, 1.15, (0, 0, 0), g, .1, y)
    cil(.365, .1, (0, -.42, 0), b, .02, y)
    cil(.13, .3, (0, -.7, 0), met, .02, y)
    bola(.27, (0, -1.0, 0), mat("#55585F", .75))
    cil(.29, .05, (0, .58, 0), mat("#111216", .15), .02, y)
    aro(.22, .018, (0, .61, 0), mat("#FFFFFF", .3, luz=2.5), y)
    cil(.2, 1.35, (0, .12, -.85), g, .07, (math.radians(-6), 0, 0), .175)
    cil(.205, .5, (0, .15, -1.18), b, .04, (math.radians(-6), 0, 0), .19)
    grupo((0, 0, math.radians(-52)), (0, 0, 1.52))


def fuente():
    b = mat(BLANCO, .32, capa=.3)
    torno([(.01, 0), (.84, 0), (.9, .06), (.96, .5), (.98, .8), (.92, .86), (.86, .8)], b, n=5)
    torno([(.9, .5), (.6, .52), (.36, .6), (.01, .62)], b, n=5)
    torno([(.01, .8), (.84, .8)], mat("#8FD0EC", .06), n=1)
    torno([(.38, .6), (.28, .95), (.2, 1.12), (.16, 1.25)], b, n=5)
    torno([(.12, 1.24), (.34, 1.27), (.42, 1.34), (.3, 1.42), (.01, 1.46)], mat(BERRY, .4), n=6)
    for i in range(6):
        a = 2 * math.pi * i / 6 + .26
        p = [(r * math.cos(a), r * math.sin(a), z) for r, z in ((.4, 1.34), (.53, 1.28), (.6, 1.06), (.63, .8))]
        tubo(p, .032, mat("#A9DCF2", .02, vidrio=.7))
    torno([(.962, .28), (.968, .5)], mat("#CFE9F5", .1, vidrio=.5), n=1, grosor=.012)
    cil(.03, .02, (0, -.955, .16), mat("#4CC38A", .3, luz=3), .005, (math.pi / 2, 0, 0))


def cama():
    base, claro = mat("#D9C7B6", .95), mat("#EFE3D6", .95)
    aro(.95, .36, (0, 0, .36), base, esc=(1, 1, .92))
    bola(.86, (0, 0, .2), claro, (1, 1, .3))
    random.seed(7)

    def pelo(n, punto, m, largo):
        verts, caras = [], []
        for _ in range(n):
            p, nor = punto()
            d = (nor + Vector((random.gauss(0, .42), random.gauss(0, .42), random.gauss(-.12, .34)))).normalized()
            lado = d.cross(Vector((random.random() - .5, random.random() - .5, random.random() - .5))).normalized()
            la, i = largo * random.uniform(.6, 1.25), len(verts)
            caida = Vector((0, 0, -la * .28))
            for t, w in ((0, .02), (.5, .015), (1, .002)):
                q = p + d * la * t + caida * t * t
                verts += [q - lado * w, q + lado * w]
            caras += [(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 5, i + 4)]
        me = bpy.data.meshes.new("p")
        me.from_pydata([tuple(v) for v in verts], [], caras)
        o = bpy.data.objects.new("p", me)
        bpy.context.collection.objects.link(o)
        _poner(o, m)

    def dona():
        a, b = random.uniform(0, 2 * math.pi), random.uniform(-.9, 3.9)
        n = Vector((math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)))
        c = Vector((.95 * math.cos(a), .95 * math.sin(a), .36))
        return c + Vector((n.x * .35, n.y * .35, n.z * .33)), n

    def cojin():
        a, r = random.uniform(0, 2 * math.pi), .72 * math.sqrt(random.random())
        return Vector((r * math.cos(a), r * math.sin(a), .2 + .25 * math.sqrt(1 - (r / .86) ** 2))), Vector((0, 0, 1))
    pelo(42000, dona, mat("#E9DACA", .9), .15)
    pelo(15000, cojin, mat("#FBF5EC", .9), .1)


def cepillo():
    b, r = mat(BLANCO, .35, capa=.3), mat(BERRY, .95)
    x = (0, math.pi / 2, 0)
    cil(.3, 1.7, (0, 0, 0), b, .08, x)
    caja((1.36, .4, .4), (0, -.17, .03), mat("#7D1049", .9), .05)
    cil(.255, 1.4, (0, -.085, .03), r, .04, x)
    cil(.17, .3, (0, 0, -.36), b, .04)
    torno([(.13, -1.75), (.19, -1.7), (.2, -1.3), (.155, -.85), (.15, -.45)], b, n=6)
    torno([(.001, -1.79), (.1, -1.78), (.14, -1.74)], b, n=4)
    cil(.07, .05, (0, -.17, -.72), r, .02, (math.pi / 2, 0, 0))
    grupo((math.radians(-14), math.radians(20), math.radians(16)), (0, 0, 1.86))


def aspiradora():
    g, b = mat(GRAFITO, .4), mat(BERRY, .35, capa=.3)
    eje = (math.radians(90), 0, 0)
    torno([(.02, -1.25), (.2, -1.24), (.27, -1.15), (.29, -.6), (.3, 0), (.02, 0)], g, rot=eje, n=5)
    cil(.31, .09, (0, 0, 0), b, .02, eje)
    torno([(.3, .04), (.31, .3), (.29, .62), (.24, .7)], mat("#FFFFFF", .03, vidrio=.94), rot=eje, n=5, grosor=.02)
    cil(.15, .5, (0, -.33, 0), mat("#E9EAEC", .7), .03, eje, .11)
    cil(.25, .12, (0, -.74, 0), g, .03, eje)
    caja((.42, .55, .15), (0, -1.02, 0), g, .05)
    caja((.36, .02, .06), (0, -1.295, 0), mat("#08090B", .9), .008)
    caja((.12, .32, .06), (0, .4, .285), b, .025)
    cil(.035, .02, (0, .72, .28), mat("#4CC38A", .3, luz=3), .005)
    grupo((math.radians(-16), 0, math.radians(-50)), (0, 0, .62))


def inflador():
    g, b = mat(GRAFITO, .42), mat(BERRY, .4)
    caja((.95, .55, 1.75), (0, 0, .9), g, .16)
    caja((.99, .4, .2), (0, 0, .3), b, .07)
    caja((.7, .03, .5), (0, -.275, 1.32), mat("#0B0C10", .12), .06)
    luz = mat("#FFFFFF", .3, luz=2.2)
    seg = {"3": "abgcd", "2": "abged"}
    px = {"a": (0, .13, 1), "b": (.065, .065, 0), "c": (.065, -.065, 0), "d": (0, -.13, 1),
          "e": (-.065, -.065, 0), "g": (0, 0, 1)}
    for k, d in enumerate("32"):
        for s in seg[d]:
            x, z, h = px[s]
            caja((.1, .012, .024) if h else (.024, .012, .1), (-.14 + k * .22 + x, -.295, 1.34 + z), luz, .004)
    caja((.12, .012, .02), (.24, -.295, 1.2), mat(MANGO, .3, luz=2.5), .004)
    for x, m in ((-.2, mat("#D5D8DC", .4)), (0, b), (.2, mat("#D5D8DC", .4))):
        cil(.065, .05, (x, -.28, .82), m, .015, (math.pi / 2, 0, 0))
    ne = mat("#17181C", .5)
    tubo([(.2, 0, 1.72), (.2, 0, 2.1), (.45, .05, 2.36), (.92, .05, 2.2), (.98, 0, 1.5), (.92, -.1, .8),
          (1.02, -.2, .32), (1.3, -.32, .1)], .05, ne)
    cil(.075, .22, (.2, 0, 1.82), b, .02)
    cil(.07, .26, (1.38, -.35, .085), mat("#C9CCD1", .25, 1), .015, (0, math.pi / 2, -.24))


def soporte():
    g, b, met = mat(GRAFITO, .42), mat(BERRY, .4, capa=.3), mat("#C9CCD1", .25, 1)
    cil(.55, .12, (0, 0, .06), g, .04)
    cil(.44, .12, (0, 0, .17), b, .04)
    tubo([(0, .1, .2), (0, .28, .6), (0, .3, .95), (0, .16, 1.24)], .075, met)
    bola(.14, (0, .15, 1.28), g)
    incl = math.radians(78)
    cil(.36, .09, (0, .0, 1.34), g, .03, (incl, 0, 0))
    aro(.29, .02, (0, -.05, 1.35), b, (incl, 0, 0))
    n = len(bpy.context.scene.objects)
    caja((.92, .09, 1.82), (0, 0, 0), mat("#1B1C20", .3), .07)
    caja((.85, .012, 1.74), (0, -.047, 0), mat("#DDE6DF", .3, luz=.1), .05)
    caja((.16, .01, 1.3), (-.12, -.057, -.1), mat("#FFFFFF", .3, luz=.35), .004, (0, math.radians(14), 0))
    caja((.8, .01, .09), (0, -.057, -.5), mat("#FFFFFF", .3, luz=.35), .004, (0, math.radians(6), 0))
    caja((.08, .01, .7), (.25, -.057, -.3), mat("#FFFFFF", .3, luz=.35), .004, (0, math.radians(-4), 0))
    caja((.75, .01, .12), (.02, -.057, .2), mat("#FFFFFF", .3, luz=.35), .004, (0, math.radians(-8), 0))
    caja((.07, .01, .95), (-.13, -.064, -.2), mat(BERRY, .3, luz=.4), .004, (0, math.radians(14), 0))
    cil(.075, .02, (-.02, -.07, .28), mat(BERRY, .3, luz=.4), .005, (math.pi / 2, 0, 0))
    caja((.74, .01, .22), (0, -.066, .7), mat("#1F6B4F", .3, luz=.2), .03)
    e = bpy.data.objects.new("tel", None)
    bpy.context.collection.objects.link(e)
    for o in list(bpy.context.scene.objects)[n:]:
        if o is not e:
            o.parent = e
    e.location, e.rotation_euler = (0, -.12, 1.42), (math.radians(-12), 0, 0)
    grupo((0, 0, math.radians(20)))


PRODUCTOS = {f.__name__: f for f in (licuadora, lampara, organizador, cuello, pistola, humidificador, fuente, cama,
                                     cepillo, aspiradora, inflador, soporte)}


# ---------------------------------------------------------------- el estudio
def estudio(alto=17):
    s = bpy.context.scene
    s.render.resolution_x = s.render.resolution_y = LADO
    pts = []
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in s.objects:
        if o.type in ("MESH", "CURVE"):
            ev = o.evaluated_get(dg)
            vs = ev.to_mesh().vertices
            pts += [ev.matrix_world @ v.co for v in list(vs)[::max(1, len(vs) // 400)]]
            ev.to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    centro, tam = (lo + hi) / 2, (hi - lo).length
    bpy.ops.mesh.primitive_plane_add(size=tam * 14, location=(0, 0, lo.z))
    bpy.context.object.is_shadow_catcher = True
    for loc, e, sz in (((-2.2, -2.4, 3.6), 104, 2.4), ((3.2, -1.6, 2.2), 42, 2.6), ((.4, 3.4, 2.8), 60, 2.4)):
        bpy.ops.object.light_add(type="AREA", location=centro + Vector(loc) * tam * .42)
        L = bpy.context.object
        L.data.energy, L.data.size = e * (tam * .42) ** 2, sz * tam * .42
        L.rotation_euler = (centro - L.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .42
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.lens = 85
    cam.location = centro + Vector((0, -math.cos(math.radians(alto)), math.sin(math.radians(alto)))) * tam * 3
    cam.rotation_euler = (centro - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view as wv
    for _ in range(4):  # acerca la cámara hasta que el producto ocupe el 80 % del cuadro
        q = [wv(s, cam, p) for p in pts]
        ax, bx = min(v.x for v in q), max(v.x for v in q)
        ay, by = min(v.y for v in q), max(v.y for v in q)
        cam.data.shift_x += (ax + bx) / 2 - .5
        cam.data.shift_y += (ay + by) / 2 - .5 - .005
        cam.data.lens *= .82 / max(bx - ax, by - ay)
        bpy.context.view_layer.update()


def guardar(tmp, destino):
    """La sombra se desvanece antes del borde, para que la imagen no deje un recuadro sobre fondos de color."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(tmp).convert("RGBA")).astype("float32")
    n = a.shape[0]
    d = np.minimum(np.arange(n), n - 1 - np.arange(n)) / (n * .16)
    f = np.clip(np.minimum(d[:, None], d[None, :]), 0, 1)
    f = f * f * (3 - 2 * f)
    sombra = (a[..., :3].max(-1) < 14) & (a[..., 3] < 235)
    a[..., 3] = np.where(sombra, a[..., 3] * f * .8, a[..., 3])
    Image.fromarray(a.round().astype("uint8")).save(destino, quality=88, method=6)


def renderizar(nombre):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    PRODUCTOS[nombre]()
    estudio({"cama": 36, "fuente": 27, "soporte": 14, "aspiradora": 24}.get(nombre, 17))
    s.render.engine = "CYCLES"
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = "CPU", MUESTRAS, True
    s.cycles.max_bounces, s.cycles.transparent_max_bounces, s.cycles.caustics_refractive = 8, 8, False
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    tmp = f"/tmp/{nombre}.png"
    s.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    SALIDA.mkdir(exist_ok=True)
    guardar(tmp, SALIDA / f"{nombre}.webp")
    print("listo", nombre, flush=True)


if __name__ == "__main__":
    for n in sys.argv[1:] or PRODUCTOS:
        renderizar(n)
