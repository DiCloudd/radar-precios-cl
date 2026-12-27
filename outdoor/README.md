# 🏔️ Radar Outdoor

Monitor 24/7 de **ropa y calzado outdoor, relojes outdoor, equipo de camping, mochilas, comida liofilizada y comida
preparada de supermercado** (Wasil, Wok / Plato Listo de Iansa…) en tiendas chilenas. Misma arquitectura que el
[radar de tecnología](../README.md): historial, comparador entre tiendas, detector de ofertas falsas, alertas 🦖 y
dashboard web. **Costo: $0.**

| | |
|---|---|
| 🏬 Tiendas | Falabella · Doite · Lippi · Patagonia · Andesgear · The North Face · Mountain Hardwear · Wildlama · Atakama Outdoor · Gufo · Jumbo · Santa Isabel |
| 📦 Categorías | 🧥 Ropa · 🥾 Calzado · ⌚ Relojes (Garmin, Suunto, Coros, G-Shock) · ⛺ Camping · 🎒 Mochilas · 🍲 Liofilizados y comida de montaña · 🥫 Comida preparada |
| 🌐 App | https://dicloudd.github.io/radar-precios-cl/outdoor/ |
| ☁️ Hosting | GitHub Actions (workflow `monitor-outdoor`) + GitHub Pages, en el mismo repo que el radar de tecnología |

## Qué cambia respecto al radar de tecnología

- **Tiendas nuevas** (`scrapers/outdoor.py`): una clase por plataforma y una subclase de 1 línea por tienda.
  - Shopify `products.json`: Doite, Lippi, Patagonia, Wildlama, Atakama Outdoor, Gufo
  - VTEX: Mountain Hardwear · Magento 2: Andesgear, The North Face
  - Jumbo y Santa Isabel: JSON-LD del listado, con el precio por mayor ("3+ a $2.330 c/u") como etiqueta
- **Categoría automática** (`categories.py`): las tiendas que venden de todo usan `category = "auto"` y cada producto
  se clasifica por su nombre ("Zapatilla…" → calzado, "Carpa…" → camping, "Wok de Arroz Plato Listo" → comida preparada).
- **Comparador** (`matcher.py`): marca + palabras del modelo ordenadas, sin colores ni tallas; el peso se conserva
  (Wasil 380 g ≠ 800 g). Productos "usados" (Patagonia Worn Wear) quedan aparte.
- **Alertas para productos baratos** (`analysis.py`, `config.py`): una bajada se avisa si ahorra $5.000 **o el 15 % del
  precio** (un Wasil de $2.500 que baja a $2.000 sí avisa). Pisos de "error de precio" por categoría: Fenix/Epix
  bajo $250.000, Forerunner/Instinct bajo $120.000, chaqueta de pluma/Gore-Tex de marca bajo $40.000, etc.
  La comida nunca se marca como "error de precio" por ser barata.
- **SoloTodo apagado** (solo cubre tecnología).

## Uso local

```powershell
cd outdoor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe tools\check_sources.py                       # ¿cada tienda responde? ¿qué trae?
.\.venv\Scripts\python.exe main.py --deep --dry-run --build-site        # prueba completa sin enviar nada
.\.venv\Scripts\python.exe -m pytest -q
```

## Despliegue (ya incluido)

- `.github/workflows/monitor-outdoor.yml`: ventanas de ~12 min encadenadas, igual que `monitor`.
- La BD y el sitio se publican en la rama **`outdoor-site`**. El radar de tecnología, cada vez que publica, copia esa rama
  a `gh-pages/outdoor/`: así no se gastan builds extra de Pages (límite blando 10/h) y su force-push no borra el sitio
  outdoor. Si el radar de tecnología está pausado (`MONITOR_ON_ACTIONS = false`), el outdoor se copia solo a gh-pages.
- **Pausar**: variable de repo `OUTDOOR_ON_ACTIONS = false`.

### 🤖 Telegram (opcional, bot propio)

Un bot de Telegram no puede ser leído por dos monitores a la vez, así que el outdoor usa **otro bot**:

1. En Telegram, **@BotFather** → `/newbot` (ej. "Radar Outdoor") → copia el token.
2. GitHub → *Settings → Secrets and variables → Actions*: `OUTDOOR_TELEGRAM_BOT_TOKEN` = ese token.
3. Envía `/start` a ese bot. Comandos: `/precio wasil`, `/comparar nuptse hombre`, `/objetivo 600000 fenix 8`, `/top`…

Sin ese secreto el radar funciona igual (app y alertas en el dashboard), solo no envía mensajes.

## Tiendas que no se pueden leer desde la nube (dic-2026)

| Tienda | Motivo |
|---|---|
| Lider / Unimarc | PerimeterX / "Access Denied" a IPs de la nube (Lider queda en `sources.toml` desactivada, lista para un nodo en Chile) |
| Decathlon | Cloudflare "Just a moment" |
| Columbia, Casio, Suunto, Coros, Haglöfs | no responden a la nube |
| Marmot, Mammut, Torre | mismo Magento que Andesgear: probables candidatas (probar con `tools/probe.py`) |
