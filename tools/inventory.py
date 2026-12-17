"""Build derivative tables and verify decoded images, OpenType tables and browser evidence."""
import csv, hashlib, json, re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from PIL import Image
from fontTools.ttLib import TTFont
R=Path(__file__).resolve().parents[1];A=R/'archive'
def table(name,data):
    with (R/'docs'/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def main():
    rows=list(map(json.loads,(A/'responses.jsonl').read_text().splitlines()))
    records=[];assets=[];images=[];fonts=[];redirects=[]
    for r in rows:
        file=A/r['file'];data=file.read_bytes();sha=hashlib.sha256(data).hexdigest()
        assert sha==r['sha256'] and len(data)==r['bytes']
        kind=r['kind']
        rec=dict(mode=r['mode'],url=r['url'],kind=kind,status=r['status'],location=r['headers'].get('location',''),final=r['final_url'],final_status=r['final_status'],language=r.get('language',''),mime=r['mime'],file='archive/'+r['file'],bytes=len(data),sha256=sha,utc=r['retrieved'],sources=len(r['sources']))
        records.append(rec)
        if kind=='redirect':redirects.append({k:rec[k] for k in ('url','status','location','final','final_status')})
        if kind in ('script','style','image','font','integration','file','variant'):assets.append(rec)
        if kind=='image':
            if file.suffix=='.svg':
                root=ET.fromstring(data)
                assert root.tag.endswith('svg')
                w,h=root.attrib['viewBox'].split()[2:];fmt='SVG';extra='vector'
            else:
                with Image.open(file) as img:
                    img.load();w,h=img.size;fmt=img.format;extra=str(sorted(img.ico.sizes())) if fmt=='ICO' else ''
            images.append(dict(**rec,width=w,height=h,format=fmt,details=extra))
        if kind=='font':
            font=TTFont(file,checkChecksums=2)
            for tag in font.keys():
                if tag!='GlyphOrder':font.getTableData(tag)
            labels=font['name']
            fonts.append(dict(**rec,family=labels.getBestFamilyName(),style=labels.getBestSubFamilyName(),weight=font['OS/2'].usWeightClass,glyphs=len(font.getGlyphOrder()),version=labels.getDebugName(5)))
            font.close()
    for k,items in [('resources',records),('redirects',redirects),('assets',assets),('images',images),('fonts',fonts)]:table(k+'.csv',items)
    counts=dict(records=len(rows),urls=len(set(r['url'] for r in rows)),bodies=len(set(r['file'] for r in rows)),response_bytes=sum(r['bytes'] for r in rows),kinds=dict(Counter(r['kind'] for r in rows)),statuses=dict(Counter(r['status'] for r in rows)),first_party_assets=sum(1 for r in assets if r['kind']!='integration'),raster_dimensions=dict(Counter(str(x['width'])+'x'+str(x['height']) for x in images if x['format']=='WEBP')))
    print(counts);(R/'docs/inventory.json').write_text(json.dumps(counts,indent=2)+'\n')
    # Independently extract first-party route strings from the deployed page components.
    pages={urlsplit(r['url']).path for r in rows if r['kind']=='page'}
    manifest=next((A/'original/_next').rglob('_ssgManifest.js')).read_text()
    routes=json.loads(re.search(r'new Set\((\[.*?\])\)',manifest)[1])
    patterns=[dict(pattern=x,matches=len([p for p in pages if re.fullmatch(re.sub(r'\[\w+\]',r'[^/]+',x),p)])) for x in routes]
    assert all(p['matches'] for p in patterns)
    table('route-patterns.csv',patterns)
    js=[]
    for f in sorted((A/'original/_next/static/chunks').glob('*.js')):
        for value in sorted(set(re.findall(r'["\x27](/[a-z][-a-z0-9/]+)["\x27]',f.read_text()))):
            reason='page' if value in pages else 'write endpoint, excluded' if value=='/api/quote' else 'framework internal or test constant'
            js.append(dict(file=f.name,route=value,classification=reason))
    table('javascript-routes.csv',js)
if __name__=='__main__':main()
