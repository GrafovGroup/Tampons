#!/usr/bin/env python3
"""Check saved live browser evidence and rebuild the offline visual reference index."""
import csv
import hashlib
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'reference'
ARCHIVE=ROOT/'archive'
BASE='https://tampons.ca'
VIEWS={'desktop':(1440,900),'mobile':(390,844)}
sections={
    'Home': ['', 'fr'],
    'Contact & quotes': ['contact','get-a-quote','demander-une-soumission'],
    'Services': ['services'],
    'Products': ['products','produits'],
    'Industries': ['industries'],
    'Coverage': ['service-areas','zones-desservies'],
    'Compliance': ['menstrual-equity-laws','lois-equite-menstruelle'],
    'Guides': ['guides'],
    'Blog': ['blog','blogue'],
    'Company & help': ['about','a-propos','how-it-works','comment-ca-fonctionne',
                       'how-we-supply','notre-approvisionnement','faq'],
    'Site policies': ['terms','privacy','conditions','confidentialite'],
    'Errors': []
}

def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def save_csv(file,rows):
    with (REF/file).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main():
    sitemap=[el.text for el in ElementTree.parse(ARCHIVE/'original/sitemap.xml').findall('.//{*}loc')]
    original={d['url']:d for d in map(json.loads,(ARCHIVE/'responses.jsonl').read_text().splitlines()) if d['mode']=='get'}
    pages=defaultdict(set)
    evidence={}
    for file in sorted((REF/'assets').glob('*.json')):
        d=json.loads(file.read_text())
        url=d['url']
        blob=ARCHIVE/'original'/urlsplit(url).path.lstrip('/')
        assert digest(blob)==d['sha256']==original[url]['sha256'],url
        evidence[url]=dict(url=url,contentType=d['contentType'],bytes=d['bytes'],sha256=d['sha256'],at=d['at'],
                           pageLoads=0,stateLoads=0,errorLoads=0)
    gallery=[]
    measurements=[]
    counts=Counter()
    blocked=Counter()
    links=set()
    assets=set()
    browsers=set()
    for record in sorted((REF/'records').rglob('*.json')):
        group=record.parts[-3]
        d=json.loads(record.read_text())
        url=d['url']
        p=urlsplit(url).path
        view=d['view']
        browsers.add(d['browser'])
        assert d['responseSha256']==original[url]['sha256']==digest(ARCHIVE/original[url]['file']),url
        assert not d['errors'],(url,d['errors'])
        assert d['document'][0]==VIEWS[view][0],(url,view,d['document'])
        assert all(img[1] and img[2] for img in d['currentImages']),(url,'undecoded image')
        counts[group+'Responses']+=1
        if 'renderedSha256' in d:
            dom=(REF/'errors/dom'/(record.stem+'.html') if group=='errors'
                 else ARCHIVE/'rendered'/p.lstrip('/')/'index.html')
            assert digest(dom)==d['renderedSha256'],url
            counts[group+'DOMs']+=1
        if group=='pages':
            pages[view].add(url)
            links.update(d['links'])
            counts['loadedImgElements']+=len(d['currentImages'])
            assert d['reveal'][0]==d['reveal'][1],url
            if d['unrevealed']:
                assert p.endswith('/dispenser-units') and len(d['unrevealed'])==3,url
            for selector,sample in d['samples'].items():
                x,y,w,h=sample['box']
                measurements.append(dict(url=url,view=view,selector=selector,x=x,y=y,width=w,height=h,
                                         **{k:v for k,v in sample.items() if k!='box'}))
        for action,method,typ,target in d['requests']:
            assert method=='GET'
            if action=='asset':
                evidence[target][group[:-1]+'Loads']+=1
                if group=='pages':assets.add(target)
            elif action=='block':
                assert typ in ('script','fetch')
                blocked[' / '.join([group,typ,urlsplit(target).netloc])]+=1
            else:
                assert action=='document' and target==url
        for i,frame in enumerate(d.get('states',[d])):
            file=REF/frame['file']
            assert digest(file)==frame['screenshotSha256'],file
            with file.open('rb') as f:
                assert f.read(8)==b'\x89PNG\r\n\x1a\n'
                f.seek(16)
                width,height=struct.unpack('>II',f.read(8))
            if group=='states':assert (width,height)==VIEWS[view],file
            else:assert [width,height]==d['document'],(file,width,height,d['document'])
            slug=p.removeprefix('/fr/').lstrip('/').split('/')[0]
            section=('Errors' if group=='errors' else next(k for k,v in sections.items() if slug in v))
            label=frame['title'] if group=='states' else 'Page not found' if group=='errors' else d['title'].removesuffix(' | Tampons.ca')
            gallery.append(dict(url=url,section=section,language=d['lang'][:2] or 'en',group=group,
                                view=view,label=label,viewport='×'.join(map(str,VIEWS[view])),
                                width=width,height=height,scrollY=frame.get('scrollY',0),file=frame['file'],
                                evidence=record.relative_to(REF).as_posix(),at=d['at'],sha256=frame['screenshotSha256'],
                                interactionOrder=i,interaction=frame.get('key',''),bytes=file.stat().st_size))
    for view in VIEWS:assert pages[view]==set(sitemap)
    files={p.relative_to(REF).as_posix() for p in REF.rglob('*.png')}
    assert len(files)==len(gallery) and files=={r['file'] for r in gallery}
    gallery.sort(key=lambda r:(['pages','states','errors'].index(r['group']),list(sections).index(r['section']),
                               sitemap.index(r['url'])%96 if r['url'] in sitemap else r['url'],
                               r['language'],r['interactionOrder'],r['view']))
    save_csv('gallery.csv',gallery)
    save_csv('measurements.csv',measurements)
    save_csv('runtime-assets.csv',sorted(evidence.values(),key=lambda r:r['url']))
    total=len(gallery)
    summary=dict(screenshots=total,screenBytes=sum(r['bytes'] for r in gallery),
                 byGroup=dict(Counter(r['group'] for r in gallery)),byView=dict(Counter(r['view'] for r in gallery)),
                 byGroupAndView=dict(Counter(r['group']+' / '+r['view'] for r in gallery)),
                 byDisplayedLanguage=dict(Counter(r['language'] for r in gallery)),
                 chrome=sorted(browsers),viewport=VIEWS,matchesToArchive=dict(counts),runtimeAssets=len(evidence),
                 runtimeAssetsWithinSitemap=len(assets),distinctHrefValues=len(links),blockedPerNavigationTargets=dict(blocked),
                 computedStyleSamples=len(measurements),uncaughtPageErrors=0,missingImages=0,
                 horizontalOverflowAtCapturedWidths=0,unmatchedResponseBodies=0,unmatchedRuntimeAssets=0)
    (REF/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    columns='url section language group view label viewport width height file evidence interaction'.split()
    subset=[{k:r[k] for k in columns} for r in gallery]
    data=json.dumps(subset,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    template=(ROOT/'tools/visual_gallery.html.in').read_text()
    output=template.replace('@@RECORDS@@',data).replace('@@TOTAL@@',str(total))
    (REF/'index.html').write_text(output,encoding='utf8')
    print(json.dumps(summary,indent=2,sort_keys=True))

if __name__=='__main__':
    main()
