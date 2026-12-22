"""Arma optica/catalogo.json: los 20 marcos de ejemplo y las reglas de la óptica. Uso: python3 optica/estudio/catalogo.py"""
import json
from pathlib import Path

# id, nombre, forma, material, color, medidas (aro-puente-varilla, mm), peso g, precio, mínimo, inicial, estilo, usos, corto, bueno, ojo, extra
M = [
    ("cocora", "Cocora", "redondo", "acetato", "carey", (48, 21, 145), 27, 569000, 2, 5, "clasico", "diario oficina", "Redondo de acetato carey, clásico y cálido.", "el carey combina con casi cualquier tono de piel y cabello", "al ser redondo, alarga poco una cara que ya es redonda", {}),
    ("barichara", "Barichara", "rectangular", "acetato", "negro", (54, 18, 145), 29, 539000, 2, 6, "sobrio", "oficina computador", "Rectangular negro, sobrio y firme.", "da estructura al rostro y se ve formal", "el negro marca mucho si tus facciones son muy suaves", {}),
    ("chicamocha", "Chicamocha", "aviador", "titanio", "dorado", (57, 15, 145), 17, 739000, 1, 3, "clasico", "diario salir", "Aviador de titanio dorado, muy liviano.", "pesa 17 gramos y el titanio rara vez irrita la piel", "el aro es grande y con fórmulas altas el lente se nota más grueso", {"puntas": "carey oscuro"}),
    ("tayrona", "Tayrona", "ojo de gato", "acetato", "vino", (53, 17, 140), 26, 689000, 2, 5, "llamativo", "diario salir", "Ojo de gato en color vino.", "levanta la mirada y da color sin ser estridente", "la punta alta sobresale en caras muy angostas", {}),
    ("sumapaz", "Sumapaz", "cuadrado", "acetato", "verde botella", (52, 20, 145), 28, 585000, 1, 4, "moderno", "diario salir", "Cuadrado de acetato verde translúcido.", "es distinto sin dejar de ser fácil de combinar", "el color cambia un poco según la luz", {}),
    ("guatape", "Guatapé", "hexagonal", "metal", "dorado", (51, 20, 145), 19, 689000, 1, 4, "moderno", "diario salir", "Hexagonal de metal dorado, aro delgado.", "tiene ángulos suaves que favorecen caras redondas", "el aro es delgado y conviene quitárselo con las dos manos", {"puntas": "negro"}),
    ("leyva", "Villa de Leyva", "redondo", "metal", "plata", (49, 21, 145), 18, 809000, 1, 4, "clasico", "diario oficina", "Redondo de metal plateado, discreto.", "casi no se siente puesto y deja ver el rostro", "con fórmulas muy altas el borde del lente queda a la vista", {"puntas": "grafito"}),
    ("nevado", "Nevado", "rectangular", "al aire", "plata", (54, 17, 140), 13, 689000, 1, 3, "sobrio", "oficina", "Al aire, sin aro alrededor del lente.", "es el más liviano y el que menos se nota", "necesita un lente resistente, y no se recomienda para deporte", {"puntas": "grafito"}),
    ("macondo", "Macondo", "mariposa", "acetato", "carey oscuro", (55, 16, 140), 31, 659000, 1, 4, "llamativo", "salir", "Mariposa grande de acetato carey oscuro.", "cubre bien el ojo y tiene mucha presencia", "es grande: en caras pequeñas puede tocar los pómulos", {}),
    ("paramo", "Páramo", "cuadrado", "acetato", "gris humo", (53, 19, 145), 28, 565000, 2, 5, "moderno", "computador oficina", "Cuadrado de acetato gris translúcido.", "suaviza el rostro y combina con ropa clara u oscura", "el acetato claro muestra más el uso y pide limpieza frecuente", {}),
    ("monserrate", "Monserrate", "ceja", "combinado", "negro", (51, 21, 145), 25, 859000, 1, 3, "clasico", "oficina salir", "Ceja negra de acetato y aro dorado.", "enmarca la mirada y se ve formal", "la parte de arriba pesa más; pide que te ajusten las plaquetas", {"metal": "dorado"}),
    ("cristales", "Caño Cristales", "ovalado", "acetato", "rosa cuarzo", (50, 20, 140), 24, 275000, 2, 6, "moderno", "diario", "Ovalado de acetato rosa translúcido.", "es suave, liviano y cómodo para todo el día", "el tono claro resalta poco en pieles muy claras", {}),
    ("amacayacu", "Amacayacu", "rectangular", "flexible", "azul", (55, 17, 140), 16, 729000, 2, 5, "deportivo", "deporte diario", "Flexible y liviano, para moverse.", "se dobla sin partirse y no se resbala con facilidad", "no reemplaza unas gafas de protección para deportes de contacto", {}),
    ("tatacoa", "Tatacoa", "cuadrado", "acetato", "miel", (52, 20, 145), 28, 485000, 2, 5, "calido", "diario salir", "Cuadrado de acetato miel translúcido.", "ilumina la cara y combina con tonos tierra", "contrasta poco con pieles de tono dorado", {}),
    ("gorgona", "Gorgona", "ojo de gato", "metal", "dorado", (54, 17, 140), 18, 389000, 1, 4, "llamativo", "oficina salir", "Ojo de gato de metal dorado.", "tiene la forma elegante del ojo de gato sin el peso del acetato", "el aro delgado deja ver el grosor de una fórmula alta", {"puntas": "carey oscuro"}),
    ("cartagena", "Cartagena", "cuadrado", "acetato", "negro", (56, 17, 145), 34, 915000, 1, 4, "llamativo", "salir", "Cuadrado grande de acetato grueso.", "tiene carácter y equilibra rostros largos", "pesa 34 gramos, el más pesado de la colección", {"grueso": 4.8}),
    ("salento", "Salento", "ovalado", "metal", "oro rosa", (51, 20, 140), 17, 209000, 1, 4, "clasico", "diario oficina", "Ovalado de metal oro rosa.", "es delicado y liviano para usar todo el día", "marca poco el rostro si buscas algo con presencia", {"puntas": "carey"}),
    ("mompox", "Mompox", "redondo", "acetato", "azul noche", (47, 22, 145), 26, 459000, 1, 4, "clasico", "computador oficina", "Redondo pequeño de acetato azul noche.", "su aro pequeño ayuda a que una fórmula alta se vea más delgada", "queda chico en caras anchas", {}),
    ("malpelo", "Malpelo", "aviador", "titanio", "grafito", (58, 15, 145), 18, 859000, 1, 3, "sobrio", "diario salir", "Aviador de titanio gris oscuro.", "es resistente, liviano y no se oxida con el sudor", "es ancho: queda grande en caras angostas", {"puntas": "negro"}),
    ("pisba", "Pisba", "hexagonal", "acetato", "cristal", (50, 21, 145), 26, 859000, 1, 3, "moderno", "computador diario", "Hexagonal de acetato transparente.", "va con todo y no compite con la ropa", "el transparente se opaca si no se limpia con agua y jabón suave", {}),
]
NMAT = {"acetato": "Acetato", "metal": "Metal", "titanio": "Titanio", "al aire": "Al aire, titanio", "flexible": "Plástico flexible TR90", "combinado": "Acetato y metal"}
COLOR = {"carey oscuro": "Carey oscuro", "gris humo": "Gris humo translúcido", "verde botella": "Verde botella translúcido", "rosa cuarzo": "Rosa translúcido", "miel": "Miel translúcido", "cristal": "Transparente", "grafito": "Gris oscuro"}

ps = []
for i, (id_, nom, forma, mat, color, med, peso, precio, minimo, inicial, estilo, usos, corto, bueno, ojo, extra) in enumerate(M, 1):
    ancho = 2 * med[0] + med[1] + (8 if mat == "acetato" else 6)  # ancho total del frente, aproximado
    ps.append({"id": id_, "codigo": f"LO-{i:02d}", "nombre": nom, "forma": forma, "material": mat, "color": color, "medidas": list(med), "peso": peso,
               "talla": "pequeña" if ancho < 126 else "grande" if ancho > 133 else "mediana", "precio": precio, "minimo": minimo, "inicial": inicial,
               "estilo": estilo, "usos": usos.split(), "corto": corto, "bueno": bueno, "ojo": ojo,
               "datos": {"Material": NMAT[mat], "Color": COLOR.get(color, color.capitalize()), "Medidas": "-".join(map(str, med)) + " mm", "Peso": f"{peso} g, sin lentes"}, **extra})

cat = {
    "nota": "Catálogo de ejemplo: marcos, precios, existencias y horarios simulados. La lista real de la óptica entra por el panel de inventario, con un archivo CSV.",
    "optica": {"nombre": "la óptica", "ciudad": "Bello, Antioquia", "direccion": ""},
    "reglas": {"horas_apartado": 48, "retracto_dias": 5},
    "examen": {"nota": "Horario y valor de ejemplo", "precio": 45000, "se_abona": True, "minutos": 30, "dias": {"1": ["09:00", "18:00"], "2": ["09:00", "18:00"], "3": ["09:00", "18:00"], "4": ["09:00", "18:00"], "5": ["09:00", "18:00"], "6": ["09:00", "14:00"]}, "almuerzo": ["12:30", "14:00"]},
    "formas": {
        "redondo": "Redondos", "ovalado": "Ovalados", "rectangular": "Rectangulares", "cuadrado": "Cuadrados",
        "hexagonal": "Hexagonales", "aviador": "Aviador", "ojo de gato": "Ojo de gato", "mariposa": "Mariposa", "ceja": "Ceja"},
    "productos": ps,
}
s = json.dumps({k: v for k, v in cat.items() if k != "productos"}, ensure_ascii=False, indent=2)[:-2]
s += ',\n  "productos": [\n' + ",\n".join("    " + json.dumps(p, ensure_ascii=False) for p in ps) + "\n  ]\n}\n"
Path(__file__).resolve().parents[1].joinpath("catalogo.json").write_text(s, encoding="utf-8")
json.loads(s)
print(len(ps), "marcos;", {t: sum(p["talla"] == t for p in ps) for t in ("pequeña", "mediana", "grande")})
