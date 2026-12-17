# Editable Tampons.ca website

The [source tree](source/) contains all 192 page paths, 96 in each language. Its templates, page content, fonts, graphics, styles, browser code and 3D model run independently of the original server. The [form and integration guide](FORMS.md) identifies the services that still need to be rebuilt. All six forms are local simulations.

## Build and preview

Run these commands from the repository root with Python 3.9 or newer. The build and preview require only the standard library.

```sh
python3 project/build.py --out dist
python3 tools/preview.py --root dist
```

Open the [English homepage](http://127.0.0.1:18192/), [French homepage](http://127.0.0.1:18192/fr), [dispenser model](http://127.0.0.1:18192/products/dispenser-units) or [French quote form](http://127.0.0.1:18192/fr/demander-une-soumission). Stop the server with Ctrl+C. Use HTTP because all local links and assets are rooted at `/`. The preview also handles clean paths, slash redirects, missing pages and a response header that discourages indexing. Serve only the exported files.

The build refuses to overwrite a populated directory. If `dist` already exists or you want to compare an edit, replace `dist` with a new folder name in both commands. The [builder](build.py) also works from a copy of the `project` folder alone. The exact-route preview is provided separately in [tools/preview.py](../tools/preview.py). Python's built-in file server can serve the export for quick browsing with additional trailing slashes.

## Where to edit

| Change | Source |
| --- | --- |
| URL, language links and quote banner visibility | [routes.json](source/routes.json). Each key is an original clean path. Its `folder` is relative to `source/pages`, and `EN` and `FR` hold the actual switch targets. |
| Visible page copy and layout | Each route has a `main.html`. For example, edit [English Toronto](source/pages/en/service-areas/toronto/main.html) and [French Toronto](source/pages/fr/zones-desservies/toronto/main.html) separately. The [English](source/pages/en/main.html) and [French](source/pages/fr/main.html) homepages sit at their language roots. |
| Page metadata and structured answers | Each page's `head.html` contains title, social, indexing, canonical and alternate tags. Its `schema.json` is an ordered array. Each `{{schema_1}}` or subsequent numbered placeholder in `main.html` emits the corresponding object as JSON-LD. Keep visible FAQs, prices and schema synchronized. |
| Shared shell and navigation | [layout.html](source/templates/layout.html) and the [English](source/templates/en/) and [French](source/templates/fr/) templates. Each language has a shared intro and schema, header, quote banner and footer. The quote pages omit the bottom banner. The mobile menu uses selected desktop links in the same order as the original browser code. Review that selection in [ui.js](runtime/ui.js) if you reorganize header groups. |
| Styling and media | The original [stylesheet](source/public/_next/static/chunks/49dc78357289ed7b.css), [local WOFF2 files](source/public/_next/static/media/), [photos](source/public/images/) and inline styles preserve original sizing. Adjust shared UI styles in [ui.css](runtime/ui.css). The original `_next` paths are ordinary static files in this project. |
| Interaction and forms | [ui.js](runtime/ui.js), [dispenser.js](runtime/dispenser.js) and [forms.js](runtime/forms.js). The [field inventory](contracts/forms.json) preserves the original request controls. |
| Missing pages and discovery | [404.html](source/public/404.html), [sitemap.xml](source/public/sitemap.xml), [robots.txt](source/public/robots.txt) and [llms.txt](source/public/llms.txt). Keep discovery files current when editing URLs. |

To add a translated pair, copy the nearest English and French folders, change their entries and switch links in the route table, update copy, links, schema, canonicals, language alternates and the sitemap. Rebuild into a fresh folder. Keep redirects for moved paths at your replacement web server. Consult the [migration plan](../docs/seo/README.md) before deployment.

The [structured business exports](../archive/content/) are independent research and editing references. The site reads its own page fragments and schema. Changing the archive or editing the exported build will not update future builds.

## Frontend behaviour

- Six desktop menu groups open on hover or button activation. Escape closes a dropdown and restores focus. The mobile overlay opens below 900px and contains a condensed menu, both language choices and a quote link. The language links on desktop and mobile target the corresponding translated page. Skip links and guide contents use in-page fragments.
- There are 124 independent FAQ toggles on 54 pages, covering both homepages, ten service details and 42 articles. The first homepage answer starts open. The other FAQ entries, including those on the two FAQ directory pages, are static copy as captured. The supplied CSS retains horizontal scrolling on narrow specification tables.
- The first visit in a tab runs the observed English loading sequence in either language. Only the `tca-seen` session flag is set by the reconstruction. Scrolling controls the page progress bar, colour transitions, home process cards, image parallax and dispenser assembly. The original fine-pointer ring, magnetic buttons, tile lighting, looping text and reveal animations are reproduced. Reduced motion suppresses the intro, pointer effects, parallax and WebGL model. Scroll-driven copy continues to work.
- [The dispenser scene](runtime/dispenser.js) uses the Three.js r149 classes recovered from the [original client bundle](../archive/original/_next/static/chunks/d061cfd7aeac8d20.js). The [local library](source/public/local/three.r149.js) has no React or bundle-loader dependency. The scene has eight parts, four materials, four lights and a perspective camera. Its scroll fraction controls rotation and separation. A working WebGL context and motion enabled are needed for the 3D view. The four text stages and static product photo remain available without WebGL.
- The quote and contact controls, validation and result messages are documented in [FORMS.md](FORMS.md). The capture showed no additional site search, filtering, price computation, checkout, account area or other user-facing application in these pages. The [offline search tool](../docs/seo/lookup.html) is an archival aid.

## Differences and comparison mode

The static client replaces Next.js hydration, background route prefetches and client transitions with ordinary document navigation. The original responses and browser scripts remain in the separate archive. Third-party tracking, experiment assignment and all live form submission are disabled. A restrictive policy blocks network connections and form actions. Intentional external citation links still navigate if selected. Absolute URLs in SEO tags, JSON-LD and discovery files describe the original published site. They are not requested to render pages. The 25 known broken French city schema breadcrumbs remain verbatim pending migration review.

The unmodified site could leave its full-screen loader covering content if JavaScript was disabled. A [fallback stylesheet](runtime/no-script.css) reveals the content and answers in that case and hides submit buttons. JavaScript is still needed for full navigation and interactions. Mobile keyboard focus handling, outside-click dismissal and responsive accordion remeasurement are local enhancements. Browser font rasterization, motion timing and pointer position can produce small screenshot differences.

All deliberate layout repairs are isolated in [repairs.css](runtime/repairs.css). The following command makes a comparison export with those repairs disabled. The safe forms and tracking restrictions remain active.

```sh
python3 project/build.py --as-captured --out original-layout
python3 tools/preview.py --root original-layout --port 18193
```

| Upstream layout problem | Default recovery behaviour |
| --- | --- |
| Header CTA clipped on small laptops across both languages | Reduce gaps and padding between 900px and 1000px. Constrain open menu cards near the viewport edge. The type size and 899px burger breakpoint stay the same. |
| Headings clipped by narrow reveal masks | Preserve line breaks and vertical reveal clipping while making full words visible in the 16 industry details and six guides. The same correction protects French product heads, especially [pads and liners](source/pages/fr/produits/pads-liners/main.html) and [bulk tampons](source/pages/fr/produits/tampons/main.html) in three-column layouts. |
| Sticky text overlaps the content below at phone widths | Release the sticky home step introduction and the quote introduction through 675px, and the guide sidebar through 585px. The separate dispenser scroll animation stays pinned. |
| Grids wider than available space on 320px screens | Use a single flexible column below 352px for fixed-minimum grids on home, quote, article index, city, product and service pages. Permit wrapping of long words in narrow cells. |

## Reproduce the import and checks

The [importer](import_capture.py) is only for auditing this particular capture. It separates page-specific HTML and structured data, checks shared fragments for equality, extracts a digest-checked local renderer and copies the non-script public assets. It reads the original archive and writes a new directory without touching the editable project. The [builder](build.py) reads that directory if `--source` is supplied.

```sh
python3 project/import_capture.py --out imported-check
diff -qr project/source imported-check
python3 project/build.py --source imported-check --out import-build
diff -qr dist import-build
```

The initial import reproduced the checked-in source. An independent import built the same 242 files as the default export. That count includes 192 pages plus one 404, 23 images, 11 fonts, four stylesheets, four scripts, three discovery files and four license notices. The original 38 non-script resources and discovery files retain their captured bytes.

Additional audits use Python Playwright with locally installed Chrome for the first command, and Beautiful Soup 4 for the second. These packages are unnecessary for normal building and previewing.

```sh
python3 project/audit/responsive.py dist new-viewport-audit.csv
python3 project/audit/forms.py
```

The [geometry audit](audit/responsive.csv) checked the 192 pages at 320, 360, 390, 768, 900, 1024 and 1440 pixels wide in Chrome 159.0.8154.107 at 844px high. All 1,344 checks passed with zero page errors or blocked requests. It checked the header controls, page and content bounds, heading masks and stacked sticky elements. Wide elements inside intended overflow containers, such as specification tables, are excluded. The audit is automated. It cannot establish the visual quality of every screenshot. The [control check](audit/forms.py) independently parsed the six original and six local forms and matched all 38 named controls.

## Bundled notices

The [Three.js notice](runtime/THREE-LICENSE.txt) is from [upstream r149](https://github.com/mrdoob/three.js/blob/r149/LICENSE). Google Fonts publishes the notices for [Archivo](https://github.com/google/fonts/blob/main/ofl/archivo/OFL.txt), [Instrument Sans](https://github.com/google/fonts/blob/main/ofl/instrumentsans/OFL.txt) and [JetBrains Mono](https://github.com/google/fonts/blob/main/ofl/jetbrainsmono/OFL.txt). [Copies](licenses/) are included with the project and export.
