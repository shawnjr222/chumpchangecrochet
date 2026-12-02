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
PRODUCTS_JS = json.dumps([{k: x[k] for k in ('id', 'n', 'name', 'price', 'desc')} for x in shop['products']], ensure_ascii=False, indent=1)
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

for out, p in PAGES.items():
    header = header_t
    for k, v in p['header'].items(): header = header.replace('{{%s}}' % k, v)
    html = open(p['src']).read()
    html = html.replace('{{IG_CARDS}}', IG_CARDS)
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
