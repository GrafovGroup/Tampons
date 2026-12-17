#!/usr/bin/env python3
"""Optional Chrome geometry audit. Requires Python Playwright and locally installed Chrome."""
from argparse import ArgumentParser
from collections import Counter
import csv
import json
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT.parent / 'tools'))
from preview import server

WIDTHS = (320, 360, 390, 768, 900, 1024, 1440)
MEASURE = """() => {
  const q = s => document.querySelector(s);
  const bounds = el => el.getBoundingClientRect();
  const fit = el => {const rect = bounds(el);
    return rect.width && rect.left >= -.5 && rect.right <= innerWidth + .5};
  const problems = [];
  const cta = q('.header-cta');
  const trigger = q(innerWidth < 900 ? '.nav-burger' : '.desktop-nav');
  if (!fit(cta) || !fit(trigger) || bounds(trigger).right > bounds(cta).left)
    problems.push('header control outside row');
  if (document.body.scrollWidth > innerWidth ||
      document.documentElement.scrollWidth > innerWidth) problems.push('body overflow');
  for (const el of document.querySelectorAll('main *,footer *')) {
    // Dedicated horizontally scrollable tables, the looping marquee and
    // contained layers inside cropped images may exceed their parent's width.
    if (el.closest('.spec-table,.tca-marquee')) continue;
    const rect = bounds(el);
    if (!rect.height || !rect.width || fit(el)) continue;
    let parent = el.parentElement;
    while (parent && parent !== document.body && getComputedStyle(parent).overflowX === 'visible')
      parent = parent.parentElement;
    if (parent === document.body) problems.push('outside viewport ' + el.tagName);
  }
  for (const el of document.querySelectorAll('main h1 .mask-line')) {
    const css = getComputedStyle(el);
    if (el.scrollWidth > el.clientWidth + 2 && css.overflowX === 'hidden')
      problems.push('clipped title');
  }
  for (const el of document.querySelectorAll('main [style*="position:sticky"]:not([data-sticky])')) {
    const sibling = el.nextElementSibling;
    if (sibling && Math.abs(bounds(el).left - bounds(sibling).left) < 1
        && getComputedStyle(el).position === 'sticky') problems.push('stacked sticky content');
  }
  return {body:document.body.scrollWidth, cta_right_gap:Math.floor(innerWidth-bounds(cta).right),
          navigation:trigger.classList.contains('nav-burger') ? 'mobile' : 'desktop',
          issues:[...new Set(problems)].join(' | ')};
}"""


def check(site, out):
    rows = []
    errors = []
    requests = []
    paths = json.loads((PROJECT / 'source/routes.json').read_text(encoding='utf-8'))
    with server(site) as srv, sync_playwright() as pw:
        base = 'http://127.0.0.1:' + str(srv.server_port)
        Thread(target=srv.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel='chrome')
        page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce',
                                service_workers='block', locale='en-CA')
        def guard(route):
            request = route.request
            if request.url.startswith(base + '/') and request.method == 'GET':
                route.continue_()
            else:
                requests.append((request.method, request.url))
                route.abort()
        page.route('**/*', guard)
        page.on('pageerror', lambda e: errors.append(str(e)))
        for route in paths:
            response = page.goto(base + route)
            if response.status != 200:
                raise ValueError(route)
            page.evaluate('document.fonts.ready')
            for width in WIDTHS:
                page.set_viewport_size({'width': width, 'height': 844})
                result = page.evaluate(MEASURE)
                rows.append({'route': route, 'width': width, **result})
        version = browser.version
        browser.close()
        srv.shutdown()
    with out.open('x', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    failure = Counter(row['issues'] for row in rows if row['issues'])
    print(f'Chrome {version}, {len(paths)} paths, {len(rows)} viewports, {sum(failure.values())} geometry issues')
    print(f'{len(errors)} JavaScript errors, {len(requests)} blocked requests')
    if failure or errors or requests:
        print(failure, errors[:3], requests[:3])
        sys.exit(1)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('out', type=Path, help='new CSV filename')
    options = parser.parse_args()
    check(options.site, options.out)
