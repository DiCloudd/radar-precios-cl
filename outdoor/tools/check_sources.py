"""Prueba la página 1 de cada fuente de sources.toml e imprime cuántos productos trae y en qué categorías caen.

    python tools/check_sources.py            # todas
    python tools/check_sources.py jumbo      # solo una tienda
"""
from __future__ import annotations

import asyncio
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from categories import category_for  # noqa: E402
from fetchers import BrowserPool, HttpFetcher  # noqa: E402
from matcher import group_key  # noqa: E402
from scrapers import SCRAPERS, FetchContext  # noqa: E402


async def main(only: str | None) -> int:
    ctx = FetchContext(HttpFetcher(), BrowserPool())
    bad = 0
    try:
        for src in config.SOURCES:
            if only and src.site != only:
                continue
            res = await SCRAPERS[src.site]().scrape(ctx, src, 1)
            cats = Counter(category_for(src.category, p.name, p.store_category) for p in res.products)
            status = "OK " if res.ok else "ERR"
            bad += not res.ok
            print(f"{status} {src.name:48} {len(res.products):4} prod · {res.method} · "
                  f"{dict(cats)} {res.error or res.skipped or ''}", flush=True)
            for p in res.products[:3]:
                print(f"      ${p.price:>9,} (normal {p.list_price or '-'}) {p.name[:60]} [{p.brand}] -> "
                      f"{group_key(p.name, p.brand, category_for(src.category, p.name, p.store_category))}")
    finally:
        await ctx.http.aclose()
        await ctx.browser.aclose()
    return bad


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else None)) else 0)
