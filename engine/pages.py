"""Write the two hub pages from one data object.
- index.html: the client page. Commission and broker-only offers (cash bonus) are taken out of its data,
  so a client can't find them in the page source. ?view=broker on this page only shows a note that the
  broker view has a new link.
- BROKER_PAGE: the broker page, with commission and agency offers. Not linked from the client page,
  and marked noindex so search engines don't list it. Served at SITE + "/" + the name without ".html"."""
import copy, json, os, re

SITE = "https://iman-live-availability.khaledmohamed.ae"
BROKER_PAGE = "brokers-jbem1wqx38.html"

HEAD = {
    "client": {"title": "Iman Developers Units for Sale in Dubai | Live Availability",
               "desc": "Live availability across Iman Developers' projects: prices, discounts, payment plans and brochures. Updated daily.",
               "robots": "", "url": SITE + "/", "view": ""},
    "broker": {"title": "Iman's Brokers Hub · Khaled Mohamed",
               "desc": "Live availability across Iman Developers' projects: prices, discounts, payment plans, commission and brochures. Updated daily.",
               "robots": '<meta name="robots" content="noindex,nofollow">',
               "url": SITE + "/" + BROKER_PAGE[:-5], "view": "broker"},
}

def client_data(data):
    d = copy.deepcopy(data)
    for p in d["projects"]:
        p.pop("commission", None)
    ex = d.get("extras", {})
    ex["current_offers"] = [o for o in ex.get("current_offers", []) if o.get("audience") != "agent"]
    ex.pop("form", None)  # broker registration form
    return d

SEO = """<link rel="canonical" href="%s/">
<script type="application/ld+json">%s</script>""" % (SITE, json.dumps({
    "@context": "https://schema.org", "@type": "RealEstateAgent", "@id": SITE + "/#agent",
    "name": "Khaled Mohamed, Iman Developers", "url": SITE + "/", "image": SITE + "/img/element.jpg",
    "description": HEAD["client"]["desc"],
    "areaServed": {"@type": "City", "name": "Dubai", "address": {"@type": "PostalAddress", "addressCountry": "AE"}},
    "parentOrganization": {"@type": "Organization", "name": "Iman Developers"}}, ensure_ascii=False))

# Template markers: @@B{...}B@@ is broker page only, @@C{...}C@@ is client page only. The other page's
# parts are cut out when building, so the client file never contains them (not even hidden).
def pick(template, mode):
    keep, cut = ("B", "C") if mode == "broker" else ("C", "B")
    t = re.sub(r"@@%s\{.*?\}%s@@" % (cut, cut), "", template, flags=re.S)
    t = t.replace("@@%s{" % keep, "").replace("}%s@@" % keep, "")
    assert "@@B" not in t and "@@C" not in t and "B@@" not in t and "C@@" not in t, "unbalanced template markers"
    return t

FORBIDDEN = re.compile(r"commission|عمول|cash ?bonus|bonusOf|مكافأة|chat\.whatsapp\.com|" + re.escape(BROKER_PAGE[:-5]), re.I)
def check_client(html):
    m = FORBIDDEN.search(html)
    if m: raise SystemExit("STOP: broker-only content in the client page: ..." + html[max(0, m.start()-60):m.end()+60])
    if len(re.findall(r"<h1\b", html)) != 1: raise SystemExit("STOP: the client page must have exactly one H1")

def render(template, data, mode):
    h = HEAD[mode]
    d = data if mode == "broker" else client_data(data)
    html = (pick(template, mode).replace("__SEO__\n", SEO + "\n" if mode == "client" else "").replace("__TITLE__", h["title"]).replace("__DESC__", h["desc"])
            .replace("__ROBOTS__", h["robots"]).replace("__OGURL__", h["url"]).replace("__VIEW__", h["view"]))
    return html.replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("<", "\\u003c"))

def write_pages(data, out):
    """out is the client page path (index.html); the broker page goes next to it."""
    template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")).read()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    client = render(template, data, "client")
    check_client(client)
    open(out, "w").write(client)
    open(os.path.join(os.path.dirname(os.path.abspath(out)), BROKER_PAGE), "w").write(render(template, data, "broker"))
    root = os.path.dirname(os.path.abspath(out))
    open(os.path.join(root, "robots.txt"), "w").write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE)
    open(os.path.join(root, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>%s/</loc><lastmod>%s</lastmod></url>\n</urlset>\n' % (SITE, data["today"]))
    return len(client)
