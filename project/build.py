#!/usr/bin/env python3
"""Export the editable Tampons.ca project to an empty directory, offline."""
import argparse
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re
import shutil

PROJECT = Path(__file__).resolve().parent
TOKEN = re.compile(r'\{\{([a-zA-Z_0-9]+)\}\}')


@lru_cache(None)
def read(path):
    return path.read_text(encoding='utf-8').rstrip('\n')


def render(path, data):
    return TOKEN.sub(lambda m: data[m[1]], read(path))


def schema(folder):
    blocks = json.loads(read(folder / 'schema.json'))
    result = {}
    for index, block in enumerate(blocks, 1):
        value = json.dumps(block, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        value = value.replace('<', r'\u003c')
        result[f'schema_{index}'] = '<script type="application/ld+json">' + value + '</script>'
    return result


def export(source, out, as_captured=False):
    if out.exists() and any(out.iterdir()):
        raise ValueError('Choose an empty or new output directory. No files were overwritten.')
    templates = source / 'templates'
    routes = json.loads(read(source / 'routes.json'))
    shutil.copytree(source / 'public', out, dirs_exist_ok=True)
    shutil.copytree(PROJECT / 'runtime', out / 'local', dirs_exist_ok=True)
    shutil.copytree(PROJECT / 'licenses', out / 'local/licenses')
    for route, info in routes.items():
        if not re.fullmatch(r'/(?:[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*)?', route):
            raise ValueError(f'Unsafe page path {route}')
        for language in ['EN', 'FR']:
            if info[language] not in routes:
                raise ValueError(f'Missing {language} link on {route}')
        language = info['lang']
        shared = templates / language
        page = source / 'pages' / info['folder']
        main = render(page / 'main.html', schema(page))
        extras = []
        if '<canvas' in main:
            extras.extend(['three.r149.js', 'dispenser.js'])
        if '<form ' in main:
            extras.append('forms.js')
        for extra in extras:
            if not (out / 'local' / extra).is_file():
                raise ValueError(f'Missing script {extra}')
        data = {
            'lang': language,
            'repairs': '' if as_captured else '<link rel="stylesheet" href="/local/repairs.css"/>',
            'metadata': read(page / 'head.html'),
            'intro': render(shared / 'intro.html', schema(shared)),
            'header': render(shared / 'header.html', {k: escape(info[k]) for k in ('EN', 'FR')}),
            'main': main,
            'call': read(shared / 'quote-banner.html') if info['banner'] else '',
            'footer': read(shared / 'footer.html'),
            'extras': '\n'.join(f'<script defer src="/local/{file}"></script>' for file in extras),
        }
        destination = out / route[1:] / 'index.html'
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('x', encoding='utf-8', newline='\n') as file:
            file.write(render(templates / 'layout.html', data) + '\n')
    print(f'Built {len(routes)} pages and the 404 template in {out}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', required=True, type=Path, help='new or empty static export directory')
    cli.add_argument('--source', default=PROJECT / 'source', type=Path, help='optional independent import')
    cli.add_argument('--as-captured', action='store_true', help='omit clipping and sticky layout repairs')
    args = cli.parse_args()
    export(args.source.resolve(), args.out.resolve(), args.as_captured)
