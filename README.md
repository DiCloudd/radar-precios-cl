# 📡 Radar de Precios Chile

Monitor 24/7 de **celulares, notebooks, televisores y consolas** en **13 tiendas chilenas**, con historial, comparador entre tiendas, detector de ofertas falsas, alertas 🦖 Godzilla y dashboard web público. **Costo: $0.**

| | |
|---|---|
| 🏬 Tiendas | Falabella · Paris · PCFactory · Lider · Abc (La Polar) · Hites · Entel · Samsung Store · Apple Store · Motorola Store · Xiaomi Store · MacOnline · Multicentro |
| ⚡ Trampa de errores | listados ordenados de menor a mayor precio, revisados cada ~2 min: un error de precio salta a la página 1 |
| ⚡ Frecuencia | Página 1 de cada tienda cada ~2 min · todas las páginas cada ~20 min · x2 en CyberDay/Black Friday |
| 🧠 Alertas | 💥 errores de precio aunque el producto sea nuevo (−70 % sobre el normal, o "PS5 a $49.990"), bajadas, mínimo histórico *real*, precio objetivo, 🦖 caídas ≥40 % en 24 h, 💥 posibles errores de precio, stock, desaparecidos |
| 🤡 Anti-chanta | detecta precios "normales" inflados y descuentos permanentes |
| 📊 Dashboard | GitHub Pages: ofertas, comparador, gráficos, predicción, salud de tiendas, exportación Excel/CSV |
| ☁️ Hosting | GitHub Actions (ventanas de 12 min cada 15 min, ciclos de ~2 min) + GitHub Pages. Sin tarjeta, sin PC |

> 🏔️ **Nuevo: [Radar Outdoor](outdoor/README.md)** — la misma arquitectura para ropa y equipo outdoor, relojes,
> camping, comida liofilizada y comida preparada (Wasil, Wok de Iansa). App: https://dicloudd.github.io/radar-precios-cl/outdoor/

## Arquitectura

```
sources.toml ─► monitor.py ──► scrapers/<tienda>.py ──► fetchers.py (HTTP liviano · navegador de respaldo)
                    │                                         └─ robots.txt · espaciado por dominio · detección de bloqueo
                    ├─► storage.py   SQLite (historial solo-cambios, ejecuciones, alertas, pausas)
                    ├─► analysis.py  reglas de alerta · 🤡 ofertas falsas · 🔮 predicción
                    ├─► matcher.py   mismo modelo entre tiendas ("samsung galaxy a57 128gb")
                    ├─► notifier.py  Telegram (🦖 con GIF animado)
                    └─► dashboard.py + publisher.py ─► GitHub Pages (data.json, Excel, CSV, respaldo BD)
```

## Uso local

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe main.py --deep --dry-run --build-site   # prueba completa sin enviar nada
.\.venv\Scripts\python.exe -m pytest -q                            # tests
```

Ver todos los comandos: `python main.py --help`.

## Despliegue 24/7 gratis (solo GitHub, sin tarjeta)

- **`.github/workflows/monitor.yml`**: GitHub lanza una *ventana* cada 15 min. Cada ventana dura ~12 min:
  1 ciclo profundo + ciclos rápidos cada ~2 min, publicando el dashboard cada 5 min.
- **Persistencia**: la BD (`data/prices.db.gz`) viaja entre ventanas dentro de la rama `gh-pages`.
- **Secrets** (Settings → Secrets → Actions): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- **Pausar todo**: variable de repo `MONITOR_ON_ACTIONS = false`.
- Límite conocido: desde las IPs de GitHub (EE.UU.) **Paris responde 403**; el monitor lo pausa y reintenta cada vez más espaciado.
  Desde una IP chilena funciona (opciones: correr `run_monitor.bat` en un PC/celular en Chile, o una VM — `deploy/oracle/setup.sh` queda listo por si algún día hay tarjeta de crédito).

## Anti-bloqueo: cómo se evita que te baneen

- **HTTP liviano primero**: lee el JSON que la propia tienda incrusta (Next.js, JSON-LD, Endeca, APIs públicas de su web). 1 petición por página, sin descargar imágenes ni ejecutar JavaScript.
- **Espaciado por dominio** (`DOMAIN_MIN_GAP`) con jitter aleatorio: nunca ráfagas; cada tienda recibe ~1 petición/2 min en modo rápido.
- **robots.txt respetado**: por eso Movistar está desactivada.
- **Si una tienda bloquea, se pausa sola** (15 min → 30 → 60 … máx 6 h) en vez de insistir, y avisa.
- **No se evaden protecciones** (captchas, verificación de cuenta, huellas de navegador). Por eso Ripley y MercadoLibre no están: bloquean explícitamente a clientes automatizados.
- IP chilena (Oracle Santiago) = tráfico que la tienda espera ver.

## Tiendas verificadas (nov-2026)

| Tienda | Fuente de datos | Notas |
|---|---|---|
| Falabella | `__NEXT_DATA__` → `pageProps.results[].prices[]` | respaldos: JSON-LD, DOM `data-*-price` |
| Paris | JSON-LD `ItemList` + tarjetas `data-cnstrc-*` | resetea conexiones al azar → 8 reintentos; solo página 1 |
| PCFactory | API `catalogo/productos/query` (48/página) | categoría completa |
| Lider | `__NEXT_DATA__` → `searchResult.itemStacks` | PerimeterX: a veces desafía → pausa automática |
| Abc / La Polar | SFCC `.price-value[data-value]` (tarjeta/internet/normal) | La Polar redirige a Abc |
| Hites | SFCC `data-gtmselectitem` (precio + tarjeta Hites) | |
| Entel | JSON Endeca `attributes` | incluye cuotas y stock |
| Samsung Store | JSON-LD `ItemList` | |
| Apple Store | tarjetas `rf-hcard` ("Desde $X") | precio base por modelo |
| Motorola Store | API VTEX `catalog_system/pub/products/search` | precio, normal, stock, cuotas |
| Xiaomi Store | JSON-LD `ItemList` | precio "desde" por modelo |
| MacOnline | JSON-LD `Product` por modelo (Spree) | Apple Premium Partner; solo escaneo profundo |
| Multicentro | Shopify `products.json` | |
| ~~Movistar~~ | — | robots.txt prohíbe bots |
| ~~Ripley~~, ~~MercadoLibre~~ | — | bloqueo explícito |

## 🤖 Bot de Telegram

1. En Telegram, habla con **@BotFather** → `/newbot` → copia el token.
2. GitHub → *Settings → Secrets and variables → Actions → New repository secret*: `TELEGRAM_BOT_TOKEN`.
3. Envía `/start` a tu bot: ese chat queda como dueño (no hace falta `TELEGRAM_CHAT_ID`; el bot ignora a cualquier otro chat).

| Comando | Qué hace |
|---|---|
| `/precio galaxy a57` | precios del más barato al más caro, con botones de gráfico |
| `/top` | mayores bajadas 24 h |
| `/comparar iphone 17 256` | mismo modelo en todas las tiendas |
| `/grafico iphone 17` | gráfico PNG del historial |
| `/objetivo 350000 galaxy a57` · `/objetivos` · `/borrar 1` | precios objetivo |
| `/prioridad osmo pocket 4p` · `/prioridades` · `/quitar 1` | ⭐ prioritario en todas las tiendas: aviso al instante si baja de precio o hay posible error |
| `/seguir <link>` · `/siguiendo` · `/dejar 1` | vigilar un producto puntual (stock, desaparece, baja) |
| `/estado` · `/resumen` | salud de tiendas · resumen del día |

Bajo cada alerta: **📊 Historial** · **🎯 Avisar -5 %** · **🔕 24 h**. El bot responde al instante durante cada ventana de GitHub Actions; lo que escribas entre ventanas se contesta al iniciar la siguiente.


## 📱 Usarlo desde el iPhone (sin PC)

Todo corre en GitHub: puedes apagar el computador y cerrar Claude.

1. **App en la pantalla de inicio**: abre https://dicloudd.github.io/radar-precios-cl/ en **Safari** → botón **Compartir** → **Agregar a pantalla de inicio**. Abre a pantalla completa, con ícono propio, y se actualiza sola al abrirla.
2. **Alertas**: en Telegram, chat con tu bot → nombre del bot arriba → **Notificaciones: activadas**. Puedes fijar el chat (desliza a la derecha → 📌).
3. **¿Está funcionando?** En Telegram envía `/estado`, o mira "🕒 actualizado hace X min" en la app. Si dice más de 1 hora, revisa la pestaña *Actions* del repo (también desde la app GitHub para iPhone): ahí puedes presionar **Run workflow** en `monitor` para reactivarlo.
4. **Pausar todo**: GitHub → *Settings → Secrets and variables → Actions → Variables* → `MONITOR_ON_ACTIONS = false`.

## 🦖 Errores de precio: cómo funciona

1. **Detección** (cada ~2–4 min en las listas ⚡ "menor a mayor"): descuento ≥70 % sobre un precio normal alto, precio absurdo para la categoría ("PS5 a $49.990"), caída ≥40 % en 24 h o muy bajo la mediana de otras tiendas.
2. **✅ Verificación instantánea** (~15 s después): segunda lectura del mismo listado + ficha del producto (precio y stock) en Apple, Hites, MacOnline, Motorola, Multicentro, Samsung y Xiaomi. Falabella, PCFactory, Abc y Entel se confirman por el listado (sus fichas no se pueden leer desde la nube). Si la tienda ya lo corrigió, **no te molesta** (queda en el salón de la fama).
3. **🦖 Aviso** con GIF, el veredicto (✅ confirmado / ⚠️ sin confirmar) y botones.
4. **🎯 Modo caza**: relee el producto cada ~30 s durante 10 min y avisa si lo corrigen, se agota, lo retiran o sigue activo.
5. **🏆 Salón de la fama** (app y `/errores` en Telegram): cada error, cuánto duró y cuánto ahorraba.

`python main.py --selftest` (o *Actions → selftest*, corre solo cada día) verifica un producto real por tienda.

## 📦 Categorías

📱 Celulares · 💻 Notebooks · 📺 Televisores · 🎮 Consolas · 📲 Tablets · 🎧 Audífonos · ⌚ Smartwatches · 🧊 Electro (refrigeradores y lavadoras). Las ⚡ de las 4 últimas se revisan cada 2 ciclos rápidos para no recargar las tiendas.

## 🤡 Ranking de tiendas chantas

En la pestaña *Chantas*: índice 0–100 = 60 % descuentos inflados detectados con historial (necesita ~7 días) + 40 % descuento "tachado" promedio que anuncia cada tienda.
