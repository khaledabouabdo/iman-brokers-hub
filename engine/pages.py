"""Write the two hub pages from one data object.
- index.html: the client page. Commission and broker-only offers (cash bonus) are taken out of its data,
  so a client can't find them in the page source. ?view=broker on this page only shows a note that the
  broker view has a new link.
- BROKER_PAGE: the broker page, with commission and agency offers. Not linked from the client page,
  and marked noindex so search engines don't list it. Served at SITE + "/" + the name without ".html"."""
import copy, json, os

SITE = "https://iman-live-availability.khaledmohamed.ae"
BROKER_PAGE = "brokers-jbem1wqx38.html"

HEAD = {
    "client": {"title": "Iman Developers · Live Availability",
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
        p["commission"] = ""
    ex = d.get("extras", {})
    ex["current_offers"] = [o for o in ex.get("current_offers", []) if o.get("audience") != "agent"]
    return d

def render(template, data, mode):
    h = HEAD[mode]
    d = data if mode == "broker" else client_data(data)
    html = (template.replace("__TITLE__", h["title"]).replace("__DESC__", h["desc"])
            .replace("__ROBOTS__", h["robots"]).replace("__OGURL__", h["url"]).replace("__VIEW__", h["view"]))
    return html.replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("<", "\\u003c"))

def write_pages(data, out):
    """out is the client page path (index.html); the broker page goes next to it."""
    template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")).read()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    client = render(template, data, "client")
    open(out, "w").write(client)
    open(os.path.join(os.path.dirname(os.path.abspath(out)), BROKER_PAGE), "w").write(render(template, data, "broker"))
    return len(client)
