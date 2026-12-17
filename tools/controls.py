"""Exercise offline interaction states. Only ever serves a local static export."""
from pathlib import Path
import argparse,asyncio,json,threading
from playwright.async_api import async_playwright
from visual import context_options
from preview import server

ROOT=Path(__file__).resolve().parents[1]
async def verify(base,out):
    errors=[];blocked=[];checks=[]
    async def guard(route):
        req=route.request
        if req.url.startswith(base+'/') and req.method=='GET':
            await route.continue_()
        else:
            blocked.append([req.method,req.url]);await route.abort()
    async def test(browser,fr,view):
        lang='fr' if fr else 'en'
        home='/fr' if fr else '/'
        quote='/fr/demander-une-soumission' if fr else '/get-a-quote'
        contact='/fr/contact' if fr else '/contact'
        dispenser='/fr/produits/dispenser-units' if fr else '/products/dispenser-units'
        ctx=await browser.new_context(**context_options(view))
        await ctx.route('**/*',guard)
        p=await ctx.new_page()
        p.set_default_timeout(12000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('console',lambda m:errors.append(m.text[:250]) if m.type=='error' else None)
        p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
        def mark(label,count=1):
            checks.append(dict(lang=lang,view=view,check=label,count=count))
        async def goto(path):
            r=await p.goto(base+path)
            assert p.url==base+path and r.status==200
        await goto(home)
        if view=='desktop':
            buttons=await p.locator('[data-menu-trigger]').all()
            assert len(buttons)==6
            for btn in buttons:
                await btn.hover()
                await p.wait_for_function("id=>document.getElementById(id).classList.contains('open')",arg=await btn.get_attribute('aria-controls'))
                await btn.press('Escape')
                assert await btn.get_attribute('aria-expanded')=='false'
            mark('dropdown hover and Escape',len(buttons))
            await buttons[0].hover()
            await p.locator('#nav-panel-services a').first.click()
        else:
            await p.locator('.nav-burger').click()
            menu=p.locator('#mobile-nav')
            links=await menu.locator('a').evaluate_all("els=>els.map(a=>a.getAttribute('href'))")
            live=json.loads((ROOT/'reference/records/states/mobile'/('fr.json' if fr else 'home.json')).read_bytes())
            assert links==next(s['links'] for s in live['states'] if s['key']=='menu-open')
            mark('mobile menu targets',len(links))
            await menu.locator('button').first.click()
            await menu.wait_for(state='detached')
            await p.locator('.nav-burger').click()
            await menu.locator('a').first.click()
        await p.wait_for_url(base+('/fr/services' if fr else '/services'))
        mark('menu navigation')
        if view=='mobile':
            await p.locator('.nav-burger').click()
            await p.locator('#mobile-nav .languages a').nth(0 if fr else 1).click()
        else:
            await p.locator('.header-lang a').nth(0 if fr else 1).click()
        await p.wait_for_url(base+('/services' if fr else '/fr/services'))
        mark('language switch on a detail route')
        await goto(home)
        buttons=await p.locator('[data-acc-group] button').all()
        assert buttons
        for btn in buttons:
            state=await btn.get_attribute('aria-expanded')
            await btn.click()
            assert await btn.get_attribute('aria-expanded')!=state
            await btn.click()
            assert await btn.get_attribute('aria-expanded')==state
        mark('FAQ toggles',len(buttons))
        for path in (home,quote,contact):
            if path!=home:await goto(path)
            form=p.locator('form')
            kind=await form.get_attribute('data-form')
            assert kind and p.url==base+path
            # These calls are confined to the offline copy. The browser also denies all writes.
            await form.evaluate('f=>f.requestSubmit()')
            assert not await p.locator('[data-simulation]').count()
            if path==contact:assert await form.locator('[aria-invalid=true]').count()==3
            else:assert await form.locator(':invalid').count()>0
            for select in await form.locator('select').all():await select.select_option(index=1)
            for name,value in dict(washrooms='12',sites='2',cityProvince='Toronto, ON',name='Preview Example',email='invalid',message='Offline check only',notes='Synthetic data').items():
                el=form.locator('[name="'+name+'"]')
                if await el.count():await el.fill(value)
            await form.evaluate('f=>f.requestSubmit()')
            assert not await p.locator('[data-simulation]').count()
            await form.locator('[name=email]').fill('test@example.invalid')
            if path==quote:
                await form.locator('[type=checkbox]').nth(1).check()
                assert await form.locator(':checked[type=checkbox]').count()==2
            await form.locator('[type=submit]').click()
            panel=p.locator('[data-simulation]')
            await panel.wait_for()
            assert ('Aucun envoi' if fr else 'Nothing was sent') in await panel.inner_text()
            await panel.locator('summary').click()
            assert await panel.locator('details p').is_visible()
            await panel.locator('button').click()
            assert await form.is_visible()
            mark('empty, invalid email, simulated success, failure text and retry on '+kind)
        await p.emulate_media(reduced_motion='no-preference')
        await p.evaluate("sessionStorage.removeItem('tca-seen')")
        await goto(home)
        await p.wait_for_function("()=>sessionStorage.getItem('tca-seen')==='1'")
        mark('first visit intro')
        for path in (home,dispenser):
            if path!=home:await goto(path)
            if path==dispenser:
                await p.wait_for_function("()=>document.querySelector('canvas').width>300 && window.Dispenser3D")
                assert await p.evaluate("""()=>{let c=document.querySelector('canvas');let gl=c.getContext('webgl2')||c.getContext('webgl');return !!gl&&!gl.isContextLost()}""")
            for idx in range(4):
                await p.evaluate("""i=>{const box=document.querySelector('[data-scrub]'),pin=box.querySelector('[data-sticky]');
                  const base=scrollY+box.getBoundingClientRect().top;
                  const top=pin ? base-parseFloat(getComputedStyle(pin).top)+(box.offsetHeight-pin.offsetHeight)*(i+.35)/4 :
                  base-.3*innerHeight+(box.offsetHeight-.6*innerHeight)*(i+.5)/4;
                  scrollTo({top,behavior:'instant'})}""",idx)
                await p.wait_for_function("i=>document.querySelectorAll('[data-step]')[i].style.opacity==='1'",arg=idx)
                if path==dispenser:
                    ratio=float(await p.locator('canvas').get_attribute('data-ratio'))
                    assert idx/4<=ratio<=(idx+1)/4
            mark('WebGL scroll stages' if path==dispenser else 'process steps',4)
        await ctx.close()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(channel='chrome',headless=True)
        version=b.version
        await asyncio.gather(*(test(b,fr,view) for fr in (False,True) for view in ('desktop','mobile')))
        await b.close()
    data=dict(chrome=version,errors=errors,outbound_or_writes=blocked,checks=sorted(checks,key=lambda r:tuple(r.values())))
    out.write_text(json.dumps(data,indent=2)+'\n')
    print(len(checks),'interaction groups, errors',errors,'blocked',blocked)
    if errors or blocked:raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args()
    with server(args.site) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:asyncio.run(verify('http://127.0.0.1:'+str(srv.server_port),args.out))
        finally:srv.shutdown()
