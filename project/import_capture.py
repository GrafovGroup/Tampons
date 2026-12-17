#!/usr/bin/env python3
"""Optional one-time conversion of the 2026-12-17 capture. Does no network I/O.

The build itself has no dependency on this script, the archive, or third-party
packages. Run against a fresh directory to audit the initial extraction.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

SCRIPT = re.compile(r'<script(?! type="application/ld\+json")[^>]*>.*?</script>', re.S)
SCHEMA = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
MODEL = 'b45a9d0d4dd86382f935546bbcb479fc5dca9a377cf5bd01dd31cb77c99c9708'
POLICY = """<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; form-action 'none'; connect-src 'none'; base-uri 'none'; object-src 'none'"/>"""


def write(file, value):
    file.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(value, str):
        value = json.dumps(value, indent=2, ensure_ascii=False)
    value = value.rstrip() + '\n'
    if file.exists() and file.read_text(encoding='utf-8') != value:
        raise ValueError(f'Unexpected variation in shared template {file}')
    if not file.exists():
        file.write_text(value, encoding='utf-8')


def library(chunk, target):
    """Recover only the bundled Three.js r149 classes and renderer."""
    raw = chunk.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MODEL:
        raise ValueError('Unreviewed chunk. Check the library boundary again.')
    code = raw.decode().split('n=e.i(71645);', 1)[1]
    library, component = code.split('function rP(){', 1)
    binding = component[component.index('rR.Composite='):].split(',new Float32Array(1),"u">typeof __THREE_DEVTOOLS__')[0]
    license_text = Path(__file__).with_name('runtime').joinpath('THREE-LICENSE.txt').read_text(encoding='utf-8')
    write(target, '/*!\n' + license_text + '*/\n(() => {\n"use strict";let t;\n' + library + '\n' + binding + ''';
window.Dispenser3D = {
  WebGLRenderer:nJ, Scene:nZ, PerspectiveCamera:tC, AmbientLight:rS, DirectionalLight:rb,
  MeshStandardMaterial:rn, Group:nG, Mesh:ty, BoxGeometry:tb, CylinderGeometry:ri
};
})();
''')


def lines(fragment):
    # Leave inline text and inline element boundaries untouched. Break only
    # at block boundaries so the editable partial isn't one giant line.
    return re.sub(r'(?<=>)(?=<(?:div|section|header|footer|nav|main|form|label|li|ol|ul|p|h[1-6]|table|tr|thead|tbody|meta|link|script|html|head|body)\b)', '\n', fragment)


def structure(html):
    blocks = []
    def schema(match):
        blocks.append(json.loads(match.group(1)))
        return '{{schema_' + str(len(blocks)) + '}}'
    return SCHEMA.sub(schema, html), blocks


def page(source, original, root):
    path = '/' + source.parent.relative_to(original).as_posix().strip('.')
    raw = source.read_text(encoding='utf-8')
    lang = re.search(r'<html lang="(en|fr)-CA">', raw)[1]
    result = SCRIPT.sub('', raw)
    result = re.sub(r'<link rel="preload" as="script"[^>]+>', '', result)
    result = re.sub(r'<div hidden=""><!--\$--><!--/\$--></div>|<!--.*?-->', '', result)
    common, content = result.split('<title>', 1)
    common = common.replace('lang="' + lang + '-CA"', 'lang="{{lang}}-CA"')
    common = common.replace('<meta charSet="utf-8"/>', '<meta charSet="utf-8"/>' + POLICY)
    metadata, rest = content.split('</head>')
    body, rest = rest.split('<header ')
    body_tag, start = body.split('>', 1)
    header, rest = rest.split('</header>')
    links = {label: href for href, label in re.findall(r'href="([^"]+)">(EN|FR)</a>', header)}
    header = re.sub(r'href="[^"]+">(EN|FR)</a>', r'href="{{\1}}">\1</a>', header)
    main, rest = rest.split('</main>')
    call, footer = rest.split('<footer ')
    footer, end = footer.split('</footer>')
    if end != '</body></html>' or set(links) != {'EN', 'FR'}:
        raise ValueError(path)
    intro, commons = structure(start)
    content, blocks = structure(main)
    if '<form ' in content:
        name = 'contact' if 'name="message"' in content else ('full-quote' if 'name="facilityType"' in content else 'hero-quick-quote')
        content = content.replace('<form ', '<form method="dialog" data-form="' + name + '" ')
    shell = lines(common) + '''
{{metadata}}
<link rel="stylesheet" href="/local/ui.css"/>
{{repairs}}
<noscript><link rel="stylesheet" href="/local/no-script.css"/></noscript>
{{extras}}
<script src="/local/ui.js" defer></script>
</head>
''' + body_tag + '''>
{{intro}}
{{header}}
{{main}}
{{call}}
{{footer}}
</body>
</html>'''
    templates = root / 'templates'
    local = templates / lang
    write(templates / 'layout.html', shell)
    write(local / 'intro.html', lines(intro))
    write(local / 'schema.json', commons)
    write(local / 'header.html', lines('<header ' + header + '</header>'))
    write(local / 'footer.html', lines('<footer ' + footer + '</footer>'))
    if call:
        write(local / 'quote-banner.html', lines(call))
    folder = root / 'pages' / lang / (path[4:] if lang == 'fr' else path[1:])
    write(folder / 'head.html', lines('<title>' + metadata))
    write(folder / 'main.html', lines(content + '</main>'))
    write(folder / 'schema.json', blocks)
    return path, {'lang': lang, 'folder': folder.relative_to(root / 'pages').as_posix(),
                  'EN': links['EN'], 'FR': links['FR'], 'banner': bool(call)}


def extract(archive, target):
    original = archive / 'original'
    if target.exists() and any(target.iterdir()):
        raise ValueError('Use a new or empty destination for the capture import.')
    routes = {}
    for file in sorted(original.rglob('*')):
        if not file.is_file():
            continue
        if file.name == 'index.html':
            path, data = page(file, original, target)
            routes[path] = data
        elif file.name == 'd061cfd7aeac8d20.js':
            library(file, target / 'public/local/three.r149.js')
        elif file.suffix in ('.woff2', '.png', '.ico', '.svg', '.css', '.webp', '.txt', '.xml'):
            out = target / 'public' / file.relative_to(original)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, out)
    if not routes:
        raise ValueError('Missing archive/original pages')
    write(target / 'routes.json', dict(sorted(routes.items())))
    for error in sorted((archive / 'errors').glob('*.html')):
        raw = error.read_text(encoding='utf-8')
        if '<main style="text-align:center;' in raw and 'Page not found' in raw:
            head = SCRIPT.sub('', raw.split('</head>')[0])
            head = re.sub(r'<link rel="preload" as="script"[^>]+>', '', head)
            head = head.replace('<html id="__next_error__">', '<html lang="en">')
            body = raw[raw.index('<body style='):raw.index('</main>')+7]
            write(target / 'public/404.html', lines(head + '</head>' + body + '</body></html>'))
            break
    else:
        raise ValueError('Missing HTML error template')
    print(f'Imported {len(routes)} pages to {target}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive', type=Path, default=Path(__file__).resolve().parents[1] / 'archive')
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    extract(args.archive, args.out)
