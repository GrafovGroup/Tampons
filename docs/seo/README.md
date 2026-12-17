# Search visibility and migration plan

**Keep all 192 successful page URLs.** The [sitemap](../../archive/original/sitemap.xml), the [page inventory](pages.csv) and the set of reachable HTML page paths agree. All 96 English and French pairs have reciprocal language tags and matching header switches. The main search defect is a broken structured breadcrumb on 25 French city pages. The visible links on those pages work.

[Search saved copy](lookup.html) · [Check page pairs](language-pairs.csv) · [Plan URL retention](migration.csv) · [Review link labels](review.csv) · [Read the audit data](audit.json)

This analysis describes the public responses captured on 17 December 2026. It cannot establish actual rankings, search traffic, indexing, historical URLs or inclusion in answer engines. Unknown pages with no discovered references may exist. The archived copy and the reconstruction retain the original wording and links, including the issues below.

## What to review before relaunch

| Finding | Evidence and action |
| --- | --- |
| French city breadcrumbs | The [schema link audit](schema-links.csv) finds 903 internal URL occurrences leading to saved pages and 25 pointing to a single captured 404. In the middle item of each French city `BreadcrumbList`, replace `/fr/service-areas` with `/fr/zones-desservies`. Consider a direct permanent redirect from that old address as a safeguard. The [Toronto record](../../archive/content/fr/cities/toronto.json) shows the mismatch. |
| Misleading directory links | The [608 suggested edits](review.csv) concern destinations that already return 200. All 26 “+ 8 more” and “+ 8 autres” links on jurisdiction pages open Manitoba, including two self-links. Six homepage overview links open the quote form, Ontario or offices. Three labels in each of 192 footers lead to a single guide, Ontario or offices. Prefer the corresponding directory if the intent is to browse all entries, or update the label to name the actual destination. Change the links in the template. Keep the working detail URLs. |
| Language differences | 65 French pages use the English “Home” link. All ten French product and service specification grids use English column labels. The English [bin page](../../archive/content/en/products/disposal-bins.md) contains two small-stall FAQs absent in [French](../../archive/content/fr/products/disposal-bins.md). The [English disposal service](../../archive/content/en/services/sanitary-disposal-service.md) also has an extra H2 section. The Ontario, Québec and British Columbia English jurisdiction pages each have one additional quote link. Translate or reconcile these after content review. |
| Image sizing | All 130 image placements have nonempty alt text and use 19 WebP files. [70 placements](media.csv) declare 1600 × 894 for 15 files that measure 1280 × 724 or 1280 × 853. The full public files were recovered. No larger files were identified at those URLs. Match intrinsic attributes to available images and retest the original crops before publication. |
| Contact and tracking | The [privacy page](../../archive/content/en/legal/privacy.md) discusses potential future analytics. The source already references external tracking scripts, and its forms read a visitor cookie if present. Review actual data flows, business approvals and disclosure wording before enabling any replacement analytics or deliveries. |
| Legacy article spelling | The workplace mandate article and its French translation use a slug ending in `-2024` while their titles refer to 2023. Preserve both addresses. Check the dates and underlying claims independently before making editorial changes. |

## What the pages target

The [page inventory](pages.csv) preserves the exact title, first two heading levels, meta description, indexing signals, social cards and declared language paths for every address. Page JSON contains every heading level. The topic field uses the title without the trailing brand. Intent is inferred from page type and copy. No private keyword list, rank history or analytics account was available in the public capture.

| Subject | EN | FR | Search intent and examples |
| --- | ---: | ---: | --- |
| Home and directories | 8 | 8 | Identify a Canadian facilities supplier, then compare services, equipment, industries, locations, jurisdictions, guides or articles. |
| Services | 5 | 5 | Compare sanitary disposal, dispensers, bulk supply, restocking and workplace programs. Each page includes frequency or format guidance. |
| Products | 5 | 5 | Compare hardware and supply specifications, including bin capacity, free-vend formats and institutional cases. |
| Industries | 8 | 8 | Find a program for schools, fitness facilities, offices, healthcare and other specific settings. |
| Cities | 25 | 25 | Search for washroom service in a named metro. Pages include local districts, sectors, service notes and a link to the appropriate province. |
| Jurisdictions | 13 | 13 | Find the site's account of provincial or territorial requirements. Keep the original citations attached and review currency with a qualified reviewer before relaunch. |
| Guides and articles | 24 | 24 | Answer operational and buying questions about cost, frequency, equipment, placement and compliance. |
| Company, quote, contact, FAQ and legal | 9 | 9 | Understand fulfilment, submit an inquiry, obtain a quote or review policies. |
| **Total** | **96** | **96** | **192 successful page addresses** |

The HTML [link graph](links.csv) records 11,507 anchors. Of these, 11,449 are internal and all resolve to captured pages. All 218 fragments target existing IDs. There are no duplicate IDs. The graph contains 7,678 distinct directed links between different pages after collapsing repeated occurrences. Starting at both homepages, 102 other paths are one click away and 88 are two clicks away. No orphan was found among the captured pages. These distances include header and footer anchors present in source HTML, including dropdowns. Only the language switches cross between languages.

The other 58 anchors point to nine external regulatory URLs. The [external link checks](../external-links.csv) received a 403 security check for four Justice Laws addresses used 52 times. The five other destinations ultimately returned 200, including a redirect on the French Ontario URL. Verify the cited documents manually before relying on them. Their current content and continued availability remain outside the archive.

## Search and answer signals

- Every page declares `index, follow`, has a title, description and exactly one H1, and names itself as canonical. The capture has 192 distinct descriptions and H1s, and 189 distinct titles. Contact, Guides and Services share titles across their two language versions.
- Each page declares itself and its counterpart using `en-CA` and `fr-CA`. Each `x-default` points to the English version. The [96 translation relationships](language-pairs.csv) come directly from these declarations. The French directories use paths such as `/fr/produits`, `/fr/blogue` and `/fr/zones-desservies`, often with a shared English detail slug. Preserve the explicit map.
- Open Graph URLs match the canonicals, locales match the HTML languages, and Open Graph and Twitter titles and descriptions match the corresponding head fields. All 192 pages, including articles, use `og:type=website` and a single [1200 × 630 image](../../archive/original/og.png). The English pages carry a public Google verification meta tag. Confirm property ownership separately.
- [robots.txt](../../archive/original/robots.txt) allows crawling and names the sitemap. The English [llms.txt](../../archive/original/llms.txt) describes services, national coverage and quote-based pricing. The checked French and full-length variants returned 404. Keep the existing file at the root and consider adding French coverage after review.
- All **724 JSON-LD scripts** parse as JSON. They contain 192 Organization, 192 Service, 172 BreadcrumbList, 113 FAQPage, 42 objects each typed as both BlogPosting and Article, 12 ItemList and one WebSite. The English homepage carries the bilingual WebSite object. The shared Service record describes the supplier's overall offer. No Product, Offer or Review objects were identified among the top-level scripts.
- All **328 question and answer pairs** in the [FAQ ledger](faq.csv) match the corresponding display text after whitespace normalization. These include 165 English and 163 French occurrences, with 254 unique text pairs. The site uses 124 accordion entries and 204 inline entries. Cities supply 150 entries, articles 84, FAQ pages 40, services 30, directories 12, homepages 10 and the English bin page two. Keep visible answers and schema synchronized when editing.
- [Pricing references](amounts.csv), [specifications](tables.csv), [local coverage](locations.csv), article dates and public claims are preserved as supplied. Confirm rates, service availability, translations, source citations and any regulatory or safety claims before publishing.

## Migration sequence

1. **Before cutover**, retain the domain, DNS, mail and certificate control. Export historical URL, backlink, analytics and search-console records if available. Check for older traffic to paths outside this crawl. Store credentials and private records separately.
2. **Reproduce routing** from [migration.csv](migration.csv). Serve the 192 clean, case-sensitive paths at the existing HTTPS apex without an extra slash. Each of the 191 tested non-root trailing-slash paths returned a 308 to its clean form. Keep the original query string. Preserve HTTPS and host normalization for HTTP and www. Six observed HTTP www samples used two 301 hops via HTTPS www. A future deployment can consolidate these to a single 301 to the matching HTTPS apex path. Keep actual missing pages as 404 unless an equivalent destination is established. Never blanket-redirect errors to the homepage.
3. **Validate a private staging copy** against the page and schema inventories, the archived screenshots, both language switches, the 218 fragments and the quoted data. Check canonical URLs, social assets, mobile layout and response types. Leave staging excluded from indexing. Confirm that the local preview's `X-Robots-Tag: noindex, nofollow` is absent from public production responses. The local preview server is for testing.
4. **Test replacement services** in isolation. Confirm quote delivery, contact routing, consent controls, event measurement, mail and any data migration before retiring the old service. Keep a rollback path.
5. **At launch**, verify all URL statuses and redirects again, submit the retained sitemap through the verified search property and inspect samples in both languages. Monitor 404s, coverage changes, search impressions and conversions by page and language. Compare to pre-migration records and keep valid redirects active.

For extraction methods, limitations and repeatable checks, see the [content guide](../../archive/content/README.md) and [per-page checksums](checks.csv).
