import asyncio,sys
from playwright.async_api import async_playwright
pages=sys.argv[2].split(','); outdir=sys.argv[1]; w=int(sys.argv[3]); h=int(sys.argv[4]); full=len(sys.argv)>5
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1)
        await ctx.route(lambda u: any(k in u for k in ['squarespace-cdn','vercel-storage','vimeo','google.com','gstatic','googleapis']), lambda r: r.abort())
        for pth in pages:
            pg=await ctx.new_page(); await pg.goto('http://127.0.0.1:8791'+pth,wait_until='load'); await pg.wait_for_timeout(400)
            sw=await pg.evaluate('document.documentElement.scrollWidth')
            fn=f"{outdir}/{w}{pth.replace('/','_') or '_'}.jpg"
            await pg.screenshot(path=fn,full_page=full,type='jpeg',quality=55)
            print(pth,'scrollWidth',sw,fn)
        await b.close()
asyncio.run(main())
