"""Standard library verification of the preserved files and optional fresh static export."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
from xml.etree import ElementTree
from urllib.parse import urlsplit
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
def check(ok,message):
    if not ok:raise ValueError(message)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sums(base,manifest,strict=False):
    expected={}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        sha,name=line.split('  ',1)
        p=base/name
        check(name not in expected and base in p.resolve().parents and not p.is_symlink(),name)
        check(p.is_file() and sha==digest(p),'missing or changed '+name)
        expected[name]=sha
    if strict:
        actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}
        check(set(expected)==actual,'unexpected export files '+str(actual-set(expected)))
    print('Matched',len(expected),'file hashes against',manifest.name)
def rows(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def main(site):
    sums(ROOT,ROOT/'SHA256SUMS')
    archive=ROOT/'archive'
    records=list(map(json.loads,(archive/'responses.jsonl').read_text(encoding='utf8').splitlines()))
    index={(r['mode'],r['url']):r for r in records}
    check(len(index)==len(records)==679,'response count')
    routes=set()
    for key,r in index.items():
        file=archive/r['file']
        check(digest(file)==r['sha256'] and file.stat().st_size==r['bytes'],r['file'])
        if r['kind']=='page':
            path=urlsplit(r['url']).path
            routes.add(path)
            check(index['rsc',r['url']]['status']==200,path+' component stream')
            for view in ['desktop','mobile']:
                name=path[1:].replace('/','__') or 'home'
                data=json.loads((ROOT/'reference/records/pages'/view/(name+'.json')).read_bytes())
                check(data['responseSha256']==r['sha256'],path+' browser response')
                if view=='desktop':check(digest(archive/'rendered'/path[1:]/'index.html')==data['renderedSha256'],path+' DOM')
    for name in ('recheck.csv','third-read.csv'):
        extra=rows(archive/name)
        check(len(extra)==len(index) and set((x['mode'],x['url']) for x in extra)==set(index),'read coverage '+name)
        for x in extra:
            r=index[x['mode'],x['url']]
            check((x['sha256'],int(x['status']),x['location'])==(r['sha256'],r['status'],r['headers'].get('location','')),x['url']+' '+name)
    print('Verified all 679 responses, two independent rechecks and browser HTML digests')
    sm={urlsplit(x.text).path for x in ElementTree.parse(archive/'original/sitemap.xml').findall('.//{*}loc')}
    pages=json.loads((archive/'content/page-index.json').read_bytes())
    build=json.loads((ROOT/'project/source/routes.json').read_bytes())
    check(routes==sm==set(pages)==set(build) and len(routes)==192,'path set mismatch')
    for path,info in pages.items():
        record=json.loads((archive/'content'/info['json']).read_bytes())
        check(record['source_sha256']==digest(ROOT/record['source']),path+' source')
        check((archive/'content'/info['markdown']).stat().st_size>0,path+' markdown')
        check(pages[info['translation']]['translation']==path,path+' translation')
    gallery=rows(ROOT/'reference/gallery.csv')
    check(Counter(i['group'] for i in gallery)=={'pages':384,'states':132,'errors':6},'gallery count')
    for item in gallery:
        check(digest(ROOT/'reference'/item['file'])==item['sha256'],item['file'])
    print('Verified 192 content pairs of JSON and Markdown, all 96 translation pairs and 522 screenshots')
    if site:sums(site.resolve(),ROOT/'docs/tests/EXPORT-SHA256.txt',True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--site',type=Path,help='fresh default export to compare, including exact file list')
    try:main(p.parse_args().site)
    except (OSError,ValueError,KeyError) as err:sys.exit('Verification failed: '+str(err))
