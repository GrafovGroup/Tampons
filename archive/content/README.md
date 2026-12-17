# Tampons.ca copy and business records

[Search all 192 pages](../../docs/seo/lookup.html) or use the [path index](page-index.json). The search file opens directly from disk after extraction. It searches titles, descriptions, paths, main copy, headings and image descriptions, ignoring accents and case. The checkbox also searches shared navigation, banners and footers. The local preview links use port 18192.

For each of the 96 English and 96 French addresses there is a JSON record and a Markdown document. The [English](en/business.json) and [French](fr/business.json) business collections gather the most reusable material in one file per language. They include the originals' prices and claims as historical copy. Confirm these with the business before publication.

## Choose the right edit

- For a live change to the local reconstruction, find the route in [routes.json](../../project/source/routes.json). Edit its [page folder](../../project/source/pages/) and, where needed, the [shared templates](../../project/source/templates/). Rebuild the project. For example, [this page](../../project/source/pages/fr/produits/disposal-bins/) contains the French disposal-bin copy, head and schema.
- To import the copy into a CMS or prepare new translations, work from a copy of these JSON or Markdown exports. The static builder reads its own project files. It does not automatically import changes to these reference exports.
- To recover the precise spacing, styles, embedded data or original links, use the source file listed in the JSON record under [original](../original/). Treat those HTML files as untrusted source data. For a working preview, serve the rebuilt project.

## Find a record by source path

Run this example from the repository root with Python 3.9 or later. It prints both languages' product tables without fetching any URLs.

```python
from pathlib import Path
import json

root = Path("archive/content")
index = json.loads((root / "page-index.json").read_bytes())
path = "/products/tampons"
for route in (path, index[path]["translation"]):
    page = json.loads((root / index[route]["json"]).read_bytes())
    print(route, page["title"])
    for table in page["tables"]:
        for row in table["rows"]:
            print(dict(zip(table["columns"], row)))
```

Each record retains the requested path, source URL, language, title, description, canonical, alternate languages, original meta and link attributes, parsed JSON-LD scripts, all headings and IDs, anchors in source order, images and their attributes, tables, questions, answers, quotations and currency references. The body is split into ordered `regions`, including the loader, menu, main sections, quote banner when present and footer. Every region contains `blocks` of text or table cells. Inline styling is flattened, entities decoded and spacing normalized. This includes initially collapsed answers, hidden menus, option labels and repeated scrolling strips present in the source HTML. Runtime strings added by the interactive code remain in the browser scripts and reconstruction.

`section_text` combines the main copy for searching. Markdown contains the main sections with headings, list items, quotations, links and tables. Its URL citations and absolute links refer to the source site. Following a link may use the network. Reading the files requires no network connection.

## Reuse the business data

| Material | Coverage and examples |
| --- | --- |
| Products and services | Five equipment or supply categories and five services per language. The [table export](../../docs/seo/tables.csv) includes 40 product rows, 42 service rows and 12 rows from two article tables. Inspect [bulk tampons](en/products/tampons.md) and [French dispenser units](fr/products/dispenser-units.md) for case sizes, formats and applications. |
| Facility categories | Eight industry entries per language, including [offices](en/industries/offices.md) and [schools](fr/industries/schools.md). The collections keep each section in order. |
| Locations | [50 city records](../../docs/seo/locations.csv) list route groups, province codes and links, local service notes, sectors and districts. Each language has 25 cities across eight provinces, 125 sector mentions and 129 district mentions. The north and remote coverage tile has no individual city links. The [13 jurisdictions](en/jurisdictions/) and their [French pages](fr/jurisdictions/) form a separate subject area. |
| Articles and guides | 21 articles per language, with dates, organization author, section, title, full copy, image associations and 42 total article pull quotes. No attributed customer testimonials or review records were identified. Each language also has three long-form guides. |
| Pricing | [58 blocks on 38 pages](../../docs/seo/amounts.csv) explicitly mention a dollar amount or CAD. The products and industries discuss roughly $1–3 per employee per year, and the [cost article](en/articles/cost-of-sanitary-disposal-service-canada.md) explains other components. Narrative estimates, example savings and contract claims are preserved in the surrounding copy. There is no public checkout or definitive per-SKU price book. |
| FAQs | [328 page-level answers](../../docs/seo/faq.csv), including 124 accordion entries and 204 inline entries. The same answer can appear on several pages. Each public FAQ matches its structured counterpart on the same page. |
| Service desk | The [contact](en/contact/contact.md) and [French contact](fr/contact/contact.md) pages describe service hours, response expectations and existing-account support. The capture includes the public form copy and choices. No public telephone or mail links appeared in the 192 source pages. Never infer the private receiving inbox from a public form. |

## Reproduce the extraction

The [extractor](../../tools/content.py) uses local HTML, images, sitemap and [response manifest](../responses.jsonl). It never executes the archived application. Python 3.12, Beautiful Soup 4.15.0, lxml 6.2.1 and Pillow 13.0.0 were used for this optional extraction task. The static build and pre-generated exports do not require these libraries.

```sh
python3 tools/content.py --check
```

The check regenerates 401 outputs in memory and compares them byte for byte. This includes 192 page JSON files, 192 Markdown files, two business collections, one page index, 12 CSVs, the search page and the audit summary. Omitting `--check` rewrites these generated files, so use it only on a disposable copy if you have edited any exports.

An independent Python standard library HTML parser checks each page's complete ordered body text excluding whitespace and script/style contents. It also checks anchor destinations in order, metadata and link attributes, and parsed JSON-LD against the primary Beautiful Soup/lxml extraction. [Per-page hashes](../../docs/seo/checks.csv) link each raw source to the normalized copy and both exports. The [search and migration report](../../docs/seo/README.md) documents differences between languages and issues to review before relaunch.
