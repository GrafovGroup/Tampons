"""Record safe, read-only interactions in a fresh motion-enabled context.
Invoked by visual.py --states. Form inputs are synthetic and never submitted.
"""
import hashlib


async def capture_states(page,ref,name,view,path):
    items=[]
    desktop=view=='desktop'
    home=path in ('/','/fr')
    fr=path.startswith('/fr')
    out=ref/'states'/view
    out.mkdir(parents=True,exist_ok=True)

    async def shot(key,title,wait=750,**extras):
        await page.wait_for_timeout(wait)
        data=await page.screenshot(path=out/(name+'--'+key+'.png'),caret='hide')
        items.append(dict(key=key,title=title,file='states/'+view+'/'+name+'--'+key+'.png',
                          screenshotSha256=hashlib.sha256(data).hexdigest(),
                          scrollY=await page.evaluate('scrollY'),**extras))

    async def center(el):
        await el.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
        await page.wait_for_timeout(100)

    if home:
        for n,label in enumerate(['Supplied.','Serviced.','Stocked.'],1):
            await page.wait_for_function("""word=>{
                const node=document.querySelector('[data-loader-word]');
                return node.textContent===word && +getComputedStyle(node).opacity>.85
            }""",arg=label)
            await shot('intro-'+str(n),'First visit · '+label,0)
    await page.locator('[data-loader]').wait_for(state='hidden',timeout=12000)
    if home:
        await shot('header','Header and opening view')
        if desktop:
            for btn in await page.locator('[data-menu-trigger]').all():
                await btn.hover()
                await page.wait_for_function("id=>document.getElementById(id).classList.contains('open')",
                                             arg=await btn.get_attribute('aria-controls'))
                assert await btn.get_attribute('aria-expanded')=='true'
                key=(await btn.get_attribute('aria-controls')).replace('nav-panel-','menu-')
                await shot(key,'Menu · '+(await btn.inner_text()).strip(),500)
            await page.mouse.move(15,400)
            await page.wait_for_timeout(550)
        else:
            await page.locator('.nav-burger').click()
            menu=page.locator('#mobile-nav')
            await menu.wait_for()
            panel=await menu.evaluate('el=>el.outerHTML')
            links=await menu.locator('a').evaluate_all("els=>els.map(e=>e.getAttribute('href'))")
            await shot('menu-open','Mobile menu · top',panel=panel,links=links)
            await menu.evaluate("e=>e.scrollTo({top:e.scrollHeight,behavior:'instant'})")
            await shot('menu-bottom','Mobile menu · bottom',menuScroll=await menu.evaluate('e=>e.scrollTop'))
            await menu.locator('button').first.click()
            await menu.wait_for(state='detached')
            await page.wait_for_timeout(350)

    form=page.locator('main form').first
    if await form.count():
        values={'washrooms':'18','sites':'2','email':'preview@example.invalid',
                'cityProvince':'Montréal, QC','name':'Exemple Démo' if fr else 'Example Demo',
                'notes':'Exemple hors ligne' if fr else 'Offline example',
                'message':'Exemple hors ligne' if fr else 'Offline example'}
        for field in await form.locator('input,textarea,select').all():
            k=await field.get_attribute('name')
            if k=='services':
                continue
            if k in ('facilityType','type'):
                await field.select_option(index=1)
            elif k in values:
                await field.fill(values[k])
            else:
                raise ValueError(k)
        boxes=form.locator('[type=checkbox]')
        if await boxes.count()>1:
            await boxes.nth(1).check()
        valid=await form.evaluate('e=>e.matches(":valid")')
        assert valid
        await center(form)
        if not home and not desktop and 'contact' not in path:
            await form.evaluate("el=>scrollTo({top:scrollY+el.getBoundingClientRect().top-80,behavior:'instant'})")
            await shot('form-filled-top','Form · sample input at top')
            await form.evaluate("el=>scrollTo({top:scrollY+el.getBoundingClientRect().bottom-innerHeight+24,behavior:'instant'})")
        await shot('form-filled','Form · sample input')
        email=form.locator('[type=email]')
        await email.fill('example')
        await center(email)
        assert await email.evaluate('e=>e.validity.typeMismatch')
        await shot('invalid-email','Form · invalid email focused',validity='typeMismatch')
        await email.fill(values['email'])
        await email.blur()

    scrub=page.locator('[data-scrub]').first
    if await scrub.count():
        if home and desktop:
            tile=page.locator('[data-tile]').first
            await center(tile)
            await tile.hover()
            await shot('tile-hover','Service tile · hover',1200)
            await page.mouse.move(10,180)
        dispenser=not home
        if dispenser:
            await page.wait_for_function("()=>document.querySelector('canvas').width>300 && typeof window.__tcaGlScroll==='function'")
        steps=await scrub.locator('[data-step]').all()
        assert len(steps)==4
        for idx,step in enumerate(steps):
            await page.evaluate("""i=>{
                const box=document.querySelector('[data-scrub]'),pin=box.querySelector('[data-sticky]');
                const base=scrollY+box.getBoundingClientRect().top;
                const top=pin ?
                   base-parseFloat(getComputedStyle(pin).top)+(box.offsetHeight-pin.offsetHeight)*(i+.35)/4 :
                   base-.3*innerHeight+(box.offsetHeight-.6*innerHeight)*(i+.5)/4;
                scrollTo({top,behavior:'instant'})
            }""",idx)
            await page.wait_for_function("i=>document.querySelectorAll('[data-step]')[i].style.opacity==='1'",arg=idx)
            key=('dispenser' if dispenser else 'process')+'-'+str(idx+1)
            label=('WebGL' if dispenser else 'Scroll')+' · '+(await step.inner_text()).split('\n')[0]
            await shot(key,label,1250,step=idx+1)

    questions=await page.locator('button[id^=faq-question-]').all()
    if questions:
        for i,q in enumerate(questions):
            if await q.get_attribute('aria-expanded')!='true':
                await center(q)
                await q.click()
                await page.wait_for_timeout(550)
            assert await q.get_attribute('aria-expanded')=='true'
            await center(q)
            await shot('answer-'+str(i+1),'FAQ · answer '+str(i+1),question=(await q.inner_text()).split('\n')[0])
        await questions[-1].click()
        await page.wait_for_timeout(450)
        assert await questions[-1].get_attribute('aria-expanded')=='false'
        await shot('answers-closed','FAQ · collapsed')

    if home:
        await page.evaluate("scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})")
        await shot('footer','Footer and final call to action',1100)
    assert items
    return items
