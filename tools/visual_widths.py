"""Measure unmodified site headers in network-isolated Chrome using local originals."""
import csv
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=ROOT/'archive/original'
WIDTHS=[320,360,361,375,390,414,480,481,560,561,640,768,820,899,900,920,960,980,1000,1024,1040,1060,1080,1100,1120,1140,1152,1180,1200,1280,1366,1440,1600,1920]

def replay(route):
    url=urlsplit(route.request.url)
    path=ORIGINAL/url.path.lstrip('/')
    if path.is_dir():
        path=path/'index.html'
    if (url.hostname=='tampons.ca' and route.request.method=='GET' and not url.query
            and path.is_file() and ORIGINAL in path.resolve().parents):
        route.fulfill(path=path)
    else:
        route.abort('blockedbyclient')

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    context=browser.new_context(service_workers='block',reduced_motion='reduce',locale='en-CA')
    context.route('**/*',replay)
    rows=[]
    for route in ['/','/fr']:
        page=context.new_page()
        page.goto('https://tampons.ca'+route)
        page.evaluate("document.fonts.ready.then(()=>true)")
        page.wait_for_timeout(250)
        for width in WIDTHS:
            page.set_viewport_size(dict(width=width,height=900))
            row=page.evaluate("""async()=>{
                await new Promise(r=>requestAnimationFrame(r))
                const get=s=>document.querySelector(s).getBoundingClientRect()
                const nav=get('.desktop-nav')
                const btn=get('.header-cta')
                const header=get('.site-header')
                const panels=[...document.querySelectorAll('[data-menu-panel]')].map(e=>e.getBoundingClientRect().right)
                const panelRight=Math.max(...panels)
                const round=n=>Math.round(n*100)/100
                return {width:innerWidth,menu:nav.width?'inline':'burger',headerHeight:header.height,
                  mainPadding:get('main section').top,ctaRight:round(btn.right),ctaPastEdge:round(Math.max(0,btn.right-innerWidth)),
                  rightmostPanel:round(panelRight),panelPastEdge:round(Math.max(0,panelRight-innerWidth)),
                  h1Size:getComputedStyle(document.querySelector('h1')).fontSize}
            }""")
            rows.append(dict(path=route,**row))
        page.close()
    browser.close()

with (ROOT/'reference/header-widths.csv').open('w',newline='',encoding='utf-8') as file:
    out=csv.DictWriter(file,fieldnames=list(rows[0]))
    out.writeheader()
    out.writerows(rows)
