import httpx, re, json, sys, time
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
H={"User-Agent":UA,"Accept-Language":"es-CL,es;q=0.9"}
c=httpx.Client(headers=H,follow_redirects=True,timeout=30)
def ld(t):
    out=[]
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>',t,re.S):
        try: out.append(json.loads(m.group(1)))
        except Exception as e: out.append(f"ERR {e}")
    return out
for url in sys.argv[1:]:
    print("=====",url)
    try: r=c.get(url)
    except Exception as e: print("ERR",e); continue
    t=r.text; print(r.status_code,len(t),r.headers.get("content-type"))
    if "json" in (r.headers.get("content-type") or ""):
        print(t[:1500]); continue
    hints=[h for h in ["Magento","mage/","Shopify","vtex","woocommerce","__NEXT_DATA__","self.__next_f","PrestaShop","jumpseller","bsale","odoo","window.__INITIAL","nuxt","salesforce","demandware","dwvar","data-gtm","data-product-id","impulse","ecommerce\":","algolia","searchspring","klevu","doofinder"] if h.lower() in t.lower()]
    print("hints",hints)
    L=ld(t)
    for x in L[:6]:
        s=json.dumps(x,ensure_ascii=False); print("LD",s[:1200])
    for m in list(re.finditer(r"\$\s?\d{1,3}(?:\.\d{3})+",t))[:3]:
        print("PRICECTX",re.sub(r"\s+"," ",t[max(0,m.start()-700):m.end()+200]))
    for k in ["data-product","product-item","productId","\"sku\""]:
        i=t.find(k)
        if i>=0: print("CTX",k,re.sub(r"\s+"," ",t[max(0,i-200):i+600]))
    time.sleep(2)
