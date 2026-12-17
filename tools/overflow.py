import asyncio,sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844})
        await ctx.route(lambda u: any(k in u for k in ['squarespace-cdn','vercel-storage','vimeo','google','gstatic']), lambda r: r.abort())
        for pth in sys.argv[1].split(','):
            pg=await ctx.new_page(); await pg.goto('http://127.0.0.1:8791'+pth); await pg.wait_for_timeout(300)
            r=await pg.evaluate("""()=>{const out=[];document.querySelectorAll('body *').forEach(e=>{const r=e.getBoundingClientRect(); if(r.right>392 && getComputedStyle(e).position!=='fixed'){const p=e.parentElement; if(!(p&&p.getBoundingClientRect().right>392)) out.push(e.tagName+' w='+Math.round(r.width)+' '+(e.getAttribute('style')||'').slice(0,140))}}); return out.slice(0,8)}""")
            print(pth, await pg.evaluate('document.documentElement.scrollWidth')); [print('   ',x) for x in r]
        await b.close()
asyncio.run(main())
