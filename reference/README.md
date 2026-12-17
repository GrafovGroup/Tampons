# Tampons.ca visual reference

Open [the searchable gallery](index.html) in a browser directly from disk. Filter by language, section, viewport or capture type. Choose a card to inspect the full image, switch between desktop and mobile, or open **Details** for the browser record. The left and right arrow keys move through the filtered set. **Esc** closes the viewer.

These are live-site captures from 17 December 2026. They preserve the production layout, including the original defects. The gallery, PNGs and metadata all work offline.

| Capture | Desktop | Mobile | Combined |
| --- | ---: | ---: | ---: |
| Every sitemap page, 96 English and 96 French | 192 | 192 | 384 |
| Interaction frames with motion enabled | 70 | 62 | 132 |
| Error paths with both distinct response bodies | 3 | 3 | 6 |
| Total PNGs | **265** | **257** | **522** |

- [Screenshot inventory](gallery.csv) includes original URLs, UTC navigation timestamps, file paths, pixel sizes, viewport sizes, vertical scroll offsets and SHA-256 values.
- [Summary](summary.json) reconciles the files with the response archive. [Runtime assets](runtime-assets.csv) lists observed dependencies. A load count means that a distinct navigation requested the resource, including requests served from the capture cache.
- [Measurements](measurements.csv) contains 5,874 computed samples across 384 page views. The [JSON records](records/) also store section bounds, media queries, link destinations, browser requests, loaded fonts, image dimensions, visibility checks and hashes. Measurements use CSS pixels. Each selector samples its first match. `box` means x, y, width and height relative to the viewport.
- [Desktop DOM snapshots](../archive/rendered/) preserve the page structure after hydration. Inspect those files as source text only. They include original references to production scripts and services. The [standalone content index](../docs/seo/lookup.html) is safe to open offline.

## What the images show

| Subject | Examples |
| --- | --- |
| Home and navigation | [English desktop](pages/desktop/home.png) · [French mobile](pages/mobile/fr.png) · [Services](states/desktop/home--menu-services.png) · [French menu](states/mobile/fr--menu-open.png) · [Language selector](states/mobile/fr--menu-bottom.png) |
| Services, facilities and coverage | [Sanitary disposal](pages/desktop/services__sanitary-disposal-service.png) · [Écoles](pages/mobile/fr__industries__schools.png) · [Toronto](pages/mobile/service-areas__toronto.png) · [Québec](pages/desktop/fr__lois-equite-menstruelle__quebec.png) |
| Equipment | [Product page](pages/desktop/products__dispenser-units.png) · [WebGL assembly](states/desktop/products__dispenser-units--dispenser-3.png) · [French mobile assembly](states/mobile/fr__produits__dispenser-units--dispenser-4.png) |
| Lead capture | [Short form](states/desktop/home--form-filled.png) · [Detailed quote](states/desktop/get-a-quote--form-filled.png) · [Contact](states/mobile/fr__contact--invalid-email.png) |
| Editorial | [Guide](pages/desktop/guides__sanitary-waste-disposal-guide.png) · [Blog](pages/mobile/fr__blogue__how-often-should-sanitary-bins-be-serviced.png) · [FAQ page](pages/desktop/faq.png) · [Accordion](states/desktop/fr--answer-3.png) |
| Error pages | [English](errors/desktop/404.png) · [French path](errors/mobile/fr__404.png) · [Missing blog feed](errors/desktop/blog__rss.xml.png) |

The interaction sequence covers all six desktop dropdowns, the top and bottom of the mobile menu, both language choices, the three first-visit loader words, header, footer, tile hover and all four steps of both scrolling components. The state records also capture all five homepage answers, two answers on a representative blog post and collapsed states. The dedicated FAQ page uses static copy. All three forms in both languages have synthetic examples and an invalid email focus frame. The script checks the browser validity state. No submit button was pressed, no form payload was sent and no server response was simulated in these images.

## Layout and visual system

The [production CSS](../archive/original/_next/static/chunks/49dc78357289ed7b.css), the inline declarations in each [original page](../archive/original/) and the style element in the [hydrated home page](../archive/rendered/index.html) define the original visual system. Use those values for final colours. A computed colour sampled during a transition can be intermediate.

| Role | Production values |
| --- | --- |
| Dark surfaces | `#07171B` page background, `#0C2229` cards, `#10303A` highlighted cards and sections |
| Light surfaces | `#F4F1EA` cream, `#EDE8DD` secondary cream, `#FFFFFF` quote card, `#F8F7F3` inputs |
| Text on dark | `#EAF2F1` primary, `#93AEB2` secondary, `#C6D7DA` lead text, `#BBD3D6` chips |
| Text on light | `#0B1F24` primary, `#4A6167` secondary, `#4E6367` tertiary, `#566D71` muted |
| Links and accent | `#2C6E7F` teal, `#58A8B8` bright teal, `#8FD3DF` pale teal, `#E8645A` action buttons, progress, focus and logo outline |

**Type.** Archivo handles display text at 600 and 700, Instrument Sans handles body copy, navigation and inputs at 400–600, and JetBrains Mono handles labels, counters and step numbers. The CSS declares multiple weights and unicode ranges. The archive contains [11 WOFF2 files](../docs/fonts.csv) across the three families. Chrome fetched three of those files for these views. The default body size is 16 px. Display tracking is −0.04 em for the bold class, −0.025 em for the semibold class. Small uppercase labels use +0.14 em tracking.

| English home sample | Desktop 1440 × 900 | Mobile 390 × 844 |
| --- | --- | --- |
| Document | 1440 × 7180 | 390 × 11630 |
| Fixed header | 73 px high, 40 px horizontal padding | 75 px high, 16 px horizontal padding |
| Opening title | 72 px, 68.4 px line height | 40 px, 38 px line height |
| Opening paragraph | 17.28 px, 27.65 px line height | 17 px, 27.2 px line height |
| Short quote form | 644 px wide, 43.2 px padding | 358 px wide, 26 px padding |
| Service tile | 327.05 px wide, 34 px padding | 358 px wide, 24 px padding |
| First FAQ group | 1100 px wide | 358 px wide |
| Footer | 434.98 px tall | 1499.38 px tall |

**Spacing.** Section side padding generally uses `clamp(16px,3vw,40px)`. The opening grid has a 1400 px maximum width, auto-fitting minimum columns of 320 px or the available width, and a 32–90 px gap. The service tiles use 16 px corner radii. The short form uses a 22 px radius and 20 px grid gap. Input radii are 12 px on light and 10 px on dark. Buttons use a 999 px radius. The article column can be 820 px wide and the dedicated FAQ column 1000 px. The footer grid has a 1560 px limit, 190 px minimum columns and 28–52 px gaps.

**Navigation.** The fixed header has a 2 px progress bar, translucent background and 18 px blur. At about 45% of the viewport height the active section determines the header colour. Dropdown panels start 22 px left of their parent, with 20 px top padding, a 290 px minimum card width and 16 px radius. Desktop hover or keyboard activation opens a panel. Escape closes it and returns focus. The mobile button opens a fixed, scrollable dark menu. Its generated HTML and links are in [English](records/states/mobile/home.json) and [French](records/states/mobile/fr.json) under the menu-open state.

| Original condition | Effect |
| --- | --- |
| At most 899 px | Hide desktop menu, show burger, set main top padding to 78 px, stack dispenser canvas and text, enable horizontal scrolling for 600 px specification content and set footer and header controls to at least 44 px high |
| At most 560 px | Hide header language selector, shrink wordmark to 17 px, reduce quote button padding |
| At most 480 px | Reduce quote button to 13 px with 10 × 14 px padding |
| At most 360 px | Set row gap to 10 px, side padding to 12 px and quote button type to 12.5 px |
| Coarse pointer | Suppress custom cursor |
| Reduced motion | Reveal text directly, stop marquee, omit animated cursor, first-visit loader and 3D rendering |

**Motion.** The loader shows “Supplied.”, “Serviced.” and “Stocked.” in both languages. The counter advances randomly and the site records the current session in `tca-seen`. A motion-enabled first load can take several seconds to clear. Regular reveals translate 18 px over 0.8 s. Masked lines start 110% below their final position and settle over 1 s. The site uses `cubic-bezier(.16,1,.3,1)` for these effects. On the homepage, four service steps take turns moving from 0.3 opacity to full opacity. On the dispenser pages a pinned canvas and four text panels share a 260 vh section. Progress switches each quarter. Only the active panel is opaque. A full-page screenshot shows the entire scroll space. In reduced motion the original script skips drawing the model, leaving a blank gradient. Select **Interactions** and search **WebGL** to see all sixteen motion-enabled frames.

## Observed original layout issues

- The narrow screen keeps the process introduction and quote introduction sticky while their grids collapse. Text can overlap [homepage steps](states/mobile/home--process-3.png) and [quote fields](states/mobile/get-a-quote--form-filled-top.png). A top-of-document full-page capture alone cannot show this defect.
- In a separate network-isolated Chrome replay of original files, the production quote button extends 28.72 px past the right edge at 900 px in English and 53.33 px in French. The final menu panel can also clip. At 960 px the French button still extends 3.56 px beyond the edge. See [68 header measurements](header-widths.csv) at 34 widths from 320 to 1920 px.
- Both `/404` and `/fr/404` display the same English error page. The failed `/blog/rss.xml` request returns a different HTML body and renders a 404 after startup.

## Capture and verification method

Chrome 159.0.8154.107 ran in fresh contexts with a CSS pixel ratio of one, locale en-CA and time zone America/Toronto. Mobile used touch and mobile emulation. It is a Chrome viewport simulation, with no physical iOS or Android testing. The two viewport runs requested each HTML page independently. The browser controller fetched each allowed static resource once per capture run and reused its bytes. It blocked third-party tracking, non-GET methods, service workers and background fetches such as speculative route preloads. The request logs collapse repeated targets within one navigation and omit changing framework cache keys. The block entries are intentional. There were no uncaught page errors.

The 384 baseline HTML responses, 20 interaction navigations and six error responses matched the stored SHA-256 digests. All 39 distinct first-party runtime assets matched, including the additional error script. The 384 baseline views had 260 decoded image elements, no missing images and no document-width overflow at the two capture sizes. This check does not detect all visual collisions. Desktop and mobile screenshots are unedited PNGs. Baseline capture used reduced motion, awaited fonts, visited lazy elements when necessary, returned to the top, then captured the full document with animations disabled. Interactions ran separately with motion enabled. The desktop DOM is serialized after hydration and does not contain canvas pixels.

Run the following from the repository root to recheck hashes and dimensions and regenerate gallery files without any network access. Python 3.9 or later is sufficient.

```sh
python3 tools/visual_index.py
```

Optional recapture uses Python Playwright 1.66.0 and an installed Google Chrome. The [capture script](../tools/visual.py) reads the archived sitemap by default. Use a new output directory for each comparison and keep it outside the preserved archive. These commands require a still-operating source site. They are unnecessary for restoration. The [header audit](../tools/visual_widths.py) uses network-isolated replay of stored documents and assets and rewrites the measurement CSV.

```sh
python3 tools/visual.py --live --output /path/to/new-comparison
python3 tools/visual.py --live --output /path/to/new-comparison --states
python3 tools/visual.py --live --output /path/to/new-comparison --errors
```
