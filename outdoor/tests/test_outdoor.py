"""🏔️ Pruebas propias de la versión outdoor: extractores, categorías, comparador y umbrales para productos baratos."""
from __future__ import annotations

import json

from analysis import is_accessory, min_saving, too_cheap
from categories import categorize, category_for
from matcher import comparable, group_key
from scrapers.outdoor import AndesgearScraper, DoiteScraper, JumboScraper, MountainHardwearScraper, TheNorthFaceScraper

# fragmentos reales (recortados) de los listados, dic-2026
MAGENTO = """
<li class="product-item"><div class="product-item-info">
<img class="product-image-photo" src="https://www.andesgear.cl/media/polar.jpg" alt="">
<strong class="product name product-item-name"><a class="product-item-link" href="https://www.andesgear.cl/polar-hombre-marmot-drop-line">POLAR HOMBRE MARMOT DROP LINE JACKET</a> </strong>
<div class="price-box price-final_price" data-role="priceBox" data-product-id="199343" data-price-box="product-id-199343">
<span class="normal-price special"><span class="price-container"><span id="product-price-199343" data-price-amount="35990" data-price-type="finalPrice" class="price-wrapper "><span class="price">$35.990</span></span></span></span>
<span class="old-price sly-old-price"><span class="price-container"><span id="old-price-199343" data-price-amount="89990" data-price-type="oldPrice" class="price-wrapper "><span class="price">$89.990</span></span></span></span>
</div></div></li>
<li class="product-item"><div class="product-item-info">
<a onclick="dataLayer.push({&quot;item_brand&quot;:&quot;the north face&quot;});" class="product-item-link" href="https://www.thenorthface.cl/chaqueta-de-pluma-1996-retro-nuptse-hombre-nf0a3c8d-nfgoe">Chaqueta De Pluma 1996 Retro Nuptse Hombre</a> </strong>
<div class="price-box price-final_price" data-role="priceBox" data-product-id="2917450" data-price-box="product-id-2917450">
<span id="product-price-2917450" data-price-amount="399990" data-price-type="finalPrice" class="price-wrapper "><span class="price">$399.990</span></span>
<span class="old-price sly-old-price no-display"><span id="old-price-2917450" data-price-amount="399990" data-price-type="oldPrice" class="price-wrapper "></span></span>
</div></div></li>
<a href="https://www.andesgear.cl/hombre?p=7">7</a>
"""

JUMBO = """<script type="application/ld+json">{"@context":"https://schema.org","@type":"ItemList","numberOfItems":40,
"itemListElement":[{"@type":"ListItem","position":1,"url":"https://www.jumbo.cl/plato-listo-arroz-salvaje-y-porotos-220g-2024565/p",
"item":{"@type":"Product","name":"Wok de Arroz Salvaje Plato Listo Ya! 220 g",
"url":"https://www.jumbo.cl/plato-listo-arroz-salvaje-y-porotos-220g-2024565/p","image":"https://jumbocl.vteximg.com.br/a.jpg",
"brand":{"@type":"Brand","name":"Iansa"},"offers":{"@type":"Offer","priceCurrency":"CLP","price":3490,
"availability":"https://schema.org/InStock","priceSpecification":[{"@type":"UnitPriceSpecification","price":3490},
{"@type":"UnitPriceSpecification","price":2330,"eligibleQuantity":{"@type":"QuantitativeValue","minValue":3}}]}}},
{"@type":"ListItem","position":2,"item":{"@type":"Product","name":"Garbanzos Wasil 230 g drenado",
"url":"https://www.jumbo.cl/garbanzos-wasil-caja-380-g-2/p","brand":{"@type":"Brand","name":"Wasil"},
"offers":{"@type":"Offer","price":1560,"availability":"https://schema.org/InStock"}}}]}</script>"""

SHOPIFY = json.dumps({"products": [{
    "id": 9011118833879, "title": "Pantalón Largo Kanya Mujer Doite", "handle": "pantalon-largo-kanya-mujer-doite",
    "vendor": "Doite", "product_type": "Pantalones", "images": [{"src": "https://cdn.shopify.com/p.jpg"}],
    "variants": [{"available": True, "price": "39990", "compare_at_price": "49990"},
                 {"available": False, "price": "29990", "compare_at_price": None}]}]})

VTEX = json.dumps([{
    "productId": "1514", "productName": "Polera Manga Larga Hombre Crater Lake Gris Mountain Hardwear",
    "brand": "Mountain Hardwear", "link": "https://www.mountainhardwear.cl/polera-crater-lake/p",
    "items": [{"images": [{"imageUrl": "https://x/i.jpg"}], "sellers": [{"commertialOffer": {
        "Price": 27990, "ListPrice": 55990, "IsAvailable": True, "AvailableQuantity": 5, "Installments": []}}]}]}])


def test_magento_listing_andesgear_and_tnf():
    res = AndesgearScraper().parse(MAGENTO, "https://www.andesgear.cl/hombre")
    assert [p.price for p in res.products] == [35990, 399990]
    polar, nuptse = res.products
    assert polar.key == "andesgear:199343" and polar.list_price == 89990 and polar.brand == "Marmot"
    assert polar.name == "Polar Hombre Marmot Drop Line Jacket" and polar.image.endswith("polar.jpg")
    assert nuptse.list_price is None                       # "normal" = precio actual: no es descuento
    assert res.total_pages == 7
    tnf = TheNorthFaceScraper().parse(MAGENTO, "https://www.thenorthface.cl/hombre")
    assert tnf.products[1].brand == "The North Face" and tnf.products[1].key == "thenorthface:2917450"
    assert "product_list_limit=36" in TheNorthFaceScraper().page_url("https://www.thenorthface.cl/hombre", 1)
    assert "p=2" in TheNorthFaceScraper().page_url("https://www.thenorthface.cl/hombre", 2)


def test_jumbo_jsonld_with_bulk_price():
    res = JumboScraper().parse(JUMBO, "https://www.jumbo.cl/despensa/conservas/comidas-listas")
    wok, garbanzos = res.products
    assert wok.price == 3490 and wok.brand == "Iansa" and wok.in_stock is True
    assert wok.key == "jumbo:plato-listo-arroz-salvaje-y-porotos-220g-2024565"
    assert wok.badges == ["3+ a $2.330 c/u"]
    assert garbanzos.price == 1560 and not garbanzos.badges


def test_shopify_store_keeps_brand_and_type():
    p, = DoiteScraper().parse(SHOPIFY, "https://www.doite.cl/collections/all/products.json?limit=250&page=1").products
    assert p.key == "doite:9011118833879" and p.site == "doite" and p.price == 39990 and p.list_price == 49990
    assert p.url == "https://www.doite.cl/products/pantalon-largo-kanya-mujer-doite" and p.store_category == "Pantalones"


def test_vtex_store_mountain_hardwear():
    p, = MountainHardwearScraper().parse(VTEX, "https://www.mountainhardwear.cl/api/catalog_system/pub/products/search").products
    assert p.key == "mountainhardwear:1514" and p.site == "mountainhardwear"
    assert p.price == 27990 and p.list_price == 55990 and not p.name.startswith("Motorola")


def test_categorize_by_name():
    assert categorize("Zapatilla Hombre Iron Stone Mid II Negro Lippi") == "calzado"
    assert categorize("Wok de Arroz Salvaje Plato Listo Ya! 220 g") == "comida_preparada"
    assert categorize("Chili con carne Wasil 380g") == "comida_preparada"
    assert categorize("Mountain House Beef Stroganoff liofilizado") == "liofilizados"
    assert categorize("Smartwatch Fenix 8 AMOLED 51 mm Garmin") == "relojes"
    assert categorize("Carpa Kuyen 3 personas Doite") == "camping"
    assert categorize("Mochila Trekking 45L Osprey") == "mochilas"
    assert categorize("Chaqueta De Pluma 1996 Retro Nuptse Hombre") == "ropa"
    assert category_for("relojes", "Chaqueta Nuptse") == "relojes"          # categoría fija de la fuente manda


def test_group_key_matches_same_product_across_stores():
    a = group_key("Chaqueta Kanya Hombre Doite - Negro - Talla L", "Doite")
    b = group_key("Doite Chaqueta Hombre Kanya Azul", None)
    assert a == b == "doite chaqueta hombre kanya" and comparable(a)
    assert group_key("Chili con carne Wasil 380g", "Wasil") == "wasil carne chili 380g"
    assert group_key("Chili con carne Wasil 380g") != group_key("Chili con carne Wasil 800 g")      # el peso importa
    assert group_key("Reloj Garmin Fenix 8 010-02904-00") == "010-02904-00"
    assert not comparable(group_key("Chaqueta impermeable", None))             # sin marca no se compara


def test_food_and_accessory_rules():
    assert min_saving(2_500) == 375                       # 🥫 Wasil: basta ahorrar el 15 %
    assert min_saving(200_000) == 5_000                   # 🧥 chaqueta: $5.000
    assert is_accessory("Correa de silicona para Garmin Fenix 7/8", "relojes")
    assert not is_accessory("Mochila Osprey Atmos 65", "mochilas")      # en outdoor la mochila ES el producto
    assert too_cheap("Garmin Fenix 8 AMOLED 51mm", "relojes", 49_990)
    assert not too_cheap("Garmin Fenix 8 AMOLED 51mm", "relojes", 799_990)
    assert not too_cheap("Wasil Charquicán 380g", "comida_preparada", 990)    # comida barata no es error


JUMPSELLER = """<div class="product-block"><img src="https://images.jumpseller.com/store/a.jpg">
<span class="product-block__brand check-empty">LA SPORTIVA</span> </div> <h2 class="product-block__title">
<a href="/zapato-ultra-raptor-ii-mid-gtx-mujer-everglade" class="product-block__name" title="Ir a X">Zapato Trekking Ultra Raptor II Mid GTX Mujer La Sportiva</a> </h2>
<div class="product-block__pricing"><div class="product-block__price-wrapper"><div class="product-block__price"> $169.900 </div>
<div class="product-block__price product-block__price--old"> $199.900 </div></div></div>
<a href="/calzado?page=3">3</a>"""

WOO = json.dumps([{"id": 18544, "name": "Cocinilla Fire Maple FMS-103", "permalink": "https://teppaoutdoor.cl/producto/cocinilla/",
                   "prices": {"price": "18990", "regular_price": "21990", "currency_minor_unit": 0},
                   "is_in_stock": True, "images": [{"src": "https://teppaoutdoor.cl/i.jpg"}],
                   "categories": [{"name": "Cocina"}]}])


def test_jumpseller_ruta_outdoor():
    from scrapers.outdoor import RutaOutdoorScraper
    res = RutaOutdoorScraper().parse(JUMPSELLER, "https://rutaoutdoor.cl/calzado-mujer")
    p, = res.products
    assert p.key == "rutaoutdoor:zapato-ultra-raptor-ii-mid-gtx-mujer-everglade"
    assert p.price == 169900 and p.list_price == 199900 and p.brand == "La Sportiva" and res.total_pages == 3
    assert RutaOutdoorScraper().page_url("https://rutaoutdoor.cl/carpas", 2).endswith("page=2")


def test_woocommerce_teppa():
    from scrapers.outdoor import TeppaScraper
    assert TeppaScraper().page_url("https://teppaoutdoor.cl/", 2) == \
        "https://teppaoutdoor.cl/wp-json/wc/store/products?per_page=100&page=2"
    p, = TeppaScraper().parse(WOO, "x").products
    assert p.key == "teppa:18544" and p.price == 18990 and p.list_price == 21990
    assert p.in_stock is True and p.store_category == "Cocina"
