# Verification record

Evidence was collected on 17 December 2026. [Recovery instructions](RESTORE.md) · [Coverage and deletion decision](READINESS.md) · [Interactive resource index](resources.html)

## Discovery and independent live comparisons

The read-only crawler followed the HTTPS apex, www redirects, robots, sitemap, llms.txt, document links, metadata, JSON-LD, preloads, images, embedded data, CSS dependencies, public script/style chunks and their font references. It also checked common discovery filenames, language aliases, both browser manifests and every non-root page with an extra slash. Public search results and browser-observed requests provided additional checks. The 14 [dynamic templates](route-patterns.csv) in the SSG manifest cover both languages of the seven detail families. The deployment manifest listed no additional public page names or rewrites. [Literal application paths](javascript-routes.csv) resolved to known pages or the excluded submission path. [Robots](../archive/original/robots.txt) allowed the public crawl.

The [HTTP manifest](../archive/responses.jsonl) contains source links, selected safe headers, UTC times, SHA-256, local storage, byte counts, request mode, response and final status. The files are unmodified HTTP entity bodies. They do not include wire compression, TLS traffic, session cookies or private headers. Regular GET and RSC GET are distinct records for the same URL. The RSC header requests the representation used by the public Next.js browser client. No tracking assignments, private endpoints or personalized responses were requested. All 679 observations include the non-page resources, sampled host and protocol redirects, trailing slash redirects and error bodies. Repeated identical bodies may share a file.

| Check | Outcome |
| --- | --- |
| [Second read with curl](../archive/recheck.csv) | 679/679 matched status, redirect location and SHA-256. Independent of the Python capture session. |
| [Third read in reverse order](../archive/third-read.csv) | 679/679 matched all three measures. |
| [Chrome controls and rendering](../reference/summary.json) | All 384 page, 20 interaction and 6 error HTML bodies matched source SHA-256. All 39 observed static browser assets matched. Speculative framework requests and third-party execution were blocked. |
| [Content reconstruction](seo/checks.csv) | The extraction compared two HTML parsers and then regenerated 401 outputs byte for byte. The editable project can also be regenerated from the archive and local tools. |
| [Static parity](tests/parity.csv) | 192/192 pages matched ordered non-whitespace body copy, titles, headings, language, meta tags, search links, image attributes, controls, anchor targets and 724 parsed JSON-LD objects. 931,682 non-whitespace body characters were compared. The added preview policy, new scripts and runtime styles are excluded from original head parity. |

## Independent export tests

The Python builder reads the editable project. Its static output contains [242 files](tests/EXPORT-SHA256.txt). A fresh conversion from the captured HTML produced the same source and the same export. A second export built with isolated Python also matched all 242 relative paths and digests.

- [HTTP and link tests](tests/parity.json) validated 241 local 200 bodies, 191 live slash redirects plus one query-preservation test, all 27 recorded 404s, 2,252 local references, 11,449 internal anchor occurrences and 218 fragments. The error template is served with HTTP 404. All 38 original non-script resources and discovery files have unchanged bytes. The 18 HTTP and www redirects were checked against the observed edge rule separately. The loopback server does not impersonate a public host or provide TLS.
- [Browser tests](tests/browser.json) exercised every clean page path at 1440 × 900 and 390 × 844. All 384 visits passed with no failed assets, failed image decodes, console errors, uncaught exceptions, horizontal document overflow, attempted writes or nonlocal page requests. Chrome decoded 260 placed images. Page titles, language, navigation, fonts and computed typography were compared. Early CSS hides the desktop menu on small screens. On 190 mobile views its unused Instrument Sans 500 face was verified on demand. System fallback loading order is ignored.
- [Additional checks](tests/additional.json) opened and closed all 124 interactive FAQs across 54 pages, directly loaded every WOFF2 file in Chrome and exercised the resource index, text lookup and gallery on two screen sizes. [Font tables](fonts.csv) and [image dimensions](images.csv) were also inspected outside Chrome.
- [40 control groups](tests/controls.json) covered hover, keyboard dismissal, mobile link lists, actual navigation, language switching, first-visit intro, FAQ state, process steps and four stages of the WebGL product model in each language and viewport. Synthetic data exercised empty, malformed and valid form inputs, local response states and retry. The tests ran only against a loopback server with nonlocal requests and writes denied.
- [Seven-width geometry tests](../project/audit/responsive.csv) checked 1,344 combinations. [Design notes](../reference/README.md) explain the original layout problems, animation coverage and mobile emulation limits.

## Visual comparison

Chrome 159.0.8154.107 used the same locale, viewports, pixel density, reduced-motion setting, scroll and font settling sequence for live and local full pages. The comparison decoded RGB pixels, including all 1,530,923,430 pixels per 384-image run. Identical pages have zero changed pixels. The second measure counts pixels with a difference greater than 16 on at least one 8-bit channel. It is a diagnostic threshold, not a guarantee of visual equivalence.

| Build | Same document dimensions | Exact RGB matches | Pixels differing by more than 16 |
| --- | ---: | ---: | ---: |
| [Default with targeted repairs](tests/viewports.csv) | 384/384 | 227/384 | 98,017 (0.0064%) |
| [Upstream layout](tests/as-captured/viewports.csv) | 384/384 | 251/384 | 389,512 (0.0254%) |

The largest default differences are on previously clipped headings. Minor raster, scrolling and timing differences can vary across runs. In comparison mode a transient discrepancy on French mobile home accounted for 385,500 pixels over threshold below y=9,421. [A separate single-worker retest](tests/repeat/viewports.csv) matched both French home and the English dispenser page pixel for pixel on desktop and mobile. The first measurements are retained. Animation and transactional behaviour are tested separately from still images. These checks do not establish a pixel-perfect match for every browser, timing or hardware combination.

## Repeat without the original host

Use a clean working folder. Standard restoration requires only Python. For additional audits the original test setup used Python 3.12, Chrome and [these packages](../tools/requirements-audit.txt). Install audit dependencies before isolating the machine if needed. The test programs start temporary loopback servers and block nonlocal page traffic. Keep new reports separate from evidence.

```sh
python3 project/build.py --out rebuilt
python3 tools/verify.py --site rebuilt
python3 tools/content.py --check
python3 project/audit/forms.py
python3 tools/compare_site.py rebuilt new-report
python3 tools/controls.py rebuilt new-report/controls.json
python3 tools/extra_checks.py rebuilt new-report/additional.json
python3 tools/browser_check.py rebuilt new-report --workers 5
python3 project/audit/responsive.py rebuilt new-report/widths.csv
```

For faster restore checks append `--no-pixels` to the browser command after verifying the export hashes. A byte-identical export permits reuse of the baseline pixel measurements. All navigation, resource and layout checks still run. To repeat the upstream comparison use the separate `--as-captured` build. [The capture tool](../tools/capture.py), [live recheck](../tools/recheck.py) and [visual capture](../tools/visual.py) are for a future online capture only. Preserve all prior versions.

The [file inventory](files.csv) lists every published file except itself and the checksum list. [SHA256SUMS](../SHA256SUMS) includes the inventory and excludes itself. The private ZIP carries an additional package-level manifest. Final commit and ZIP digest receipts live beside the backup to avoid self-referential hashes.

## GitHub restore before sealing the final inventory

A clean HTTPS clone of [commit 45b5eb2](https://github.com/GrafovGroup/Tampons/commit/45b5eb254e66e843b513ab01597be411db5ee679) passed Git object verification on 17 December 2026. From that clone alone, isolated Python rebuilt all 242 files into a nonexistent output directory. Every relative path and SHA-256 matched the baseline. The independent [384 Chrome visits](tests/clone/viewports.csv) passed with [no errors or nonlocal requests](tests/clone/browser.json). The HTTP, content and interaction reports were identical to the baseline. This run omitted redundant pixel comparisons. The final inventory update changes the default local preview port and adds documentation, test tools and evidence. The separate owner receipt covers the final GitHub and ZIP restores.
