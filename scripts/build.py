"""Assembles index.html and about/index.html (served at /about/) from pages/*.html and parts/*.
   python3 scripts/build.py   (after scripts/build_assets.py if photos changed)"""
import json, os
g = json.load(open('scripts/generated.json'))
css = open('parts/css.css').read()
spring = ['  @supports (transition-timing-function: linear(0, 1)){', '    :root{']
for k, v in g['springs'].items():
    spring.append(f"      --sp-{k}-e:{v['easing']}; --sp-{k}-d:{round(v['duration']*1000)}ms;")
spring += ['    }', '  }']
css = css.replace('/*__SPRING_VARS__*/', '\n'.join(spring))

common = open('parts/common.js').read().replace('/*__GEN__*/', json.dumps(g, separators=(',', ':')))
sprite, footer = open('parts/sprite.html').read(), open('parts/footer.html').read()
header_t = open('parts/header.html').read()

PAGES = {
  'index.html': dict(src='pages/home.html', js='parts/home.js',
    title='Chump Change Crochet',
    desc='One-of-one crocheted wall art, hooked by hand. Handmade in San Francisco.',
    preload='<link rel="preload" as="image" type="image/webp" href="assets/img/hero-1-640.webp" imagesrcset="assets/img/hero-1-640.webp 640w, assets/img/hero-1-1050.webp 1050w" imagesizes="(max-width:900px) 92vw, 560px" fetchpriority="high">\n',
    skip=('#shop', 'Skip to latest listings'),
    header=dict(HOME_HREF='#top', HOME_HREF_MENU='#shop', STORY_ACTIVE='', STORY_CURRENT='')),
  'about/index.html': dict(src='pages/story.html', js='parts/story.js',
    title='Chump Change Crochet | About',
    desc='Chump Change Crochet started in 2022 as a self-taught hobby. Every piece is crocheted and carefully blocked by hand in small batches.',
    preload='',
    skip=('#story', 'Skip to the story'),
    header=dict(HOME_HREF='/', HOME_HREF_MENU='/', STORY_ACTIVE=' active', STORY_CURRENT=' aria-current="page"')),
}
# Product data for the shop: one JSON file, kept in step with Depop by scripts/depop_sync.py.
shop = json.load(open('data/depop-products.json'))
PRODUCTS_JS = json.dumps([{k: x[k] for k in ('id', 'n', 'name', 'price', 'sold', 'desc') if k in x} for x in shop['products']], ensure_ascii=False, indent=1)
DEPOP_JS = json.dumps({**{x['id']: x['url'] for x in shop['products']}, **shop.get('aliases', {})}, indent=1)

# Instagram carousel: the six newest posts, from data/instagram.json (kept current by scripts/ig_sync.py).
import datetime
def ig_cards():
    out = []
    for x in json.load(open('data/instagram.json'))['posts']:
        d = datetime.date.fromisoformat(x['date'])
        label = f"{d.strftime('%b')} {d.day}, {d.year}"
        out.append(f'      <a class="ig-card" href="https://www.instagram.com{x["path"]}" target="_blank" rel="noopener noreferrer" aria-label="View the post from {label} on Instagram">\n'
                   f'        <div class="ph"><img class="loaded" src="{x["img"]}" alt="" width="640" height="640" loading="lazy" decoding="async"></div>\n'
                   f'      </a>')
    return '\n'.join(out)
IG_CARDS = ig_cards()

# In-store section: per store, two photos hang as frames from one rail, and the price tag hangs from the second frame.
# FRAMES: (left %, top % of the wall height, width %, aspect ratio) for each frame, so the wires can be drawn from the rail to it.
FRAMES = [(4, 12, 40, '3/4'), (52, 5, 44, '4/3')]
def store_blocks():
    from html import escape as e
    from urllib.parse import quote_plus
    arrow = '<span class="arrow-slide" aria-hidden="true"><span class="arrow-out"><svg class="ic"><use href="#i-out"/></svg></span><span class="arrow-in"><svg class="ic"><use href="#i-out"/></svg></span></span>'
    out = []
    for s in json.load(open('data/stores.json'))['stores']:
        place = ', '.join(x for x in (s['name'], s.get('address'), s.get('city')) if x)
        maps = 'https://www.google.com/maps/search/?api=1&query=' + quote_plus(place)
        site = ''
        if s.get('url'):
            site = f'<a class="tag-site-text" href="{e(s["url"])}" target="_blank" rel="noopener noreferrer">Visit their site {arrow}</a>'
        parts = ['<span class="rail" aria-hidden="true"></span>']
        for n, (p, (l, t, w, ar)) in enumerate(zip(s['photos'][:2], FRAMES), 1):
            for x in (l + w * .22, l + w * .78):
                parts.append(f'<i class="wire" aria-hidden="true" style="left:{x:.1f}%;height:{t}%"></i>')
            crop = ''
            if p.get('zoom') or p.get('pos'):
                pos = p.get('pos', '50% 50%')
                crop = f' style="object-position:{pos};transform-origin:{pos};transform:scale({p.get("zoom", 1)})"'
            parts.append(
                f'<div class="frame f{n}" style="left:{l}%;top:{t}%;width:{w}%;--ar:{ar}"><div class="ph">'
                f'<img class="loaded" src="{e(p["img"])}" alt="{e(p.get("alt", ""))}" width="900" height="1200" loading="lazy" decoding="async"{crop}></div></div>')
        tag = (f'<div class="store-tag"><span class="tag-string" aria-hidden="true"></span><div class="tag-body">'
               f'<span class="tag-hole" aria-hidden="true"></span><span class="caps tag-kicker">Hanging here</span>'
               f'<h3>{e(s["name"])}</h3><a class="tag-addr" href="{e(maps)}" target="_blank" rel="noopener noreferrer" aria-label="Directions to {e(place)} in Google Maps">{e(s.get("address", ""))}<br>{e(s.get("city", ""))}</a>'
               f'{site}'
               f'<span class="tag-bars" aria-hidden="true"></span></div></div>')
        out.append('      <article class="store" data-reveal>\n        <div class="store-wall">\n          ' + '\n          '.join(parts) + '\n          ' + tag + '\n        </div>\n      </article>')
    return '\n'.join(out)
STORE_BLOCKS = store_blocks()

for out, p in PAGES.items():
    header = header_t
    for k, v in p['header'].items(): header = header.replace('{{%s}}' % k, v)
    html = open(p['src']).read()
    html = html.replace('{{IG_CARDS}}', IG_CARDS).replace('{{STORE_BLOCKS}}', STORE_BLOCKS)
    for k, v in {'TITLE': p['title'], 'DESC': p['desc'], 'PRELOAD': p['preload'], 'CSS': css, 'HEADER': header, 'FOOTER': footer,
                 'SPRITE': sprite, 'COMMON_JS': common, 'PAGE_JS': open(p['js']).read().replace('/*__PRODUCTS__*/[]', PRODUCTS_JS).replace('/*__DEPOP__*/{}', DEPOP_JS),
                 'SKIP_HREF': p['skip'][0], 'SKIP_TEXT': p['skip'][1]}.items():
        html = html.replace('{{%s}}' % k, v)
    assert '{{' not in html.replace('{{', '', 0) or True
    left = [x for x in ('{{TITLE}}','{{CSS}}','{{HEADER}}','{{FOOTER}}','{{PAGE_JS}}','{{HOME_HREF}}') if x in html]
    assert not left, left
    if out.startswith('about/'):
        html = html.replace('assets/', '/assets/')   # page lives one folder down: use root-absolute asset paths
        os.makedirs('about', exist_ok=True)
    open(out, 'w').write(html)
    print(out, len(html) // 1024, 'KB')

# old address: keep story.html working by sending it to /about/
open('story.html', 'w').write('<!doctype html><meta charset="utf-8"><title>My Story</title><meta http-equiv="refresh" content="0;url=/about/"><link rel="canonical" href="/about/"><a href="/about/">My Story</a>\n')
