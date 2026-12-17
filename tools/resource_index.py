"""Build an offline URL and file search from the HTTP response register."""
import csv,json
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'docs'
with (base/'resources.csv').open(encoding='utf8') as f:
    records=json.dumps(list(csv.DictReader(f)),ensure_ascii=False).replace('<',r'\u003c')
page='''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tampons.ca · Response inventory</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f1ea;color:#07171b;font:16px/1.5 system-ui}header{background:#07171b;color:#eaf2f1}
main,header>div{max-width:1120px;margin:auto;padding:24px clamp(16px,4vw,48px)}nav{display:flex;gap:18px;flex-wrap:wrap}
a{color:#8fd3df}h1{font-size:clamp(26px,5vw,44px);line-height:1.15;margin:32px 0 10px}p{max-width:75ch}
label{display:grid;gap:5px;font-weight:600}form{display:flex;gap:12px;flex-wrap:wrap}label:first-child{flex:1;min-width:180px}input,select{font:inherit;font-weight:400;min-width:0;padding:10px;border:1px solid #739298;border-radius:5px;background:white}
article{padding:18px 0;border-top:1px solid #bbc6c8;overflow-wrap:anywhere}strong{display:block;font-size:17px;margin:6px 0}code{font-size:13px}small{display:block;color:#2b5660}b{font-size:13px;color:white;background:#2c6e7f;padding:4px 8px;border-radius:4px}b.bad{background:#9d3a30}
</style>
<header><div><nav><a href="seo/lookup.html">Search page text</a><a href="../reference/index.html">Visual gallery</a><a href="resources.csv" download>Download CSV</a></nav>
<h1>Tampons.ca response inventory</h1>
<p>17 December 2026 · Search the preserved addresses and files by URL, local path, type, status, MIME type or SHA-256. An RSC entry contains the page’s React Server Component data. Paths begin at the archive root.</p></div></header>
<main><form onsubmit="return false"><label>Search<input id="query" placeholder="Try Toronto or woff2" type="search"></label><label>Response type<select id="kind"><option value="">All types</option></select></label><label>HTTP status<select id="status"><option value="">All codes</option></select></label></form>
<p id="total" role="status"></p><div id="results"></div></main>
<script>
const records=DATA,el=id=>document.getElementById(id)
for(const field of ['kind','status'])for(const value of [...new Set(records.map(r=>r[field]))].sort())el(field).add(new Option(value,value))
function search(){
  const terms=el('query').value.toLowerCase().trim().split(/ +/)
  const rows=records.filter(r=>['kind','status'].every(k=>!el(k).value||el(k).value===r[k])&&terms.every(t=>Object.values(r).join(' ').toLowerCase().includes(t)))
  el('total').textContent=rows.length+' of '+records.length+' responses'
  const frag=document.createDocumentFragment()
  for(const r of rows){
    const card=document.createElement('article')
    function add(tag,text){const node=document.createElement(tag);node.textContent=text;card.appendChild(node);return node}
    add('b',r.status+' · '+r.kind).className=r.status==='404'?'bad':''
    add('strong',r.url)
    if(r.location)add('small','→ '+r.location+' · Final destination '+r.final)
    add('code',r.file)
    add('small',[r.mime,Number(r.bytes).toLocaleString('en-CA')+' bytes',r.language,r.utc].filter(Boolean).join(' · '))
    add('small','SHA-256 '+r.sha256)
    frag.appendChild(card)
  }
  el('results').replaceChildren(frag)
}
document.querySelector('form').addEventListener('input',search);search()
</script></html>'''
(base/'resources.html').write_text(page.replace('DATA',records),encoding='utf-8')
