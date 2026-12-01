"""Versión 3: lo que se propone además de las 3 opciones. Todo lo decide el código, nunca el modelo.

- alternativa_en_presupuesto(): si nada de lo pedido cabe en el presupuesto, busca lo más parecido que sí cabe,
  soltando una condición a la vez (primero el color, al final la marca), y dice qué cambió.
- cuota_mensual(): si la opción más cercana tiene cuotas sin interés, cuánto quedaría al mes. Nunca crédito con
  interés: ese tendría que mostrarse con su tasa efectiva anual y el total a pagar.
- complementos(): hasta dos accesorios compatibles con la opción elegida (una funda del mismo modelo, un soporte para
  ese tamaño de televisor). Si ninguno es compatible, no se propone nada.

Las alternativas y los complementos pasan por las mismas reglas que las opciones: productos nuevos, vendedores
confiables, sin instrucciones escondidas y, si la persona puso fecha, que lleguen a tiempo.
"""

import re

from .catalogo import armar_consulta
from .reglas import canon_marca, con_totales, decidir, revisar
from .texto import normalizar

MAX_COMPLEMENTOS = 2

# Qué se suelta, en orden, cuando nada cabe en el presupuesto, y cómo se le dice a la persona («Si te sirve …»)
RELAJAR = [
    ("color", "en otro color"),
    ("edicion", "otra edición"),
    ("almacenamiento_gb", "con menos almacenamiento"),
    ("ram_gb", "con menos RAM"),
    ("pulgadas", "de otro tamaño"),
    ("litros", "de otra capacidad"),
    ("kilos", "de otra capacidad"),
    ("potencia_w", "de otra potencia"),
    ("modelo", "otro modelo"),
    ("marca", "otra marca"),
]

# Por cada tipo de producto: (tipo de accesorio, regla de compatibilidad, búsqueda, cómo se nombra)
# Reglas: «modelo» = el accesorio nombra exactamente el mismo modelo; «marca» = misma marca;
# «tamaño» = el rango de pulgadas del accesorio incluye el del producto; «general» = sirve para cualquiera.
COMPLEMENTOS = {
    "MCO-CELLPHONES": [("MCO-CELLPHONE_CASES", "modelo", "funda {modelo}", "funda"),
                       ("MCO-SCREEN_PROTECTORS", "modelo", "vidrio templado {modelo}", "vidrio templado"),
                       ("MCO-CELLPHONE_CHARGERS", "marca", "cargador {marca}", "cargador")],
    "MCO-TABLETS": [("MCO-TABLET_CASES", "modelo", "funda {modelo}", "funda")],
    "MCO-EBOOK_READERS": [("MCO-EBOOK_CASES", "modelo", "funda {modelo}", "funda")],
    "MCO-HEADPHONES": [("MCO-HEADPHONE_CASES", "modelo", "estuche {modelo}", "estuche")],
    "MCO-SMARTBANDS": [("MCO-WATCH_STRAPS", "modelo", "pulsos {modelo}", "pulsos de repuesto")],
    "MCO-TELEVISIONS": [("MCO-TV_MOUNTS", "tamaño", "soporte pared televisor", "soporte de pared")],
    "MCO-MONITORS": [("MCO-MONITOR_MOUNTS", "tamaño", "brazo soporte monitor", "brazo para monitor")],
    "MCO-AIR_FRYERS": [("MCO-AIR_FRYER_ACCESSORIES", "general", "moldes silicona freidora", "moldes de silicona")],
    "MCO-DRILLS": [("MCO-DRILL_BITS", "general", "brocas taladro", "juego de brocas")],
    "MCO-OFFICE_CHAIRS": [("MCO-LUMBAR_CUSHIONS", "general", "cojin lumbar silla", "cojín lumbar")],
    "MCO-REFRIGERATORS": [("MCO-REFRIGERATOR_ACCESSORIES", "general", "organizador nevera", "organizador para nevera")],
    "MCO-MEMORY_CARDS": [("MCO-MEMORY_ADAPTERS", "general", "adaptador micro sd", "adaptador de microSD a SD")],
    "MCO-GAME_CONSOLES": [("MCO-GAMEPADS", "marca", "control {marca}", "control adicional"),
                          ("MCO-CONSOLE_ACCESSORIES", "modelo", "lector discos {modelo}", "lector de discos")],
}

# Lo que puede seguir al nombre del modelo en el título de un accesorio sin cambiar de modelo:
# capacidad («256 GB»), cantidad («x3»), colores. Cualquier otra palabra («Ultra», «Pro», «Paperwhite») es otro modelo.
NEUTRAS = {"gb", "tb", "negro", "negra", "blanco", "blanca", "azul", "gris", "plateado", "plateada", "dorado",
           "dorada", "rosado", "rosada", "verde", "morado", "morada", "rojo", "roja", "transparente", "de", "con", "y"}


def fichas(texto):
    """Palabras de un nombre, con el «+» como palabra aparte: 'Galaxy S26+' -> ['galaxy', 's26', '+']."""
    return re.findall(r"[a-z0-9]+|\+", normalizar(texto).replace("plus", "+"))


def nombra_el_modelo(titulo, producto):
    """¿El título del accesorio nombra exactamente el modelo del producto? 'Funda Galaxy S26 256 GB' sirve para el
    Galaxy S26, pero no para el S26+ ni para el S26 Ultra."""
    modelo = fichas(producto.get("modelo") or "")
    if not modelo:
        return False
    propias = set(fichas(producto.get("color") or "")) | set(fichas(producto.get("edicion") or ""))
    titulo = fichas(titulo)
    for i in range(len(titulo) - len(modelo) + 1):
        if titulo[i:i + len(modelo)] != modelo:
            continue
        siguiente = titulo[i + len(modelo)] if i + len(modelo) < len(titulo) else None
        if (siguiente is None or siguiente[0].isdigit() or re.fullmatch(r"x\d+", siguiente)
                or siguiente in NEUTRAS or siguiente in propias):
            return True
    return False


def rango_de_pulgadas(accesorio):
    """'Soporte 32-55' -> (32, 55). Se lee del modelo del accesorio, no del texto libre del vendedor."""
    numeros = [int(n) for n in re.findall(r"\d+", accesorio.get("modelo") or "")]
    return (min(numeros), max(numeros)) if len(numeros) >= 2 else None


def es_compatible(accesorio, producto, regla):
    if regla == "general":
        return True
    if regla == "marca":
        return bool(accesorio.get("marca") and producto.get("marca")
                    and canon_marca(accesorio["marca"]) == canon_marca(producto["marca"]))
    if regla == "tamaño":
        rango = rango_de_pulgadas(accesorio)
        return bool(rango and producto.get("pulgadas") and rango[0] <= producto["pulgadas"] <= rango[1])
    if regla == "modelo":
        return nombra_el_modelo(accesorio.get("titulo") or "", producto)
    return False


def nombre_del_complemento(accesorio, producto, regla, sustantivo):
    """Un nombre armado con atributos, nunca con el título del vendedor: 'funda para Galaxy S26'."""
    marca = accesorio.get("marca") if accesorio.get("marca") and normalizar(accesorio["marca"]) != "generica" else None
    if regla == "modelo":
        return f"{sustantivo} para {producto['modelo']}"
    if regla == "marca":
        return f"{sustantivo} {marca or ''} {accesorio.get('modelo') or ''}".replace("  ", " ").strip()
    if regla == "tamaño":
        desde, hasta = rango_de_pulgadas(accesorio)
        return f"{sustantivo} de {desde} a {hasta} pulgadas"
    return f"{sustantivo} {marca}" if marca else sustantivo


ARTICULO = {"funda": "una", "pulsos de repuesto": "unos", "moldes de silicona": "unos"}  # el resto lleva «un»


def complementos(elegida, pedido, catalogo, ciudad, hoy, maximo=MAX_COMPLEMENTOS):
    """Hasta 'maximo' accesorios compatibles con la opción elegida, el de menor precio total de cada tipo."""
    elegidos = []
    for dominio, regla, plantilla, sustantivo in COMPLEMENTOS.get(elegida.get("dominio"), []):
        if len(elegidos) >= maximo:
            break
        consulta = plantilla.format(modelo=elegida.get("modelo") or "", marca=elegida.get("marca") or "").strip()
        reglas_del_accesorio = {"fecha_limite": pedido.get("fecha_limite")}  # sin producto ni presupuesto
        candidatos = []
        for pub in catalogo.buscar(consulta):
            if pub.get("dominio") != dominio or not es_compatible(pub, elegida, regla):
                continue
            motivo, _ = revisar(pub, reglas_del_accesorio, ciudad, hoy)
            if motivo is None:
                candidatos.append(con_totales(pub, ciudad, hoy))
        if candidatos:
            mejor = min(candidatos, key=lambda o: (o["total"], o["id"]))
            nombre = nombre_del_complemento(mejor, elegida, regla, sustantivo)
            elegidos.append({**mejor, "nombre_complemento": nombre, "regla": regla,
                             "nombre_complemento_en_frase": f"{ARTICULO.get(sustantivo, 'un')} {nombre}"})
    return elegidos


def distinto(campo, pedido, opcion):
    """¿La opción encontrada es distinta de lo pedido en ese campo? Si no lo es, no hace falta decirlo."""
    pedido_valor, valor = pedido.get(campo), opcion.get(campo)
    if campo == "marca":
        return canon_marca(pedido_valor or "") != canon_marca(valor or "")
    if campo in ("color", "edicion", "modelo"):
        return normalizar(pedido_valor or "") != normalizar(valor or "")
    return pedido_valor != valor


def alternativa_en_presupuesto(pedido, catalogo, hoy, ciudad_por_defecto):
    """Si nada de lo pedido cabe en el presupuesto: lo más parecido que sí cabe, y qué cambia frente a lo pedido.
    Suelta una condición a la vez, en el orden de RELAJAR, y para en la primera búsqueda que deja opciones."""
    if not pedido.get("presupuesto_max") or not pedido.get("producto"):
        return None
    relajado, soltados = dict(pedido), []
    for campo, _ in RELAJAR:
        if relajado.get(campo) in (None, ""):
            continue
        relajado[campo] = None
        soltados.append(campo)
        decision = decidir(relajado, catalogo.buscar(armar_consulta(relajado)), hoy, ciudad_por_defecto)
        if decision["situacion"] == "recomendar":
            opcion = decision["opciones"][0]
            frases = dict(RELAJAR)
            cambia = [frases[c] for c in soltados if distinto(c, pedido, opcion)]
            return {"opcion": opcion, "cambia": cambia} if cambia else None
    return None


def cuota_mensual(opcion):
    """Cuánto quedaría al mes con las cuotas sin interés de la publicación (sin interés: total entre cuotas)."""
    if not opcion or not opcion.get("cuotas"):
        return None
    return round(opcion["total"] / opcion["cuotas"])


def enriquecer(decision, pedido, catalogo, hoy, ciudad_por_defecto):
    """Agrega a la decisión la alternativa (si nada cabe) o los complementos (si hay recomendación)."""
    decision["alternativa"], decision["complementos"] = None, []
    if decision["situacion"] == "fuera_de_presupuesto":
        decision["alternativa"] = alternativa_en_presupuesto(pedido, catalogo, hoy, ciudad_por_defecto)
    elif decision["situacion"] == "recomendar" and decision["opciones"]:
        decision["complementos"] = complementos(decision["opciones"][0], pedido, catalogo, decision["ciudad"], hoy)
    return decision
