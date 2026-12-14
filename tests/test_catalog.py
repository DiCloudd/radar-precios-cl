"""📦 products.json compacto: pesa menos y la app lo vuelve a armar igual."""
from dashboard import _flat_runs, catalog_payload


def _p(key, url, image, missing=None):
    return {"key": key, "url": url, "image": image, "first": "2026-12-01T10:00:59", "last": "2026-12-14T08:30:12",
            "missing": missing, "hist": [["2026-12-01T10:00", 5]], "pred": {"label": "x", "best_weekday": None}}


def test_flat_runs_keeps_step_shape():
    h = [["a", 5], ["b", 5], ["c", 5], ["d", 4], ["e", 4], ["f", 4], ["g", 6]]
    assert _flat_runs(h) == [["a", 5], ["c", 5], ["d", 4], ["f", 4], ["g", 6]]
    assert _flat_runs([["a", 1]]) == [["a", 1]]


def test_catalog_payload_is_columnar_and_lossless_for_links(monkeypatch):
    import dashboard
    monkeypatch.setattr(dashboard, "PREFIX_MIN", 2)
    prods = [_p(f"f:{i}", f"https://www.falabella.com/falabella-cl/product/{i}/slug", f"https://media.f.com/CL/{i}_01")
             for i in range(3)] + [_p("x:1", "https://otra.cl/a", None, missing="2026-12-10")]
    c = catalog_payload(prods)
    assert c["cols"][0] == "key" and len(c["rows"]) == 4
    rebuilt = []
    for r in c["rows"]:
        p = dict(zip(c["cols"], r))
        for k in ("url", "image"):
            if isinstance(p[k], list):
                p[k] = c["prefixes"][p[k][0]] + p[k][1]
        rebuilt.append(p)
    assert [p["url"] for p in rebuilt] == [p["url"] for p in prods]
    assert [p["image"] for p in rebuilt] == [p["image"] for p in prods]
    assert isinstance(c["rows"][0][c["cols"].index("url")], list)          # se abrevió
    assert rebuilt[0]["last"] == "2026-12-14T08:30" and rebuilt[0]["pred"] == {"label": "x"}
    assert rebuilt[3]["hist"] == [] and rebuilt[3]["pred"] is None         # ya no está en la tienda
    assert catalog_payload([])["rows"] == []
