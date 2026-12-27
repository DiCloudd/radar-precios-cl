"""Registro de extractores por tienda (patrón Strategy)."""
from __future__ import annotations

from .base import FetchContext, Scraper
from .falabella import FalabellaScraper
from .lider import LiderScraper
from .outdoor import (AndesgearScraper, AtakamaScraper, DiscoveryScraper, DoiteScraper, GnomoScraper, GufoScraper,
                      JumboScraper, KanoScraper, KuhlScraper, LaCumbreScraper, LippiScraper, LukoutScraper,
                      MammutScraper, MarmotScraper, MerrellScraper, MountainHardwearScraper, PatagoniaScraper,
                      RutaOutdoorScraper, SalomonScraper, SantaIsabelScraper, StanleyScraper, TheNorthFaceScraper,
                      VolkanicaScraper, WildlamaScraper)
from .paris import ParisScraper
from .product_page import ProductPageScraper

SCRAPERS: dict[str, type[Scraper]] = {
    cls.site: cls for cls in (
        FalabellaScraper, ParisScraper, LiderScraper, ProductPageScraper,
        DoiteScraper, LippiScraper, PatagoniaScraper, WildlamaScraper, AtakamaScraper, GufoScraper,
        MountainHardwearScraper, AndesgearScraper, TheNorthFaceScraper, JumboScraper, SantaIsabelScraper,
        VolkanicaScraper, GnomoScraper, KanoScraper, DiscoveryScraper, StanleyScraper, SalomonScraper, KuhlScraper,
        MerrellScraper, LukoutScraper, RutaOutdoorScraper, MarmotScraper, MammutScraper, LaCumbreScraper,
    )
}

SITE_LABELS = {k: v.label for k, v in SCRAPERS.items()}

__all__ = ["SCRAPERS", "SITE_LABELS", "FetchContext", "Scraper"]
