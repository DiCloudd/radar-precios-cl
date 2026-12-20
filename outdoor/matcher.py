"""Agrupa el mismo producto entre tiendas normalizando nombres (versión outdoor).

"Chaqueta Kanya Hombre Doite - Negro - Talla L"     -> "doite chaqueta hombre kanya"
"Doite Chaqueta Hombre Kanya Azul"                   -> "doite chaqueta hombre kanya"
"Chili con carne Wasil 380g"                         -> "wasil carne chili 380g"
"Smartwatch Fenix 8 AMOLED 51 mm Negro Garmin"       -> "garmin 51mm 8 amoled fenix smartwatch"

Las palabras se ordenan: cada tienda escribe el nombre en distinto orden ("Doite Chaqueta…" / "Chaqueta … Doite").
Colores y tallas se quitan (el precio casi nunca depende de ellos); el peso/volumen SÍ se conserva (380 g ≠ 800 g).
"""
from __future__ import annotations

import re
import unicodedata

# marcas reconocidas -> nombre canónico (las tiendas escriben "The North Face", "TNF", "north face"…)
BRANDS = {
    "doite": "doite", "lippi": "lippi", "patagonia": "patagonia", "thenorthface": "the north face",
    "tnf": "the north face", "columbia": "columbia", "mammut": "mammut", "marmot": "marmot", "salomon": "salomon",
    "merrell": "merrell", "arcteryx": "arcteryx", "haglofs": "haglofs", "andesgear": "andesgear",
    "mountainhardwear": "mountain hardwear", "blackdiamond": "black diamond", "osprey": "osprey",
    "deuter": "deuter", "gregory": "gregory", "msr": "msr", "jetboil": "jetboil", "primus": "primus",
    "coleman": "coleman", "bigagnes": "big agnes", "nemo": "nemo", "seatosummit": "sea to summit",
    "petzl": "petzl", "ledlenser": "ledlenser", "garmin": "garmin", "suunto": "suunto", "coros": "coros",
    "casio": "casio", "gshock": "casio", "polar": "polar", "lasportiva": "la sportiva", "scarpa": "scarpa",
    "lowa": "lowa", "keen": "keen", "hoka": "hoka", "camelbak": "camelbak", "nalgene": "nalgene",
    "stanley": "stanley", "yeti": "yeti", "hydroflask": "hydro flask", "mountainhouse": "mountain house",
    "backpackerspantry": "backpacker's pantry", "trekneat": "trek'n eat", "lyofood": "lyofood",
    "wasil": "wasil", "iansa": "iansa", "minuto verde": "minuto verde", "frutosdelmaipo": "frutos del maipo",
    "jumbo": "jumbo", "cuisine": "cuisine & co", "sodexo": "sodexo", "doitepro": "doite",
}
# marcas de varias palabras: se unen antes de separar ("the north face" -> "thenorthface")
_MULTI = sorted(["the north face", "north face", "mountain hardwear", "black diamond", "big agnes", "sea to summit",
                 "la sportiva", "hydro flask", "mountain house", "backpacker s pantry", "backpackers pantry",
                 "trek n eat", "g shock", "frutos del maipo", "arc teryx"], key=len, reverse=True)
_MULTI_FIX = {"north face": "thenorthface", "g shock": "gshock", "arc teryx": "arcteryx",
              "backpacker s pantry": "backpackerspantry"}

COLORS = set("""
negro negra blanco blanca azul celeste verde rojo roja morado lila rosado rosa dorado plateado plata gris grafito
amarillo naranjo naranja violeta purpura burdeo crema beige cafe marron caqui khaki oliva marino petroleo turquesa
fucsia coral salmon mostaza terracota arena hueso carbon jaspeado melange multicolor estampado
black white blue green gray grey silver gold pink navy charcoal red orange yellow brown olive sand teal
""".split())
SIZES = set("xxs xs s m l xl xxl xxxl 2xl 3xl 4xl talla tallas unica u std".split())
NOISE = set("""
de del la el los las y con para en un una al por sin nuevo nueva original oferta envio gratis pack unidad unidades
color modelo marca outdoor drenado neto chile oficial
""".split())
USED = re.compile(r"\busad[oa]\b|reacondicionad|segunda mano|worn wear|seminuev", re.I)
_WEIGHT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(kg|kilos?|grs?|gramos|g|ml|cc|lts?|litros|l)\b")


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def _weight(raw: str) -> str | None:
    """Peso/volumen normalizado: '380 g', '0,38 kg' -> '380g'; '1 lt' -> '1000ml'."""
    m = _WEIGHT.search(raw)
    if not m:
        return None
    n, unit = float(m.group(1).replace(",", ".")), m.group(2)
    if unit.startswith(("kg", "kilo")):
        return f"{n * 1000:g}g"
    if unit in {"l", "lt", "lts", "litros"}:
        return f"{n * 1000:g}ml"
    if unit in {"ml", "cc"}:
        return f"{n:g}ml"
    return f"{n:g}g"


_CODE = re.compile(r"\b(?=[a-z0-9-]*\d)(?=[a-z0-9-]*[a-z])[a-z0-9]+(?:-[a-z0-9]+)*\b")


def model_code(name: str) -> str | None:
    """Código de modelo/SKU del fabricante (Garmin 010-02905-00, Casio GA-2100-1A): el identificador más fiable."""
    raw = _ascii(name or "").lower()
    garmin = re.search(r"\b010-\d{5}-\d{2}\b", raw)
    if garmin:
        return garmin.group(0)
    cands = [t for t in _CODE.findall(raw) if len(t) >= 7 and "-" in t and sum(c.isdigit() for c in t) >= 3
             and not re.fullmatch(r"\d+c-\d+c|\d+-\d+(l|lts|cm|mm|kg|g|personas)?", t)]   # "20c-35c", "10-12"
    return max(cands, key=len) if cands else None


def brand_of(name: str, brand: str | None = None) -> str:
    clean = re.sub(r"\s+(chile|cl|oficial|store|tienda)\b.*$", "", _ascii((brand or "").lower())).strip()
    b = re.sub(r"[^a-z0-9]", "", clean)
    if b:
        return BRANDS.get(b, clean)
    raw = _norm(name)
    return next((BRANDS[t] for t in raw.split() if t in BRANDS), "")


def _norm(name: str) -> str:
    raw = _ascii(name or "").lower()
    raw = re.sub(r"\(.*?\)", " ", raw)
    raw = re.sub(r"[^a-z0-9 ]+", " ", raw)
    for m in _MULTI:
        raw = re.sub(rf"\b{m}\b", _MULTI_FIX.get(m, m.replace(" ", "")), raw)
    return raw


def group_key(name: str, brand: str | None = None, category: str = "ropa") -> str:
    code = model_code(name)
    used = bool(USED.search(_ascii(name or "")))
    if code:
        return code + (" usado" if used else "")          # el código ya es único; la marca varía entre tiendas
    b = brand_of(name, brand)
    weight = _weight(_ascii(name or "").lower())
    raw = _WEIGHT.sub(" ", _norm(name))
    raw = re.sub(r"\btalla\s+\w+", " ", raw)
    bwords = set(_norm(b).split()) | {re.sub(r"[^a-z0-9]", "", b)}
    tokens = [t for t in raw.split()
              if t not in COLORS and t not in SIZES and t not in NOISE and t not in bwords and BRANDS.get(t) != b
              and not USED.search(t) and not (t.isdigit() and len(t) > 4)]
    tokens = sorted(dict.fromkeys(tokens))[:8]
    if not b or not tokens or (len(tokens) < 2 and not weight):
        return f"{category}: " + " ".join(tokens)          # sin marca reconocible -> no comparable entre tiendas
    return " ".join(p for p in [b, *tokens, weight or "", "usado" if used else ""] if p).strip()


def comparable(key: str | None) -> bool:
    """Se comparan entre tiendas los productos con marca reconocida y al menos 2 palabras de modelo,
    o identificados por código del fabricante."""
    if not key or ":" in key:
        return False
    return len(key.split()) >= 3 or bool(model_code(key)) or bool(re.search(r"\d+(g|ml)$", key))
