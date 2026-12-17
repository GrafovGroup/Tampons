#!/usr/bin/env python3
"""Offline extraction and audit of Tampons.ca. Never fetch a URL or execute site code."""

import argparse
from collections import Counter, defaultdict, deque
import csv
import hashlib
from html.parser import HTMLParser
import json
import io
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup, Comment, NavigableString
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "archive/original"
CONTENT = ROOT / "archive/content"
DOCS = ROOT / "docs/seo"
ORIGIN = "https://tampons.ca"
HEADINGS = ["h1", "h2", "h3", "h4", "h5", "h6"]
GROUP = {
    "services": "services",
    "products": "products",
    "produits": "products",
    "industries": "industries",
    "guides": "guides",
    "blog": "articles",
    "blogue": "articles",
    "service-areas": "cities",
    "zones-desservies": "cities",
    "menstrual-equity-laws": "jurisdictions",
    "lois-equite-menstruelle": "jurisdictions",
}
INTENT = {
    "services": "Compare service scope and schedules",
    "products": "Choose a product or format",
    "industries": "Find a program for this type of facility",
    "guides": "Plan a purchase or service",
    "articles": "Answer a specific operational question",
    "cities": "Find local route coverage",
    "jurisdictions": "Understand published regional rules",
    "directories": "Explore related options",
    "home": "Identify the supplier and request pricing",
    "contact": "Contact a service advisor",
    "quote": "Request pricing",
    "legal": "Review company policies",
    "faq": "Find answers",
    "company": "Evaluate the supplier and process",
}


def category(path):
    route = path.strip("/").split("/")
    if route[0] == "fr":
        route.pop(0)
    if not route or not route[0]:
        return "home"
    if route[0] in GROUP:
        return "directories" if len(route) == 1 else GROUP[route[0]]
    if route[0] in ("get-a-quote", "demander-une-soumission"):
        return "quote"
    if route[0] in ("terms", "privacy", "conditions", "confidentialite"):
        return "legal"
    return route[0] if route[0] in ("contact", "faq") else "company"


def clean(text):
    return " ".join(text.split())


def txt(node):
    if not node:
        return ""
    # Keep inline punctuation adjacent, but separate lines, components and layout labels.
    if node.name in ("p", "li", "blockquote", "strong", "em", "span"):
        return clean(node.get_text())
    return clean(node.get_text(" ", strip=True))


def compact(text):
    return re.sub(r"\s+", "", text)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(node):
    return node.find_all(recursive=False)


def aspath(url):
    if not url:
        return ""
    u = urlsplit(url)
    return (u.path or "/") if u.hostname in (None, "tampons.ca", "www.tampons.ca") else url


def attributes(tag):
    return {k: " ".join(v) if isinstance(v, list) else v for k, v in tag.attrs.items()}


class BodyReader(HTMLParser):
    """Independent cross-check without BeautifulSoup or the lxml tree builder."""

    def __init__(self):
        super().__init__()
        self.regions = set()
        self.text = []
        self.links = []
        self.meta = []
        self.headlinks = []
        self.schema = []
        self.jsonld = False

    def handle_starttag(self, name, attrs):
        a = dict(attrs)
        if name in ("body", "script", "style"):
            self.regions.add(name)
        if name == "script" and a.get("type") == "application/ld+json":
            self.jsonld = True
        if name == "a" and "href" in a:
            self.links.append(a["href"])
        if name == "meta":
            self.meta.append(a)
        if name == "link":
            self.headlinks.append(a)

    def handle_endtag(self, name):
        if name == "script":
            self.jsonld = False
        self.regions.discard(name)

    def handle_data(self, data):
        if self.regions == {"body"}:
            self.text.append(data)
        if self.jsonld:
            self.schema.append(json.loads(data))


def table_for(node):
    """Preserve both HTML tables and row grids built from nested divs."""
    if node.name == "table":
        return [[txt(cell) for cell in tr.find_all(["th", "td"])] for tr in node.find_all("tr")]
    if "spec-table" in node.get("class", []):
        header, grid = rows(node)
        cols = [txt(c) for c in rows(header)]
        data = [txt(c) for c in rows(grid)]
        return [cols, *(data[i : i + len(cols)] for i in range(0, len(data), len(cols)))]
    if node.name == "div":
        r = rows(node)
        if (
            len(r) > 1
            and all("grid-template-columns:" in x.get("style", "") for x in r)
            and "f-mono" in r[0].get("class", [])
        ):
            return [[txt(cell) for cell in rows(row)] for row in r]
    return None


def blocks(node):
    """Represent the copy in DOM order. Keep body text exactly once in this stream."""
    if isinstance(node, Comment):
        return
    if isinstance(node, NavigableString):
        if clean(str(node)):
            yield {"kind": "text", "text": clean(str(node))}
        return
    tag = node.name
    if tag in ("script", "style"):
        return
    if tag in ("table", "div") and (cells := table_for(node)):
        assert all(len(c) == len(cells[0]) for c in cells), cells
        yield {"kind": "table", "columns": cells[0], "rows": cells[1:]}
        return
    if tag in [
        *HEADINGS,
        "p",
        "li",
        "blockquote",
        "button",
        "option",
        "textarea",
        "input",
        "a",
        "img",
        "dt",
        "dd",
        "time",
    ] or (tag == "span" and not node.find(["a", "button", "select", "input", "textarea", "span"])):
        b = {"kind": tag, "text": txt(node)}
        for k in (
            "id",
            "href",
            "alt",
            "src",
            "aria-label",
            "name",
            "type",
            "value",
            "placeholder",
            "datetime",
        ):
            if k in node.attrs:
                b[k] = node.get(k)
        if b["text"] or len(b) > 2:
            yield b
        return
    for child in node.children:
        yield from blocks(child)


def blocktext(b):
    if b["kind"] == "table":
        return " ".join(x for row in [b["columns"], *b["rows"]] for x in row)
    return b["text"]


def markdown(page):
    out = [f'[{page["url"]}]({page["url"]})', ""]
    for section in page["regions"]:
        if section["kind"] != "main":
            continue
        for b in section["blocks"]:
            kind = b["kind"]
            if kind == "table":

                def row(cells):
                    return "| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |"

                out += [row(b["columns"]), row(["---"] * len(b["columns"]))]
                out += [row(r) for r in b["rows"]]
            elif kind in HEADINGS:
                out.append("#" * int(kind[1]) + " " + b["text"])
            elif kind == "a":
                out.append(f'[{b["text"]}]({urljoin(page["url"], b["href"])})')
            elif kind == "li":
                out.append("- " + b["text"])
            elif kind == "blockquote":
                out.append("> " + b["text"])
            elif b["text"]:
                out.append(b["text"])
            else:
                continue
            out.append("")
    text = "\n".join(out)
    text = text.replace("\n\n/\n\n", " / ").replace("\n\n—\n\n", " — ")
    return text.replace("\n\n.\n", ".\n")


def parse(f):
    path = "/" + f.parent.relative_to(ORIG).as_posix().removesuffix(".")
    html = f.read_text(encoding="utf-8")
    doc = BeautifulSoup(html, "lxml")
    langs = {x["hreflang"]: x["href"] for x in doc.select("link[hreflang][href]")}
    lang = doc.html["lang"]
    canonical = doc.select_one('link[rel="canonical"]')
    meta = {x.get("property", x.get("name", "")): x["content"] for x in doc.select("meta[content]")}
    schema = [json.loads(x.string) for x in doc.select('script[type="application/ld+json"]')]
    types = [t for s in schema for t in (s["@type"] if isinstance(s["@type"], list) else [s["@type"]])]
    page = dict(
        path=path,
        url=ORIGIN + path,
        language=lang,
        category=category(path),
        source=str(f.relative_to(ROOT)),
        source_sha256=sha(f.read_bytes()),
        title=txt(doc.title),
        description=meta.get("description", ""),
        robots=meta.get("robots", ""),
        canonical=canonical["href"] if canonical else "",
        alternates=langs,
        meta=[attributes(t) for t in doc.select("meta")],
        link_tags=[attributes(t) for t in doc.select("link")],
        json_ld=schema,
        schema_types=types,
        headings=[
            dict(level=int(c.name[1]), text=txt(c), id=c.get("id", "")) for c in doc.find_all(HEADINGS)
        ],
        anchors=[],
        regions=[],
        tables=[],
        faqs=[],
        amounts=[],
        quotations=[],
        images=[attributes(x) for x in doc.select("img")],
    )
    for sub in rows(doc.body):
        if sub.name in ("script", "style"):
            continue
        kind = "loader" if sub.has_attr("data-loader") else ("cta" if sub.name == "section" else sub.name)
        for node in (rows(sub) if kind == "main" else [sub]):
            bb = list(blocks(node))
            if not bb:
                continue
            page["regions"].append(dict(kind=kind, blocks=bb))
            title = ""
            for b in bb:
                if b["kind"] in HEADINGS:
                    title = b["text"]
                elif b["kind"] == "table":
                    page["tables"].append(dict(heading=title, columns=b["columns"], rows=b["rows"]))
                elif b["kind"] == "blockquote":
                    page["quotations"].append(b["text"])
                if re.search(r"\$|\bCAD\b", blocktext(b)):
                    page["amounts"].append(dict(heading=title, text=blocktext(b)))
    for c in doc.select("a[href]"):
        target = urlsplit(urljoin(page["url"], c["href"]))
        internal = target.hostname in ("tampons.ca", "www.tampons.ca")
        region = c.find_parent(["header", "main", "footer"])
        page["anchors"].append(
            dict(
                region=region.name if region else "outside",
                text=txt(c),
                href=c["href"],
                aria_label=c.get("aria-label", ""),
                internal=internal,
                destination=target.path or "/" if internal else target.geturl(),
                query=target.query,
                fragment=unquote(target.fragment),
            )
        )
    for c in doc.main.select('button[aria-controls^="faq-answer"]'):
        panel = doc.main.find(id=c["aria-controls"])
        page["faqs"].append(
            dict(
                format="accordion",
                question=txt(c.find("span")),
                answer=txt(panel.find("p")),
                expanded=c["aria-expanded"] == "true",
            )
        )
    for c in doc.main.select("h3"):
        if txt(c).endswith("?") and c.find_next_sibling("p"):
            page["faqs"].append(dict(format="inline", question=txt(c), answer=txt(c.find_next_sibling("p"))))
    if category(path) == "cities":
        h = doc.main.find_all("h2")
        law = next(
            a
            for a in page["anchors"]
            if a["region"] == "main"
            and a["href"].startswith(("/menstrual-equity-laws/", "/fr/lois-equite-menstruelle/"))
        )
        page["local"] = dict(
            province_code=re.search(r"\b[A-Z]{2}\b", law["text"])[0],
            jurisdiction=law["href"],
            note=txt(h[0].find_next_sibling("p")),
            sectors=[txt(c) for c in h[1].parent.select("div > span")],
            districts=[txt(c) for c in h[2].parent.select("span.chip")],
        )
    if path in ("/service-areas", "/fr/zones-desservies"):
        page["coverage"] = [
            dict(label=txt(c.find("div")), children=[a["href"] for a in c.select("a[href]")], text=txt(c))
            for c in doc.main.select("[data-tile]")
        ]
    if category(path) == "articles":
        page["article"] = next(s for s in schema if "Article" in s["@type"])
    page["switches"] = {txt(a): a["href"] for a in doc.select("header a[href]") if txt(a) in ("EN", "FR")}
    page["section_text"] = "\n\n".join(
        blocktext(b) for r in page["regions"] if r["kind"] == "main" for b in r["blocks"] if blocktext(b)
    )
    # Fail loudly on missing, duplicated or rearranged copy. White space between
    # adjacent inline and layout nodes is normalized in the editable records.
    reader = BodyReader()
    reader.feed(html)
    reader.close()
    text1 = compact("".join(reader.text))
    text2 = compact("".join(blocktext(b) for r in page["regions"] for b in r["blocks"]))
    assert text1 == text2, (path, len(text1), len(text2))
    assert compact(doc.main.get_text()) == compact(page["section_text"]), path
    assert reader.links == [a["href"] for a in page["anchors"]], path
    assert reader.meta == page["meta"], path
    assert reader.headlinks == page["link_tags"], path
    assert reader.schema == schema, path
    page["copy_sha256_without_whitespace"] = sha(text1.encode())
    page["copy_codepoints_without_whitespace"] = len(text1)
    ids = Counter(c.get("id") for c in doc.select("[id]"))
    return page, ids, meta


def jsontext(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def csvtext(records):
    f = io.StringIO(newline="")
    w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(records)
    return f.getvalue()


def schema_urls(obj, key=""):
    """Return each internal site URL, including those nested in arrays."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from schema_urls(v, key + "." + k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from schema_urls(v, f"{key}[{i}]")
    elif isinstance(obj, str) and obj.startswith(ORIGIN):
        yield key, obj


def depths(pages):
    graph, incoming = defaultdict(set), defaultdict(set)
    for p, pg in pages.items():
        for a in pg["anchors"]:
            dest = a["destination"]
            if a["internal"] and p != dest and dest in pages:
                graph[p].add(dest)
                incoming[dest].add(p)
    distance = {"/": 0, "/fr": 0}
    q = deque(distance)
    while q:
        p = q.popleft()
        for dest in sorted(graph[p]):
            if dest not in distance:
                distance[dest] = distance[p] + 1
                q.append(dest)
    return graph, incoming, distance


def export(check):
    output = {}

    def write(path, text):
        if path in output:
            raise ValueError(f"Path collision {path}")
        output[path] = text.encode("utf-8")

    responses = {
        r["url"]: r
        for r in map(json.loads, (ROOT / "archive/responses.jsonl").read_text(encoding="utf-8").splitlines())
        if r["mode"] == "get"
    }
    sitemap = {}
    for entry in ET.parse(ORIG / "sitemap.xml").getroot():
        sitemap[aspath(entry.findtext("{*}loc"))] = entry.findtext("{*}lastmod")

    pages, ids, metas = {}, {}, {}
    for f in sorted(ORIG.rglob("index.html")):
        pg, ident, m = parse(f)
        p = pg["path"]
        pages[p], ids[p], metas[p] = pg, ident, m
        assert responses[pg["url"]]["sha256"] == pg["source_sha256"], p
    assert set(sitemap) <= set(pages)
    graph, incoming, distance = depths(pages)
    directory = {}
    for p, pg in pages.items():
        for region in pg.get("coverage", []):
            for i, child in enumerate(region["children"], 1):
                directory[child] = dict(directory=p, group=region["label"], position_in_group=i)
        for obj in pg["json_ld"]:
            if obj["@type"] == "ItemList":
                assert obj["numberOfItems"] == len(obj["itemListElement"])
                for item in obj["itemListElement"]:
                    directory[aspath(item["url"])] = dict(
                        directory=p, position=item["position"], label=item["name"]
                    )
    index, search, pairs, inventories = {}, [], [], defaultdict(list)
    localized = {"en": defaultdict(list), "fr": defaultdict(list)}
    for p, pg in sorted(pages.items()):
        lang = pg["language"]
        loc = lang[:2]
        k = pg["category"]
        basename = p.rsplit("/", 1)[-1] if k != "home" else "index"
        stem = f"{loc}/{k}/{basename}"
        hrefs = {l: aspath(v) for l, v in pg["alternates"].items()}
        other = hrefs["fr-CA" if loc == "en" else "en-CA"]
        reciprocal = (
            hrefs[lang] == p
            and other in pages
            and pages[other]["alternates"] == pg["alternates"]
            and hrefs["x-default"] == hrefs["en-CA"]
        )
        switches = pg["switches"] == {"EN": hrefs["en-CA"], "FR": hrefs["fr-CA"]}
        if loc == "en":
            pairs.append(
                dict(
                    category=k,
                    en_CA=p,
                    fr_CA=other,
                    x_default=hrefs["x-default"],
                    reciprocal=reciprocal,
                    en_title=pg["title"],
                    fr_title=pages[other]["title"],
                    en_headings=len(pg["headings"]),
                    fr_headings=len(pages[other]["headings"]),
                    en_faqs=len(pg["faqs"]),
                    fr_faqs=len(pages[other]["faqs"]),
                    en_anchors=len(pg["anchors"]),
                    fr_anchors=len(pages[other]["anchors"]),
                )
            )
        index[p] = dict(
            json=stem + ".json",
            markdown=stem + ".md",
            category=k,
            language=lang,
            translation=other,
            title=pg["title"],
        )
        m = metas[p]
        h1 = [h["text"] for h in pg["headings"] if h["level"] == 1]
        h2 = [h["text"] for h in pg["headings"] if h["level"] == 2]
        breadcrumb = next((x["itemListElement"] for x in pg["json_ld"] if x["@type"] == "BreadcrumbList"), [])
        label = breadcrumb[-1]["name"] if breadcrumb else h1[0]
        summary = next(
            (
                b["text"]
                for r in pg["regions"]
                if r["kind"] == "main"
                for b in r["blocks"]
                if b["kind"] == "p"
            ),
            "",
        )
        common = dict(path=p, language=lang, category=k)
        inventories["pages"].append(
            dict(
                **common,
                title=pg["title"],
                description=pg["description"],
                h1=" | ".join(h1),
                h2=" | ".join(h2),
                title_topic=pg["title"].split(" | ")[0],
                inferred_intent=INTENT[k],
                canonical=pg["canonical"],
                self_canonical=aspath(pg["canonical"]) == p,
                en_CA=pg["alternates"]["en-CA"],
                fr_CA=pg["alternates"]["fr-CA"],
                x_default=pg["alternates"]["x-default"],
                links_back=reciprocal,
                switch_en=pg["switches"].get("EN"),
                switch_fr=pg["switches"].get("FR"),
                switch_matches=switches,
                robots=pg["robots"],
                googlebot=m.get("googlebot"),
                sitemap_lastmod=sitemap.get(p, ""),
                clicks_from_home=distance.get(p, "unreachable"),
                other_pages_linking=len(incoming[p]),
                links_to_other_pages=len(graph[p]),
                anchor_count=len(pg["anchors"]),
                headings=len(pg["headings"]),
                image_occurrences=len(pg["images"]),
                schema_types=" | ".join(pg["schema_types"]),
                json_ld_scripts=len(pg["json_ld"]),
                faqs=len(pg["faqs"]),
                breadcrumbs=" > ".join(i["name"] for i in breadcrumb),
                og_title=m.get("og:title"),
                og_description=m.get("og:description"),
                og_type=m.get("og:type"),
                og_url=m.get("og:url"),
                og_locale=m.get("og:locale"),
                og_image=m.get("og:image"),
                twitter_card=m.get("twitter:card"),
                twitter_title=m.get("twitter:title"),
                twitter_description=m.get("twitter:description"),
                twitter_image=m.get("twitter:image"),
                google_verification_tag="google-site-verification" in m,
                json=stem + ".json",
                markdown=stem + ".md",
            )
        )
        slash = responses[pg["url"] + "/"] if p != "/" else None
        inventories["migration"].append(
            dict(
                old_url=pg["url"],
                status=responses[pg["url"]]["status"],
                retained_url=pg["url"],
                action="Serve unchanged",
                alternate=ORIGIN + other,
                slash_variant=p + "/" if p != "/" else "",
                expected_slash_status=slash["status"] if slash else "",
                slash_target=aspath(slash["final_url"]) if slash else "",
                review=(
                    "Repair middle JSON-LD breadcrumb to /fr/zones-desservies"
                    if loc == "fr" and k == "cities"
                    else ""
                ),
            )
        )
        for n, a in enumerate(pg["anchors"], 1):
            dest = a["destination"]
            if not a["internal"]:
                verdict = "external"
            elif dest not in pages:
                verdict = "unresolved"
            elif a["fragment"] and a["fragment"] not in ids[dest]:
                verdict = "fragment missing"
            else:
                verdict = "resolved"
            inventories["links"].append(dict(source=p, ordinal=n, **a, check=verdict))
            prefix = "/fr" if loc == "fr" else ""
            law_hub = "/fr/lois-equite-menstruelle" if loc == "fr" else "/menstrual-equity-laws"
            proposed, reason = "", ""
            if a["region"] == "footer" and a["text"] in (
                "Guides",
                "Industries",
                "Secteurs",
                "Laws by province",
                "Lois par province",
            ):
                proposed = dest.rsplit("/", 1)[0]
                reason = "Footer category label opens a single detail page"
            if k == "jurisdictions" and a["text"].startswith("+ 8"):
                proposed = law_hub
                reason = "Additional jurisdictions link opens Manitoba"
            if k == "home" and a["region"] == "main":
                proposed = (
                    {
                        "/get-a-quote": "/services",
                        "/fr/demander-une-soumission": "/fr/services",
                        prefix + "/industries/offices": prefix + "/industries",
                        law_hub + "/ontario": law_hub,
                    }.get(dest, "")
                    if a["text"].startswith(
                        ("All ", "Tous ", "Read the rules", "Lire les règles", "See full", "Voir la portée")
                    )
                    else ""
                )
                if proposed:
                    reason = "Homepage overview link opens a form or a single detail page"
            if proposed:
                assert proposed in pages
                inventories["review"].append(
                    dict(
                        path=p,
                        region=a["region"],
                        label=a["text"],
                        original=dest,
                        suggested=proposed,
                        reason=reason,
                    )
                )
        for n, obj in enumerate(pg["json_ld"]):
            for key, url in schema_urls(obj):
                inventories["schema-links"].append(
                    dict(
                        source=p,
                        script=n + 1,
                        schema_type=(
                            " | ".join(obj["@type"]) if isinstance(obj["@type"], list) else obj["@type"]
                        ),
                        field=key,
                        url=url,
                        status=responses[ORIGIN + aspath(url)]["status"],
                        result="captured" if aspath(url) in pages else "missing",
                        proposed_url=(
                            ORIGIN + "/fr/zones-desservies" if aspath(url) == "/fr/service-areas" else ""
                        ),
                    )
                )
        faq_schema = [
            (q["name"], q["acceptedAnswer"]["text"])
            for s in pg["json_ld"]
            if s["@type"] == "FAQPage"
            for q in s["mainEntity"]
        ]
        assert Counter(faq_schema) == Counter((q["question"], q["answer"]) for q in pg["faqs"]), p
        for n, faq in enumerate(pg["faqs"], 1):
            inventories["faq"].append(
                dict(
                    **common,
                    number=n,
                    format=faq["format"],
                    question=faq["question"],
                    answer=faq["answer"],
                    same_in_json_ld=True,
                )
            )
        for amount in pg["amounts"]:
            inventories["amounts"].append(dict(**common, **amount))
        for n, t in enumerate(pg["tables"], 1):
            for i, row in enumerate(t["rows"], 1):
                values = {}
                for j in range(4):
                    values[f"header_{j+1}"] = t["columns"][j] if len(t["columns"]) > j else ""
                    values[f"value_{j+1}"] = row[j] if len(row) > j else ""
                inventories["tables"].append(dict(**common, table=n, heading=t["heading"], row=i, **values))
        for img in pg["images"]:
            src = img["src"]
            if not src.startswith("/images/") or ".." in Path(src).parts:
                raise ValueError(f"Unexpected local media path {src}")
            with Image.open(ORIG / src.lstrip("/")) as image:
                width, height = image.size
            inventories["media"].append(
                dict(
                    **common,
                    image=img["src"],
                    alt=img["alt"],
                    width=img["width"],
                    height=img["height"],
                    file_width=width,
                    file_height=height,
                    matches_file=(int(img["width"]), int(img["height"])) == (width, height),
                    loading=img["loading"],
                    style=img["style"],
                )
            )
        inventories["checks"].append(
            dict(
                path=p,
                original_sha256=pg["source_sha256"],
                copy_codepoints=pg["copy_codepoints_without_whitespace"],
                copy_sha256=pg["copy_sha256_without_whitespace"],
                ordered_copy=True,
                ordered_anchor_targets=True,
                all_metadata=True,
                parsed_schema=True,
                faq_match=True,
                json_sha256=sha(jsontext(pg).encode()),
                markdown_sha256=sha(markdown(pg).encode()),
            )
        )
        record = dict(
            path=p,
            url=pg["url"],
            alternate=other,
            name=directory.get(p, {}).get("label", label),
            h1=h1[0],
            introduction=summary,
            description=pg["description"],
            image_sources=[i["src"] for i in pg["images"]],
            directory_entry=directory.get(p),
            json=stem + ".json",
            markdown=stem + ".md",
        )
        if k in (
            "articles",
            "cities",
            "services",
            "products",
            "industries",
            "guides",
            "jurisdictions",
            "contact",
            "quote",
        ):
            if k == "articles":
                a = pg["article"]
                record.update(
                    section=a["articleSection"],
                    date_published=a["datePublished"],
                    date_modified=a["dateModified"],
                    author=a["author"]["name"],
                    quotations=pg["quotations"],
                )
            if k == "cities":
                record.update(**pg["local"])
                inventories["locations"].append(
                    dict(
                        **common,
                        city=label,
                        region=directory[p]["group"],
                        province=record["province_code"],
                        jurisdiction=record["jurisdiction"],
                        note=record["note"],
                        sectors=" | ".join(record["sectors"]),
                        districts=" | ".join(record["districts"]),
                    )
                )
                assert record["jurisdiction"] in pages
            if k in ("quote", "contact", "jurisdictions"):
                record.update(copy=pg["section_text"])
            if k in ("services", "products", "industries"):
                record.update(
                    tables=pg["tables"],
                    pricing=pg["amounts"],
                    sections=[r["blocks"] for r in pg["regions"] if r["kind"] == "main"],
                )
            record.update(faqs=pg["faqs"])
            localized[loc][k].append(record)
        search.append(
            dict(
                path=p,
                language=loc,
                category=k,
                translation=other,
                title=pg["title"],
                description=pg["description"],
                h1=h1[0],
                file=stem,
                copy=clean(pg["section_text"]),
                shared=" ".join(
                    blocktext(b) for r in pg["regions"] if r["kind"] != "main" for b in r["blocks"]
                ),
                alt=" ".join(i["alt"] for i in pg["images"]),
            )
        )
        write(CONTENT / (stem + ".json"), jsontext(pg))
        write(CONTENT / (stem + ".md"), markdown(pg))
    write(CONTENT / "page-index.json", jsontext(index))
    for loc, groups in localized.items():
        groups["coverage"] = pages["/service-areas" if loc == "en" else "/fr/zones-desservies"]["coverage"]
        write(CONTENT / loc / "business.json", jsontext(groups))
    for name, records in inventories.items():
        write(DOCS / (name + ".csv"), csvtext(records))
    write(DOCS / "language-pairs.csv", csvtext(pairs))
    write(
        DOCS / "lookup.html",
        Path(__file__)
        .with_name("lookup.html.in")
        .read_text(encoding="utf-8")
        .replace(
            "/*ARCHIVE_DATA*/",
            json.dumps(search, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        ),
    )
    allpages = list(pages.values())
    pp = inventories["pages"]
    schema = [s for pg in allpages for s in pg["json_ld"]]
    stats = dict(
        pages=len(pages),
        sitemap=len(sitemap),
        off_sitemap=sorted(set(pages) - set(sitemap)),
        by_language=Counter(pg["language"] for pg in allpages),
        by_category=Counter(pg["category"] for pg in allpages),
        pairs=len(pairs),
        reciprocal_hreflang=sum(p["links_back"] for p in pp),
        switches_align=sum(p["switch_matches"] for p in pp),
        self_canonical=sum(p["self_canonical"] for p in pp),
        robots=Counter(pg["robots"] for pg in allpages),
        valid_title_description_h1=sum(bool(p["title"] and p["description"] and p["h1"]) for p in pp),
        distinct_titles=len(set(p["title"] for p in pp)),
        distinct_descriptions=len(set(p["description"] for p in pp)),
        distinct_h1s=len(set(p["h1"] for p in pp)),
        h1_counts=Counter(sum(h["level"] == 1 for h in pg["headings"]) for pg in allpages),
        depth=Counter(distance.values()),
        unreachable=sorted(set(pages) - set(distance)),
        link_results=Counter(a["check"] for a in inventories["links"]),
        suggested_link_reviews=Counter(r["reason"] for r in inventories["review"]),
        french_home_anchor=sum(
            any(a["text"] == "Home" for a in pg["anchors"]) for pg in allpages if pg["language"] == "fr-CA"
        ),
        graph_edges=sum(len(v) for v in graph.values()),
        fragments=sum(bool(a["fragment"]) for a in inventories["links"]),
        distinct_external=sorted(set(a["href"] for a in inventories["links"] if not a["internal"])),
        duplicate_ids={
            p: [i for i, n in ident.items() if n > 1]
            for p, ident in ids.items()
            if any(n > 1 for n in ident.values())
        },
        images=len(inventories["media"]),
        unique_images=len(set(i["image"] for i in inventories["media"])),
        images_with_text_alt=sum(bool(i["alt"]) for i in inventories["media"]),
        size_mismatches=sum(not i["matches_file"] for i in inventories["media"]),
        files_with_size_mismatch=len({i["image"] for i in inventories["media"] if not i["matches_file"]}),
        google_verification=Counter(p["language"] for p in pp if p["google_verification_tag"]),
        og_matches_canonical=sum(p["canonical"] == p["og_url"] for p in pp),
        og_locale_matches=sum(p["language"].replace("-", "_") == p["og_locale"] for p in pp),
        og_image=Counter(p["og_image"] for p in pp),
        twitter_image=Counter(p["twitter_image"] for p in pp),
        og_type=Counter(p["og_type"] for p in pp),
        social_text_matches=sum(
            p["title"] == p["og_title"] == p["twitter_title"]
            and p["description"] == p["og_description"] == p["twitter_description"]
            for p in pp
        ),
        json_ld=len(schema),
        schema_types=Counter(
            " + ".join(s["@type"]) if isinstance(s["@type"], list) else s["@type"] for s in schema
        ),
        schema_url_checks=Counter(r["result"] for r in inventories["schema-links"]),
        missing_schema_urls=Counter(
            r["url"] for r in inventories["schema-links"] if r["result"] == "missing"
        ),
        faqs=len(inventories["faq"]),
        faq_formats=Counter(q["format"] for q in inventories["faq"]),
        faq_languages=Counter(q["language"] for q in inventories["faq"]),
        unique_faqs=len(set((q["question"], q["answer"]) for q in inventories["faq"])),
        tables=sum(len(pg["tables"]) for pg in allpages),
        table_rows=len(inventories["tables"]),
        pricing_mentions=len(inventories["amounts"]),
        pricing_pages=len(set(r["path"] for r in inventories["amounts"])),
        quotations=sum(len(pg["quotations"]) for pg in allpages),
        codepoints_without_whitespace=sum(pg["copy_codepoints_without_whitespace"] for pg in allpages),
    )
    write(DOCS / "audit.json", jsontext(stats))
    failed = []
    for file, data in output.items():
        if check:
            if not file.is_file() or file.read_bytes() != data:
                failed.append(str(file.relative_to(ROOT)))
        else:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
    if failed:
        raise SystemExit("Missing or changed exports\n" + "\n".join(failed))
    print(f"{'Verified' if check else 'Wrote'} {len(output)} exports covering {len(pages)} pages.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Reparse the archive and compare all generated files byte for byte",
    )
    export(parser.parse_args().check)
