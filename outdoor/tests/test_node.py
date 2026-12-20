"""🇨🇱 Nodo de Chile: el PC exporta lo que leyó y la nube lo integra con las mismas reglas."""
import asyncio
import gzip
import json

import config
import node
from models import Product
from storage import PriceStore, now_iso




