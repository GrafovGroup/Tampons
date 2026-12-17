# Restore Tampons.ca

Use Python 3.9 or newer. The builder, local web server and integrity checker work with just the Python standard library. The first download from GitHub requires a connection. The private recovery ZIP works without a connection once Python is available. No package manager, npm build, framework server, database, credentials or external asset server is needed to view or edit the site.

## 1. Start with one independent copy

**GitHub** — Clone into an unused directory. For the captured edition, compare the printed commit with the recovery report. If the branch later changes, switch to the recorded commit in this fresh clone before testing.

```sh
git clone https://github.com/GrafovGroup/Tampons.git tampons-clean
cd tampons-clean
git rev-parse HEAD
git fsck --full
```

**Private ZIP** — Keep a separate unmodified copy. Compare the archive digest with the SHA-256 in the owner's receipt before extraction. Extract into a new empty directory, keeping the nested directories and dotfiles. Run the second check from the extracted root. A regular ZIP extractor works.

```sh
shasum -a 256 -c Tampons.ca-Recovery-2026-12-17.zip.sha256
unzip Tampons.ca-Recovery-2026-12-17.zip -d tampons-restored
cd tampons-restored
shasum -a 256 -c PACKAGE-SHA256.txt
```

## 2. Verify, rebuild and open

Run these commands from the directory containing this repository's README. Verify **before editing**. The inventory checks the saved edition. Build to an empty destination to avoid masking a missing input with old files. The private ZIP also contains a ready-to-serve export for direct comparison.

```sh
python3 tools/verify.py
python3 project/build.py --out rebuilt
python3 tools/verify.py --site rebuilt
python3 tools/preview.py --root rebuilt
```

Open [English](http://127.0.0.1:18192/), [French](http://127.0.0.1:18192/fr), [a French city](http://127.0.0.1:18192/fr/zones-desservies/montreal) and [the dispenser model](http://127.0.0.1:18192/products/dispenser-units). Press Ctrl+C to stop. If necessary pass `--port 18193` and adjust the address. The [search index](seo/lookup.html) uses 18192 for preview links. The [visual gallery](../reference/index.html) and search UI also work from disk. For future edits [follow the project instructions](../project/README.md). A shortcut, `python3 tools/start.py`, rebuilds in a temporary directory and opens a browser.

**Do not open original HTML as an application or publish the repository root.** Captured code includes the site's original live endpoints and trackers. Serve only the new export. The preview binds to loopback, adds a noindex header and never acts as an API. Absolute URLs in discovery files and search metadata preserve the source domain. External citations are still real links.

## 3. Recover from a damaged working project

In a fresh copy, restore the affected files from the other backup. Compare SHA-256 first. For an independent conversion of the original HTML and asset bytes into editable fragments, run the commands below. The converter also uses the preserved project scripts and notices. If browser behaviour is damaged, restore `project/runtime` from the second backup.

```sh
python3 project/import_capture.py --out reimport
diff -qr project/source reimport
python3 project/build.py --source reimport --out second-build
python3 tools/verify.py --site second-build
```

To review the exact upstream layout choices, run `python3 project/build.py --as-captured --out original-layout`. The default export checksum applies to the normal build only. Preserve the baseline and make changes in a new working copy. Avoid re-running the live capture tools inside your preserved copy.

## 4. Prepare a replacement host

1. Pin the 192 clean paths and export files. At the web server map each clean path internally to its index.html without appending a slash. Serve the root at `/`, and serve the custom 404 with status 404 on unknown paths. Preserve real paths starting with `_next`. Hosts that exclude underscore directories or always append slashes need configuration. The [redirect register](redirects.csv) includes 191 trailing slash redirects and 18 host/protocol samples. Keep paths and query strings intact. Plan one direct permanent redirect to the HTTPS apex where possible. Avoid loops between edge and static host.
2. Keep the replacement private during testing. Review [search migration, copy and broken schema links](seo/README.md). Reconcile the 25 French city breadcrumbs and review the old address for redirection. Confirm linked claims, business promises, privacy language, media rights and tracking choices. Verify canonical, alternate language, Open Graph and schema URLs on both languages. Retain the current domain and Search Console access. Keep old URLs until a direct equivalent is available.
3. Implement [the three lead workflows](../project/FORMS.md). Replace offline simulation only in the production branch. Verify actual recipient delivery, saved submissions, monitoring, errors and data migration with approved staging accounts. Treat the delivery address and server responses as unknown until verified. Establish ownership of email routing and analytics accounts. Restore any required experiment variants from the operators.
4. Keep domain registration, mail, DNS and the old host active through validation. Obtain an authoritative DNS export, private data backups, access recovery and a rollback target before cutover. Compare with the owner's private infrastructure notes. Verify HTTPS, host redirects, mail routing and renewal. Remove staging indexing restrictions only when the replacement is ready. Submit the sitemap and check both language roots, frequently visited URLs, crawl errors, leads and traffic after cutover. Reverse the cutover if critical delivery or routing fails.
