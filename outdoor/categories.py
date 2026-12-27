"""🏷️ Categoría de cada producto a partir de su nombre (para tiendas que venden de todo en un mismo listado).

En sources.toml, `category = "auto"` hace que cada producto se clasifique solo:
"Zapatilla Iron Stone Mid II" -> calzado · "Carpa Kuyen 3P" -> camping · "Wok de Arroz Plato Listo" -> comida_preparada.
"""
from __future__ import annotations

import re
import unicodedata

RULES: list[tuple[str, re.Pattern]] = [
    ("liofilizados", re.compile(r"liofiliz|freeze.?dried|"
                                r"mountain house|backpacker.?s pantry|trek.?n.?eat|lyofood|"
                                r"comida (de )?(trekking|expedicion|montana)|barra energ|gel energ|electrolit", re.I)),
    ("comida_preparada", re.compile(r"\bwasil\b|plato listo|\bwok\b|comidas? listas?|comida preparada|charquican|"
                                    r"carbonada|cazuela|lentejas|porotos|garbanzos|guiso|pastelera|chili con carne|"
                                    r"lasana|risotto|\bsopa\b|\bcrema de\b|\bsalteado\b", re.I)),
    ("relojes", re.compile(r"\breloj|smartwatch|\bgarmin\b|\bsuunto\b|\bcoros\b|g-?shock|pro ?trek|\bfenix\b|"
                           r"forerunner|instinct|\bepix\b|\benduro\b", re.I)),
    ("calzado", re.compile(r"zapatill|zapato|\bbotas?\b|botin|bototo|calzado|sandalia|\bchalas?\b|pantufla", re.I)),
    ("mochilas", re.compile(r"mochila|\bbolsos?\b|morral|daypack|duffel|\bbanano\b|rinonera|backpack", re.I)),
    ("camping", re.compile(r"\bcarpas?\b|saco de dormir|\bsacos?\b|colchon|colchoneta|aislante|cocinilla|anafe|"
                           r"hornillo|linterna|\bfrontal\b|baston|botella|termo|\bollas?\b|camping|\bsilla\b|hamaca|"
                           r"navaja|cuchillo|multiherramienta|filtro de agua|cartucho|\bgas\b|toldo|almohada|"
                           r"hidratacion|cantimplora|mosqueton|\barnes\b|\bcasco\b|piolet|crampon|anticaid|descendedor|"
                           r"asegurador|\bcuerdas?\b|cintas? express|pie de gato|magnesio|tetera|cubiertos|"
                           r"vestibulo|\bestacas?\b|panel solar|inreach|\bgps\b", re.I)),
]
DEFAULT = "ropa"
# café o fruta liofilizada del supermercado: no es comida de montaña
NOT_MEAL = re.compile(r"\b(cafe|nescafe|frutillas?|frutas?|manzanas?|platanos?|berries)\b", re.I)


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()


def categorize(name: str, store_category: str | None = None, default: str = DEFAULT) -> str:
    text = _ascii(f"{name} {store_category or ''}")
    return next((cat for cat, rx in RULES if rx.search(text)
                 and not (cat == "liofilizados" and NOT_MEAL.search(text) and "barra" not in text.lower())), default)


def category_for(source_category: str, name: str, store_category: str | None = None) -> str:
    """La categoría fija de la fuente, o la deducida del nombre si la fuente es "auto"."""
    if source_category != "auto":
        return source_category
    return categorize(name, store_category)
