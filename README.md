# Tampons.ca public website recovery

Captured 17 December 2026 in Toronto. The [editable site](project/README.md) rebuilds all **192 discovered public pages** in English and French. It includes the fonts, graphics, menus, accordions, form states and scroll-controlled dispenser model. No connection to Tampons.ca or its developers is required.

**Keep the original service until data and lead delivery are secured.** The browser-facing site is recoverable. The original Next.js source, database, stored leads, delivery infrastructure and account access are outside this capture. The six reconstructed forms are safe simulations. [Deletion checklist](docs/READINESS.md) · [Form contracts](project/FORMS.md)

## Open the reconstruction

In the extracted or cloned directory, use Python 3.9 or later. These commands use only its standard library.

```sh
python3 tools/verify.py
python3 tools/start.py
```

The second command creates a fresh temporary export and opens a local browser. Stop the server with Ctrl+C. To keep a static export, use the [restore instructions](docs/RESTORE.md). For changes to the site, edit [page files](project/source/pages/) or [shared templates](project/source/templates/). The unmodified HTTP bodies are kept separately. Only serve the reconstructed export.

## Explore the collection

Open interactive HTML files from disk after cloning or extracting. GitHub displays their source.

| Material | Where to start |
| --- | --- |
| 96 English pages and 96 French pages, with source URLs | [Search all text](docs/seo/lookup.html) · [Page index](docs/seo/pages.csv) · [96 translation pairs](docs/seo/language-pairs.csv) |
| Page JSON, Markdown and business data | [Content guide](archive/content/README.md) · [English collection](archive/content/en/business.json) · [French collection](archive/content/fr/business.json) |
| Original site and browser representations | [Unchanged HTML and assets](archive/original/) · [Component data](archive/rsc/) · [Rendered HTML](archive/rendered/) · [Response manifest](archive/responses.jsonl) |
| 679 response records across 487 unique URLs | [Search resources](docs/resources.html) · [CSV](docs/resources.csv) · [Asset inventory](docs/assets.csv) · [Images](docs/images.csv) · [Fonts](docs/fonts.csv) |
| 522 screenshots, interaction states, responsive measurements | [Visual gallery](reference/index.html) · [Design and capture notes](reference/README.md) · [Gallery inventory](reference/gallery.csv) |
| Search, answers and routing | [SEO and AEO audit](docs/seo/README.md) · [Migration plan](docs/seo/migration.csv) · [All links](docs/seo/links.csv) · [Redirects](docs/redirects.csv) |
| Recovery evidence | [Verification](docs/VERIFICATION.md) · [File inventory](docs/files.csv) · [SHA-256 checksums](SHA256SUMS) · [Export checksums](docs/tests/EXPORT-SHA256.txt) |

The private owner package is stored separately and is excluded from this public repository. Reuse of media, client code, trademarks and supplied copy remains subject to the respective owners' rights. [Bundled library and font notices](project/README.md#bundled-notices) accompany the project.
