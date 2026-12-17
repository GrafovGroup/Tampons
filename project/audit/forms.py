#!/usr/bin/env python3
"""Extract lead form field contracts. Requires Beautiful Soup 4 for this audit only."""
from pathlib import Path
import json
import sys
from bs4 import BeautifulSoup

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / 'source'
ORIGINAL = PROJECT.parent / 'archive' / 'original'
DOM_ATTRS = ('name', 'type', 'rows', 'value', 'min', 'max', 'minlength', 'maxlength', 'pattern', 'step', 'placeholder')


def fields(form):
    result = []
    for element in form.select('input,select,textarea'):
        data = {'tag': element.name, **{k: element[k] for k in DOM_ATTRS if element.has_attr(k)}}
        label = element.find_parent('label')
        data['label'] = label.find('span').get_text(strip=True)
        data['required'] = element.has_attr('required')
        if data.get('type') == 'checkbox':
            data['checked'] = element.has_attr('checked')
        elif element.name == 'select':
            options = element.select('option')
            data['choices'] = [{'label': o.get_text(strip=True), 'value': o.get('value', o.get_text(strip=True))} for o in options]
            data['default'] = next((option['value'] for o, option in zip(options, data['choices']) if o.has_attr('selected')), data['choices'][0]['value'])
        result.append(data)
    return result


def collect():
    routes = json.loads((SOURCE / 'routes.json').read_text(encoding='utf-8'))
    contracts = []
    for route, info in routes.items():
        raw = (ORIGINAL / route[1:] / 'index.html').read_text(encoding='utf-8')
        source = (SOURCE / 'pages' / info['folder'] / 'main.html').read_text(encoding='utf-8')
        if '<form ' not in raw and '<form ' not in source:
            continue
        page = BeautifulSoup(raw, 'html.parser')
        form, = page.select('form')
        copy, = BeautifulSoup(source, 'html.parser').select('form')
        name = copy['data-form']
        chunk, = [s['src'] for s in page.select('script[src^="/_next/"]')
                  if 'form:"' + name + '"' in (ORIGINAL / s['src'][1:]).read_text(encoding='utf-8')]
        if fields(form) != fields(copy):
            raise ValueError('Reconstructed fields differ on ' + route)
        contracts.append({
            'url': 'https://tampons.ca' + route, 'form': name, 'lang': info['lang'],
            'original_client_chunk': chunk,
            'noValidate': form.has_attr('novalidate'),
            'submit_label': form.select_one('[type=submit]').get_text(strip=True),
            'controls': fields(form)
        })
    return contracts


if __name__ == '__main__':
    records = collect()
    payload = json.dumps(records, ensure_ascii=False, indent=2) + '\n'
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open('x', encoding='utf-8', newline='\n') as f:
            f.write(payload)
    elif payload != (PROJECT / 'contracts/forms.json').read_text(encoding='utf-8'):
        raise ValueError('Contract drift detected')
    print(f"{len(records)} matching forms, {sum(len(form['controls']) for form in records)} controls")
