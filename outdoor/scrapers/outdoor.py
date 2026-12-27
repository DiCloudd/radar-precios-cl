"""🏔️ Tiendas outdoor y supermercados (verificado desde IPs de GitHub, dic-2026).

* Shopify   -> /collections/<c>/products.json            Doite, Lippi, Patagonia, Wildlama, Atakama Outdoor, Gufo
* VTEX      -> /api/catalog_system/pub/products/search    Mountain Hardwear
* Magento 2 -> listado HTML (data-price-amount)           Andesgear, The North Face
* Cencosud  -> JSON-LD ItemList del listado (Next.js)     Jumbo, Santa Isabel (Wasil, Wok de Iansa, comidas listas)

Cada tienda es una subclase de 3 líneas: agregar otra del mismo tipo es solo declarar `site` y `label`.
"""
from __future__ import annotations

import html
import json
import re

from models import PageResult, Product
from utils import absolute, json_ld_nodes, ld_in_stock, ld_item_list, ld_offer_prices, parse_price, with_query

from .base import FetchContext, Scraper
from .platforms import MotorolaScraper, MulticentroScraper, _rebrand


# ---------------------------------------------------------------- Shopify
class ShopifyStore(MulticentroScraper):
    """URL de la fuente = /collections/<colección> (o /collections/all)."""
    brand: str | None = None          # marca fija si la tienda es monomarca (Doite, Lippi, Patagonia…)

    def parse(self, text: str, url: str) -> PageResult:
        res = _rebrand(super().parse(text, url), "multicentro", self.site)
        types = {f"{self.site}:{p.get('id')}": p.get("product_type")
                 for p in (json.loads(text) or {}).get("products") or []}
        for p in res.products:
            p.store_category = types.get(p.key) or None
            vendor = (p.brand or "").lower().replace(" ", "")
            if self.brand and (not vendor or vendor.startswith(self.site) or vendor == self.label.lower()):
                p.brand = self.brand
        return res


class DoiteScraper(ShopifyStore):
    site, label, brand = "doite", "Doite", "Doite"


class LippiScraper(ShopifyStore):
    site, label, brand = "lippi", "Lippi", "Lippi"


class PatagoniaScraper(ShopifyStore):
    site, label, brand = "patagonia", "Patagonia", "Patagonia"


class WildlamaScraper(ShopifyStore):
    site, label, brand = "wildlama", "Wildlama", "Wildlama"


class VolkanicaScraper(ShopifyStore):
    site, label = "volkanica", "Volkánica"


class GnomoScraper(ShopifyStore):
    site, label, brand = "gnomo", "Gnomo", "Gnomo"


class KanoScraper(ShopifyStore):
    site, label = "kano", "Kano Chile"


class DiscoveryScraper(ShopifyStore):
    site, label = "discovery", "Discovery Store"


class StanleyScraper(ShopifyStore):
    site, label, brand = "stanley", "Stanley", "Stanley"


class SalomonScraper(ShopifyStore):
    site, label, brand = "salomon", "Salomon", "Salomon"


class KuhlScraper(ShopifyStore):
    site, label, brand = "kuhl", "Kühl", "Kühl"


class MerrellScraper(ShopifyStore):
    site, label, brand = "merrell", "Merrell", "Merrell"


class LukoutScraper(ShopifyStore):
    site, label = "lukout", "Lukout"


class AtakamaScraper(ShopifyStore):
    site, label = "atakama", "Atakama Outdoor"


class GufoScraper(ShopifyStore):
    site, label = "gufo", "Gufo"


# ---------------------------------------------------------------- VTEX
class VtexStore(MotorolaScraper):
    """URL = /api/catalog_system/pub/products/search?fq=C:/<id>/ (o ?ft=<texto>)."""

    def parse(self, text: str, url: str) -> PageResult:
        return _rebrand(super().parse(text, url), "motorola", self.site)


class MountainHardwearScraper(VtexStore):
    site, label = "mountainhardwear", "Mountain Hardwear"


# ---------------------------------------------------------------- Magento 2
_LINK = re.compile(r'<a\b([^>]*\bproduct-item-link\b[^>]*)>\s*(.*?)\s*</a>', re.S)
_HREF = re.compile(r'href="([^"]+)"')
_FINAL = re.compile(r'data-price-amount="([\d.]+)"\s+data-price-type="finalPrice"')
_OLD = re.compile(r'data-price-amount="([\d.]+)"\s+data-price-type="oldPrice"')
_PID = re.compile(r'data-product-id="(\d+)"')
_IMG = re.compile(r'<img[^>]*class="[^"]*product-image-photo[^"]*"[^>]*?(?:data-)?src="([^"]+)"', re.S)
_OOS = re.compile(r"stock unavailable|agotado|out-of-stock", re.I)


class MagentoStore(Scraper):
    """Listado de categoría de Magento 2: nombre en .product-item-link, precios en data-price-amount."""
    brand: str | None = None
    PAGE_SIZE = 36

    def page_url(self, base_url: str, n: int) -> str | None:
        return with_query(base_url, product_list_limit=self.PAGE_SIZE) if n == 1 else \
            with_query(base_url, product_list_limit=self.PAGE_SIZE, p=n)

    def parse(self, text: str, url: str) -> PageResult:
        links = list(_LINK.finditer(text))
        out, seen = [], set()
        for i, m in enumerate(links):
            href = _HREF.search(m.group(1))
            name = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
            if not href or not name:
                continue
            chunk = text[m.end(): links[i + 1].start() if i + 1 < len(links) else m.end() + 6000]
            pid, final = _PID.search(chunk), _FINAL.search(chunk)
            price = parse_price(final.group(1).split(".")[0]) if final else None
            if not pid or not price or pid.group(1) in seen:
                continue
            seen.add(pid.group(1))
            old = _OLD.search(chunk)
            lst = parse_price(old.group(1).split(".")[0]) if old else None
            before = text[links[i - 1].end() if i else max(0, m.start() - 6000): m.start()]
            imgs = _IMG.findall(before)
            out.append(Product(
                f"{self.site}:{pid.group(1)}", self.site, name.title() if name.isupper() else name,
                absolute(url, href.group(1)), price, list_price=lst if lst and lst > price else None,
                brand=self.brand or _brand_in(name), image=imgs[-1] if imgs else None,
                in_stock=False if _OOS.search(chunk[:1500]) else None, found_at=url))
        total = None
        last = re.findall(r'[?&]p=(\d+)', text)
        if last:
            total = max(int(x) for x in last)
        return PageResult(out, "Magento listado (data-price-amount)", total)


_KNOWN = ("The North Face", "Patagonia", "Mammut", "Marmot", "Columbia", "Salomon", "Merrell", "Arc'teryx",
          "Black Diamond", "Osprey", "Deuter", "Haglöfs", "La Sportiva", "Scarpa", "Garmin", "Suunto", "Andesgear",
          "Mountain Hardwear", "Doite", "Lippi", "Petzl", "Hoka", "Keen")


def _brand_in(name: str) -> str | None:
    low = name.lower()
    return next((b for b in _KNOWN if b.lower() in low), None)


class AndesgearScraper(MagentoStore):
    site, label = "andesgear", "Andesgear"


class TheNorthFaceScraper(MagentoStore):
    site, label, brand = "thenorthface", "The North Face", "The North Face"


class MarmotScraper(MagentoStore):
    site, label, brand = "marmot", "Marmot", "Marmot"


class MammutScraper(MagentoStore):
    site, label, brand = "mammut", "Mammut", "Mammut"


# ---------------------------------------------------------------- Jumpseller
_JS_NAME = re.compile(r'<a\s+href="([^"]+)"\s+class="product-block__name"[^>]*>\s*(.*?)\s*</a>', re.S)
_JS_BRAND = re.compile(r'product-block__brand[^"]*">\s*([^<]+?)\s*</span>')
_JS_PRICE = re.compile(r'class="product-block__price([^"]*)"[^>]*>\s*(\$\s?[\d.]+)')
_JS_IMG = re.compile(r'<img[^>]+(?:data-)?src="(https://[^"]*jumpseller[^"]+)"')


class JumpsellerStore(Scraper):
    """Listado de categoría de Jumpseller (.product-block). Paginación ?page=N."""

    def page_url(self, base_url: str, n: int) -> str | None:
        return base_url if n == 1 else with_query(base_url, page=n)

    def parse(self, text: str, url: str) -> PageResult:
        names = list(_JS_NAME.finditer(text))
        out, seen = [], set()
        for i, m in enumerate(names):
            href, name = m.group(1), html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
            if href in seen or not name:
                continue
            after = text[m.end(): names[i + 1].start() if i + 1 < len(names) else m.end() + 4000]
            before = text[names[i - 1].end() if i else max(0, m.start() - 4000): m.start()]
            prices = [(cls, parse_price(v)) for cls, v in _JS_PRICE.findall(after[:2500])]
            now = [v for cls, v in prices if v and "old" not in cls and "compare" not in cls]
            old = [v for cls, v in prices if v and ("old" in cls or "compare" in cls)]
            if not now:
                continue
            seen.add(href)
            price = min(now)
            lst = max(old + now)
            brand = _JS_BRAND.findall(before[-1500:])
            imgs = _JS_IMG.findall(before)
            slug = href.strip("/").rsplit("/", 1)[-1]
            out.append(Product(
                f"{self.site}:{slug}", self.site, name, absolute(url, href), price,
                list_price=lst if lst > price else None,
                brand=brand[-1].title() if brand else _brand_in(name), image=imgs[-1] if imgs else None,
                in_stock=False if re.search(r"agotado|sin stock", after[:1500], re.I) else None, found_at=url))
        pages = [int(x) for x in re.findall(r'[?&]page=(\d+)', text)]
        return PageResult(out, "Jumpseller listado", max(pages) if pages else None)


class RutaOutdoorScraper(JumpsellerStore):
    site, label = "rutaoutdoor", "Ruta Outdoor"


# ---------------------------------------------------------------- WooCommerce
class WooStore(Scraper):
    """API pública de la tienda (Store API): /wp-json/wc/store/products?per_page=100&page=N.
    URL de la fuente = raíz de la tienda (opcional: ?category=<id> para una categoría)."""
    PAGE = 100

    def page_url(self, base_url: str, n: int) -> str | None:
        root, _, query = base_url.partition("?")
        return f"{root.rstrip('/')}/wp-json/wc/store/products?per_page={self.PAGE}&page={n}" + (f"&{query}" if query else "")

    async def fetch(self, ctx: FetchContext, url: str) -> PageResult:
        data = await ctx.http.get(url, accept="application/json", as_json=True)
        return self.parse(json.dumps(data), url)

    def parse(self, text: str, url: str) -> PageResult:
        out = []
        for p in json.loads(text) or []:
            pr = p.get("prices") or {}
            unit = int(pr.get("currency_minor_unit") or 0)
            def money(v):
                n = parse_price(v)
                return n // (10 ** unit) if n and unit else n
            price, regular = money(pr.get("price")), money(pr.get("regular_price"))
            if not price or not p.get("id"):
                continue
            imgs = p.get("images") or [{}]
            cats = [c.get("name") for c in p.get("categories") or [] if c.get("name")]
            brands = [b.get("name") for b in p.get("brands") or [] if isinstance(b, dict) and b.get("name")]
            name = html.unescape(p.get("name") or "").strip()
            out.append(Product(
                f"{self.site}:{p['id']}", self.site, name, p.get("permalink") or url, price,
                list_price=regular if regular and regular > price else None,
                brand=(brands[0] if brands else _brand_in(name)), image=imgs[0].get("src"),
                in_stock=p.get("is_in_stock"), store_category=", ".join(cats[:3]) or None, found_at=url))
        return PageResult(out, "WooCommerce Store API")


class TeppaScraper(WooStore):
    site, label = "teppa", "Teppa Outdoor"


# ---------------------------------------------------------------- Cencosud (Jumbo, Santa Isabel)
class CencosudStore(Scraper):
    """Listado Next.js con JSON-LD ItemList (40 por página). Precio por unidad y, si hay, precio por mayor
    ("3 o más a $2.330 c/u") como badge."""

    def page_url(self, base_url: str, n: int) -> str | None:
        return base_url if n == 1 else with_query(base_url, page=n)

    def parse(self, text: str, url: str) -> PageResult:
        out = []
        for it in ld_item_list(json_ld_nodes(text)):
            prices = ld_offer_prices(it)
            link = it.get("url") or ""
            slug = link.rstrip("/").removesuffix("/p").rsplit("/", 1)[-1]
            if not prices or not slug:
                continue
            offer = it.get("offers") or {}
            offer = offer[0] if isinstance(offer, list) and offer else offer
            badges = []
            for spec in (offer.get("priceSpecification") or []) if isinstance(offer, dict) else []:
                qty = ((spec.get("eligibleQuantity") or {}).get("minValue")) if isinstance(spec, dict) else None
                sp = parse_price(spec.get("price")) if isinstance(spec, dict) else None
                if qty and sp and sp < min(prices):
                    badges.append(f"{int(qty)}+ a ${sp:,.0f} c/u".replace(",", "."))
            brand = it.get("brand")
            out.append(Product(
                f"{self.site}:{slug}", self.site, (it.get("name") or "").strip(), link, min(prices),
                brand=brand.get("name") if isinstance(brand, dict) else brand,
                image=it.get("image") if isinstance(it.get("image"), str) else None,
                in_stock=ld_in_stock(it), badges=badges[:2], found_at=url))
        return PageResult(out, "JSON-LD ItemList")


class JumboScraper(CencosudStore):
    site, label = "jumbo", "Jumbo"


class SantaIsabelScraper(CencosudStore):
    site, label = "santaisabel", "Santa Isabel"
