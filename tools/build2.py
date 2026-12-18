"""Build the static Studio Allard site from prerendered pages.
Usage: python3 build.py <rendered_dir> <site_assets_dir> <out_dir> [--with-editions]
"""
import os, re, sys, json, shutil
from bs4 import BeautifulSoup, NavigableString
import sys as _sys; _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import academy_pages

REND, ASSETS, OUT = sys.argv[1:4]
WITH_ED = '--with-editions' in sys.argv
DOMAIN = 'https://studioallard.com'

PAGES = {  # source name -> slug
    'index': '', 'academie': 'academie-allard', 'contact': 'contact',
    'conference': 'conference', 'workshop': 'workshop', 'lecon': 'lecon-de-photographie',
}
EDITIONS_SLUG = 'editions'

META = {
 'index': {
  'fr': ('Studio Allard — Pierre-Anthony Allard, photographe',
         "Studio Allard, le studio de Pierre-Anthony Allard, photographe du Studio Harcourt de 1984 à 2007 : workshops, cours particuliers et conférence-spectacle autour de la lumière du portrait."),
  'en': ('Studio Allard — Pierre-Anthony Allard, photographer',
         'Studio Allard, the studio of Pierre-Anthony Allard, Studio Harcourt photographer from 1984 to 2007: workshops, private lessons and a stage talk on portrait lighting.')},
 'academie': {
  'fr': ('Académie Allard — Workshops, cours et conférences photo | Studio Allard',
         'L’Académie Allard : workshops, cours particuliers et conférence-spectacle autour de la lumière et du portrait, par Pierre-Anthony Allard.'),
  'en': ('Académie Allard — Photography workshops, lessons and talks | Studio Allard',
         'Académie Allard: workshops, private lessons and a stage talk on light and portraiture, by Pierre-Anthony Allard.')},
 'photographie': {
  'fr': ('Photographie — Portraits et événementiel | Studio Allard',
         'Portraits en noir et blanc ou couleur, tirages Fine Art signés, et portraits en lumière cinéma pour vos événements, par Pierre-Anthony Allard.'),
  'en': ('Photography — Portraits and events | Studio Allard',
         'Black-and-white or colour portraits, signed fine art prints, and cinema-lit portraits for your events, by Pierre-Anthony Allard.')},
 'Éditions': {
  'fr': ('Éditions — Tirages d’art | Studio Allard', 'Tirages d’art de Pierre-Anthony Allard en éditions limitées, signés et numérotés.'),
  'en': ('Editions — Fine art prints | Studio Allard', 'Limited-edition fine art prints by Pierre-Anthony Allard, signed and numbered.')},
 'contact': {
  'fr': ('Contact — Pierre-Anthony Allard | Studio Allard',
         'Contactez Pierre-Anthony Allard pour un workshop, un cours particulier ou une conférence. Paris — Normandie.'),
  'en': ('Contact — Pierre-Anthony Allard | Studio Allard',
         'Contact Pierre-Anthony Allard for a workshop, a private lesson or a talk. Paris — Normandy.')},
 'conference': {
  'fr': ('Conférence-spectacle — La lumière du portrait | Studio Allard',
         'La conférence-spectacle de Pierre-Anthony Allard : les coulisses de la lumière du portrait, avec une prise de vue en direct.'),
  'en': ('Stage talk — The light of portraiture | Studio Allard',
         'Pierre-Anthony Allard’s stage talk: behind the scenes of portrait lighting, with a live photo shoot.')},
 'workshop': {
  'fr': ('Workshop & cours particuliers de photographie | Studio Allard',
         'Workshops et cours particuliers de photographie avec Pierre-Anthony Allard : lumière, portrait, rendu cinéma.'),
  'en': ('Photography workshops & private lessons | Studio Allard',
         'Photography workshops and private lessons with Pierre-Anthony Allard: light, portraiture, cinematic rendering.')},
 'lecon': {
  'fr': ('La Leçon de photographie — Conférence-spectacle | Studio Allard',
         'La Leçon de photographie, conférence-spectacle de Pierre-Anthony Allard, photographe du Studio Harcourt de 1984 à 2007. Portrait en live !'),
  'en': ('La Leçon de photographie — Stage talk | Studio Allard',
         'La Leçon de photographie, a stage talk by Pierre-Anthony Allard, Studio Harcourt photographer from 1984 to 2007. A portrait shot live!')},
}
OG_IMG = {'index': '/new-york-mrp6w59h-99eh.webp', 'photographie': '/portrait-5.webp',
          'lecon': '/assets/ldp/presentation.webp', 'contact': '/assets/img/portrait-paa.webp'}

SQ = 'https://images.squarespace-cdn.com/content/v1/54b7a017e4b04c160a23c773/'
IMG_MAP = [
    (re.compile(re.escape(SQ) + r'1528538760964-N0H2OXRQMVNVGFFX29EJ/[^"\'\s?]+(\?[^"\'\s]*)?'), '/assets/img/conference-paa.webp'),
    (re.compile(re.escape(SQ) + r'1562241089434-UZHG8KEC2GPG75FTQ0ZQ/[^"\'\s?]+(\?[^"\'\s]*)?'), '/assets/img/portrait-paa.webp'),
    (re.compile(re.escape(SQ) + r'1568814651834-7Y4NGJOK2DYLUTMNE8HZ/[^"\'\s?]+(\?[^"\'\s]*)?'), '/assets/img/event-studio.webp'),
]


def url_for(name, lang):
    slug = PAGES[name]
    base = '/en/' if lang == 'en' else '/'
    return base + slug if slug else base


def file_for(name, lang):
    slug = PAGES[name]
    parts = (['en'] if lang == 'en' else []) + ([slug] if slug else [])
    return os.path.join(OUT, *parts, 'index.html')


EXTRA_CSS = open(os.path.join(os.path.dirname(__file__), 'mobile.css')).read()
HEADER_JS = "(function(){var h=document.querySelector('header');if(!h)return;h.style.transition='background .3s, padding .3s';function f(){var on=window.scrollY>window.innerHeight*0.6;h.style.background=on?'rgba(20,18,16,.92)':'';h.classList.toggle('is-scrolled',on);}window.addEventListener('scroll',f,{passive:true});f();})();"
LIGHTBOX_JS = open(os.path.join(os.path.dirname(__file__), 'lightbox.js')).read()


def fix_src(v):
    for rx, rep in IMG_MAP:
        v = rx.sub(rep, v)
    if v.startswith('./'):
        v = '/' + v[2:]
    elif not re.match(r'^(https?:|/|data:|#|mailto:|tel:)', v):
        v = '/' + v
    return v


def build(name, lang):
    s = open(os.path.join(REND, f'{name}.{lang}.html')).read()
    soup = BeautifulSoup(s, 'lxml')
    for t in soup.find_all('script'):
        t.decompose()
    for t in soup.find_all('x-dc'):
        t.decompose()
    for t in soup.find_all('style'):
        if t.string and ('#dc-root' in t.string or t.string.strip()=='x-dc{display:none!important}'):
            t.decompose()
    for t in soup.find_all(attrs={'data-dc-tpl': True}):
        del t['data-dc-tpl']
    for t in soup.find_all('span', class_='sc-interp'):
        t.unwrap()
    # images
    for img in soup.find_all('img'):
        if img.get('src'):
            img['src'] = fix_src(img['src'])
        if not img.get('alt'):
            img['alt'] = ''
    for t in soup.find_all(style=True):
        if 'url(' in t['style']:
            t['style'] = re.sub(r'url\(["\']?([^"\')]+)["\']?\)', lambda m: 'url("%s")' % fix_src(m.group(1)), t['style'])
    # links
    for a in soup.find_all('a', href=True):
        h = a['href']
        m = re.match(r'^(.*?)\.dc\.html(#.*)?$', h)
        if m:
            target = m.group(1)
            if target == 'Tirages':
                a['href'] = ('/en/' if lang == 'en' else '/') + EDITIONS_SLUG
                continue
            if target not in PAGES:
                a.decompose()
                continue
            a['href'] = url_for(target, lang) + (m.group(2) or '')
    for a in soup.find_all('a', href=re.compile('saatchiart')):
        a.decompose()
    # Home: Édition tile not clickable + Coming soon overlay
    if False:  # Édition tile is a normal link again (the Éditions page itself says « Bientôt disponible »)
        for a in soup.find_all('a', class_='feat'):
            if a.get('href', '').endswith('/' + EDITIONS_SLUG):
                a.name = 'div'
                del a['href']
                a['class'] = ['feat', 'soon']
                a['aria-disabled'] = 'true'
                ov = soup.new_tag('span', attrs={'class': 'soon-badge'})
                ov.string = 'Bientôt disponible' if lang == 'fr' else 'Coming soon'
                a.append(ov)
    _hd = soup.find('header')
    if _hd is not None and 'position: sticky' in (_hd.get('style') or ''):
        # same behaviour as every other page: the menu stays at the top while scrolling
        _hd['style'] = _hd['style'].replace('position: sticky;', 'position: sticky; top: 0px;')
    if name in ('workshop', 'conference', 'lecon'):
        academy_pages.harmonise_nav(soup)
        if name == 'conference':
            academy_pages.conference(soup, lang)
        if name == 'workshop':
            academy_pages.workshop(soup)
    # Footer: prints not on sale yet
    for t in soup.find_all(string=re.compile('exclusivement sur Saatchi Art|exclusively on Saatchi Art')):
        t.replace_with(t.replace('Tirages en vente exclusivement sur Saatchi Art', 'Tirages bientôt disponibles sur Saatchi Art')
                        .replace('Prints for sale exclusively on Saatchi Art', 'Prints coming soon on Saatchi Art'))
    if name == 'index':
        soup.body['class'] = (soup.body.get('class') or []) + ['page-home']
    # Home hero: tagline first, then kicker, CTA on its own line on mobile
    if name == 'index':
        hero = soup.find('section')
        if hero:
            hero['class'] = (hero.get('class') or []) + ['hero']
            for d in hero.find_all('div', recursive=False):
                ps = d.find_all('p', recursive=False)
                if len(ps) == 2:
                    d['class'] = ['hero-text']; ps[0]['class'] = ['hero-kicker']; ps[1]['class'] = ['hero-tag']
                    t = ps[1].decode_contents()
                    if 'Pierre-Anthony Allard' in t:
                        ps[1].clear(); ps[1].append(BeautifulSoup(t.replace('Pierre-Anthony Allard', '<span style="white-space:nowrap">Pierre-Anthony Allard</span>'), 'html.parser'))
            cta = hero.find('a', recursive=False)
            if cta: cta['class'] = ['hero-cta']
    # iOS Safari resolves height:100% on sections inside the min-height flex wrapper; drop it
    for sec in soup.find_all('section', style=re.compile(r'(^|;)\s*height: 100%')):
        sec['style'] = re.sub(r'(^|;)\s*height: 100%;?', r'\1', sec['style'])
    # iOS Safari: aspect-ratio boxes whose children are all absolutely positioned collapse
    # inside grids. Replace the ratio with a padding spacer that every browser honours.
    for el in soup.find_all(style=re.compile(r'aspect-ratio')):
        m = re.search(r'aspect-ratio:\s*([0-9.]+)\s*/\s*([0-9.]+)\s*;?', el['style'])
        if not m or el.name == 'img':
            continue
        kids = [c for c in el.find_all(recursive=False)]
        if not kids or not all('position: absolute' in c.get('style', '') or 'position:absolute' in c.get('style', '') or 'soon-badge' in (c.get('class') or []) for c in kids):
            continue
        w, h = float(m.group(1)), float(m.group(2))
        el['style'] = el['style'].replace(m.group(0), '')
        sp = soup.new_tag('span', attrs={'class': 'ar', 'aria-hidden': 'true', 'style': 'display:block;padding-top:%.3f%%' % (h / w * 100)})
        el.insert(0, sp)
    # FR / EN switch: anchors with exact text FR / EN and no href
    other = 'en' if lang == 'fr' else 'fr'
    for a in soup.find_all('a'):
        txt = a.get_text(strip=True)
        if txt in ('FR', 'EN') and not a.get('href'):
            tl = txt.lower()
            a['href'] = url_for(name, tl)
            a['hreflang'] = tl
            a['lang'] = tl
            if tl == lang:
                a['aria-current'] = 'true'
    # Lightbox data on photographie
    if name == 'photographie':
        for fig in soup.find_all('figure'):
            img = fig.find('img')
            if img and img.get('src'):
                fig['data-full'] = img['src'].replace('?format=1000w', '?format=2500w')
                fig['tabindex'] = '0'
                fig['role'] = 'button'
                fig['aria-label'] = ('Agrandir la photo' if lang == 'fr' else 'Enlarge photo')
    # head
    head = soup.head
    soup.html['lang'] = lang
    title, desc = META[name][lang]
    for t in head.find_all(['title']):
        t.decompose()
    def add(tag, **attrs):
        el = soup.new_tag(tag, attrs=attrs)
        head.append(el)
        return el
    tt = soup.new_tag('title'); tt.string = title; head.insert(0, tt)
    add('meta', name='description', content=desc)
    add('link', rel='canonical', href=DOMAIN + url_for(name, lang))
    add('link', rel='alternate', hreflang='fr', href=DOMAIN + url_for(name, 'fr'))
    add('link', rel='alternate', hreflang='en', href=DOMAIN + url_for(name, 'en'))
    add('link', rel='alternate', hreflang='x-default', href=DOMAIN + url_for(name, 'fr'))
    add('meta', property='og:type', content='website')
    add('meta', property='og:site_name', content='Studio Allard')
    add('meta', property='og:title', content=title)
    add('meta', property='og:description', content=desc)
    add('meta', property='og:url', content=DOMAIN + url_for(name, lang))
    add('meta', property='og:locale', content='fr_FR' if lang == 'fr' else 'en_GB')
    add('meta', property='og:image', content=DOMAIN + OG_IMG.get(name, '/new-york-mrp6w59h-99eh.webp'))
    add('meta', **{'name': 'twitter:card', 'content': 'summary_large_image'})
    add('link', rel='icon', type='image/png', href='/favicon.png')
    add('link', rel='apple-touch-icon', href='/apple-touch-icon.png')
    st = soup.new_tag('style'); st.string = EXTRA_CSS; head.append(st)
    if name == 'index':
        ld = {
            '@context': 'https://schema.org', '@type': 'ProfessionalService',
            'name': 'Studio Allard', 'url': DOMAIN + '/',
            'image': DOMAIN + '/new-york-mrp6w59h-99eh.webp', 'logo': DOMAIN + '/assets/logo.webp',
            'description': META['index']['fr'][1],
            'email': 'pierre-anthony@studioallard.com', 'telephone': '+33613840023',
            'areaServed': ['Paris', 'Normandie', 'France'],
            'founder': {'@type': 'Person', 'name': 'Pierre-Anthony Allard', 'jobTitle': 'Photographe'},
            'sameAs': ['https://www.facebook.com/pierreanthonyallardphotographe/', 'https://instagram.com/pierreanthonyallard',
                       'https://vimeo.com/user64439293', 'https://www.linkedin.com/pub/pierre-anthony-allard/11/3b7/459',
                       'https://medium.com/@pierreanthonyallard'],
        }
        sc = soup.new_tag('script', type='application/ld+json'); sc.string = json.dumps(ld, ensure_ascii=False); head.append(sc)
    # visually hidden h1 when the design has none
    if not soup.find('h1'):
        h1 = soup.new_tag('h1', attrs={'class': 'sr-only'})
        h1.string = {'index': {'fr': 'Studio Allard — Pierre-Anthony Allard, photographe', 'en': 'Studio Allard — Pierre-Anthony Allard, photographer'},
                     'lecon': {'fr': 'La Leçon de photographie', 'en': 'La Leçon de photographie'}}.get(name, {}).get(lang, title)
        soup.body.insert(0, h1)
    if name == 'index':
        sc2 = soup.new_tag('script'); sc2.string = HEADER_JS; soup.body.append(sc2)
    if name == 'photographie':
        sc = soup.new_tag('script'); sc.string = LIGHTBOX_JS; soup.body.append(sc)
    html = '<!DOCTYPE html>\n' + str(soup).replace('<!DOCTYPE html>', '', 1).lstrip()
    for rx, rep in IMG_MAP:
        html = rx.sub(rep, html)
    for a_, b_ in (('Conférence-spectacle', 'Conférence'), ('conférence-spectacle', 'conférence'),
                   ('Lecture-performance', 'Lecture'), ('lecture-performance', 'lecture')):
        html = html.replace(a_, b_)
    p = file_for(name, lang)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write(html)
    return p


if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
# assets
for item in os.listdir(ASSETS):
    src = os.path.join(ASSETS, item)
    if item.endswith('.dc.html') or item == 'support.js':
        continue
    dst = os.path.join(OUT, item)
    (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, dst)
for name in PAGES:
    for lang in ('fr', 'en'):
        print(build(name, lang))

# sitemap
urls = []
for name in PAGES:
    for lang in ('fr', 'en'):
        alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{DOMAIN + url_for(name, l)}"/>' for l in ('fr', 'en'))
        urls.append(f'<url><loc>{DOMAIN + url_for(name, lang)}</loc>{alts}</url>')
open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    + '\n'.join(urls) + '\n</urlset>\n')
open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n')

# redirects from the old Squarespace URLs
red = """# Anciennes adresses Squarespace -> nouvelles pages (301 permanent)
/photographie             /              301
/en/photographie          /en/           301
/photographies            /editions      301
/photographies/*          /editions      301
/diptyques                /editions      301
/photo                    /              301
/home-studio              /              301
/nouveau-blog             /              301
/nouveau-blog/*           /              301
/formulaire-de-contact-1  /contact       301
/academie                 /academie-allard 301
/lecon                    /lecon-de-photographie 301
/tirages                  /editions      301
/cart                     /              301
/index.dc                 /              301
/index.dc.html            /              301
/academie.dc              /academie-allard 301
/academie.dc.html         /academie-allard 301
/tirages.dc               /editions      301
/Tirages.dc.html          /editions      301
/contact.dc               /contact       301
/contact.dc.html          /contact       301
/conference.dc            /conference    301
/conference.dc.html       /conference    301
/workshop.dc              /workshop      301
/workshop.dc.html         /workshop      301
/lecon.dc                 /lecon-de-photographie 301
/lecon.dc.html            /lecon-de-photographie 301
"""
open(os.path.join(OUT, '_redirects'), 'w').write(red)
open(os.path.join(OUT, 'netlify.toml'), 'w').write("""[build]
  publish = "."

[[headers]]
  for = "/*"
  [headers.values]
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"

[[headers]]
  for = "/*.webp"
  [headers.values]
    Cache-Control = "public, max-age=2592000"
""")

# Coming soon page for Éditions (built from the home page shell: header + footer)
SLIDE_JS = """(function(){var s=[].slice.call(document.querySelectorAll('.cs-slide'));if(s.length<2)return;
function load(i){var im=s[i];if(im&&im.dataset.src){im.src=im.dataset.src;delete im.dataset.src;}}
var i=0;load(1);
setInterval(function(){if(document.hidden)return;var n=(i+1)%s.length;if(!s[n].complete||!s[n].naturalWidth){load(n);return;}
var o=i;s[o].classList.remove('top');s[n].classList.add('on','top');setTimeout(function(){s[o].classList.remove('on');},1900);i=n;load((n+1)%s.length);},6000);})();"""

def coming_soon(lang):
    soup = BeautifulSoup(open(file_for('index', lang)).read(), 'lxml')
    body = soup.body
    header = body.find('header'); footer = body.find('footer')
    T = {'fr': ('Tirages d’art · En vente sur Saatchi Art', 'Éditions Allard',
                'Le tirage photographique d’art, signé et numéroté, à faire entrer dans votre collection.', 'Bientôt disponible'),
         'en': ('Fine art prints · Available on Saatchi Art', 'Éditions Allard',
                'The fine art photographic print, signed and numbered, to bring into your collection.', 'Coming soon')}[lang]
    hero = soup.new_tag('section', attrs={'class': 'cs-hero'})
    # slideshow: elephant first, then the prints; --pos = horizontal focus used on narrow screens
    SLIDES = [('/assets/editions/elephant.webp', '50%'), 
              ('/assets/slides/monaco.webp', '38%'),
              ('/assets/slides/concorde.webp', '50%'), ('/assets/slides/desert.webp', '19%'),
              ('/assets/slides/caddie.webp', '12%')]
    imgs = []
    for i, (src, pos) in enumerate(SLIDES):
        a = {'alt': '', 'class': 'cs-slide' + (' on' if i == 0 else ''), 'style': f'--pos:{pos}'}
        if i == 0:
            a['src'] = src; a['fetchpriority'] = 'high'
        else:
            a['data-src'] = src
        imgs.append(soup.new_tag('img', attrs=a))
    shade = soup.new_tag('div', attrs={'class': 'cs-shade'})
    box = soup.new_tag('div', attrs={'class': 'cs-box'})
    k = soup.new_tag('p', attrs={'class': 'cs-kicker'}); k.string = T[0]
    h1 = soup.new_tag('h1', attrs={'class': 'cs-title'}); h1.string = T[1]
    tg = soup.new_tag('p', attrs={'class': 'cs-tag'}); tg.string = T[2]
    sn = soup.new_tag('p', attrs={'class': 'cs-soon'}); sn.string = T[3]
    box.extend([k, h1, tg, sn])
    hero.extend(imgs + [shade, box])
    host = header.parent
    for ch in list(host.children):
        if ch is not header and ch is not footer:
            ch.extract() if hasattr(ch, 'extract') else None
    for t in body.find_all('h1', class_='sr-only'):
        t.decompose()
    header.insert_after(hero)
    title = ('Éditions Allard — Bientôt disponible | Studio Allard' if lang == 'fr' else 'Éditions Allard — Coming soon | Studio Allard')
    soup.title.string = title
    for m in soup.find_all('meta', property=re.compile('^og:')):
        m.decompose()
    for l in soup.find_all('link', rel=['canonical', 'alternate']):
        l.decompose()
    for t in soup.find_all('script', type='application/ld+json'):
        t.decompose()
    d = soup.find('meta', attrs={'name': 'description'})
    if d: d['content'] = 'Éditions Allard — tirages photographiques d’art de Pierre-Anthony Allard, bientôt disponibles.' if lang == 'fr' else 'Studio Allard editions — coming soon.'
    soup.head.append(soup.new_tag('meta', attrs={'name': 'robots', 'content': 'noindex'}))
    st = soup.new_tag('style'); st.string = """.cs-hero{position:relative;height:100vh;min-height:560px;overflow:hidden;background:#141210;display:flex;align-items:center;justify-content:center}
.cs-hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:brightness(.72);opacity:0;transition:opacity 1.8s ease;z-index:0}
.cs-hero img.on{opacity:1}
.cs-hero img.top{z-index:1}
@media (max-width:760px){.cs-hero img{object-position:var(--pos,50%) center}}
.cs-shade{position:absolute;inset:0;z-index:1;background:radial-gradient(ellipse 60% 45% at 50% 50%,rgba(10,8,7,.42),rgba(10,8,7,0) 100%),linear-gradient(180deg,rgba(10,8,7,.45),rgba(10,8,7,.15) 40%,rgba(10,8,7,.55))}
.cs-box{position:relative;z-index:2;color:#f4f2ee;text-align:center;padding:0 24px;max-width:900px;display:flex;flex-direction:column;align-items:center}\n.cs-kicker{font-size:12px;letter-spacing:.34em;text-transform:uppercase;margin:0 0 22px;opacity:.85}\n.cs-title{margin:0;font-family:'Cormorant Garamond',serif;font-weight:400;font-size:clamp(44px,7vw,104px);line-height:1.05}\n.cs-tag{font-family:'Cormorant Garamond',serif;font-style:italic;font-size:clamp(19px,2vw,28px);line-height:1.4;margin:22px 0 0;max-width:640px;opacity:.92}\n.cs-soon{margin:40px 0 0;font-size:11px;letter-spacing:.3em;text-transform:uppercase;padding:13px 26px;border:1px solid rgba(244,242,238,.75);background:rgba(10,8,7,.25)}"""
    soup.head.append(st)
    sc = soup.new_tag('script'); sc.string = SLIDE_JS; soup.body.append(sc)
    # language switch on this page
    for a in soup.find_all('a', hreflang=True):
        a['href'] = ('/en/' if a['hreflang'] == 'en' else '/') + EDITIONS_SLUG
    p = os.path.join(OUT, *(['en'] if lang == 'en' else []), EDITIONS_SLUG, 'index.html')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write('<!DOCTYPE html>\n' + str(soup).replace('<!DOCTYPE html>', '', 1).lstrip())
    print(p)
for lang in ('fr', 'en'):
    coming_soon(lang)
print('done')
