import asyncio,os,json,sys
from playwright.async_api import async_playwright
V='/home/claude/sa/vendor'
RES={"https://unpkg.com/react@18.3.1/umd/react.production.min.js":"/__vendor/react.production.min.js",
"https://unpkg.com/react-dom@18.3.1/umd/react-dom.production.min.js":"/__vendor/react-dom.production.min.js",
"https://unpkg.com/@babel/standalone@7.29.0/babel.min.js":"/__vendor/babel.min.js"}
PAGES=sys.argv[2].split(',')
PORT=sys.argv[3]
async def main(outdir):
    os.makedirs(outdir,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for lang in ['fr','en']:
            ctx=await b.new_context(viewport={'width':1440,'height':900})
            await ctx.add_init_script(f"try{{localStorage.setItem('sa-lang','{lang}')}}catch(e){{}}; window.__resources={json.dumps(RES)};")
            async def vend(route):
                await route.fulfill(path=os.path.join(V,route.request.url.split('/__vendor/')[1]),content_type='text/javascript')
            await ctx.route('**/__vendor/*',vend)
            await ctx.route(lambda u: any(k in u for k in ['fonts.g','squarespace-cdn','vercel-storage','vimeo','google.com']), lambda r: r.abort())
            for name in PAGES:
                pg=await ctx.new_page()
                await pg.goto(f'http://127.0.0.1:{PORT}/{name}.dc.html',wait_until='load')
                await pg.wait_for_function("!!document.querySelector('#dc-root .sc-host')",timeout=20000)
                await pg.wait_for_timeout(800)
                html=await pg.evaluate("document.documentElement.outerHTML")
                bad=await pg.evaluate("document.body.innerText.includes('{{')")
                open(f'{outdir}/{name}.{lang}.html','w').write('<!DOCTYPE html>\n'+html)
                print(name,lang,len(html),'unrendered:',bad)
                await pg.close()
            await ctx.close()
        await b.close()
asyncio.run(main(sys.argv[1]))
