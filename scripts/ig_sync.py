"""Keeps the Instagram carousel (data/instagram.json) on the six newest posts of the profile.

Instagram blocks scripts, so the profile grid is read in a real browser. ig-extract.js runs
on https://www.instagram.com/chumpchangecrochet/ and returns the grid; the browser step saves
that list as JSON and passes the file here:

    python3 scripts/ig_sync.py grid.json           # compare, download new photos, update the data file
    python3 scripts/ig_sync.py grid.json --check   # compare only, download nothing

grid.json: [{"href": "/chumpchangecrochet/p/<code>/", "src": "<thumbnail url>", "alt": "Photo by ... on <Month D, YYYY>."}, ...]

The posts are ordered by their date, newest first (pinned posts can sit out of order in the grid).
A new post's thumbnail is fetched from the address the public profile page serves, centre-cropped
square and saved as 640 px WebP in assets/img/ig/<code>.webp. Photos of posts that have dropped
out of the six are deleted.
All or nothing: if the grid looks incomplete or any download fails, nothing changes.
Exit code: 0 already current, 10 data file changed (rebuild, commit, push), 2 bad input, 3 download failed.
"""
import datetime
import io
import json
import os
import re
import sys
import urllib.request

DATA = 'data/instagram.json'
SHOW = 6
MIN_POSTS = 8  # a normal read of the grid returns nine; fewer means the page did not load fully


def parse(entries):
    posts, seen = [], set()
    for e in entries:
        m = re.search(r'/(?:p|reel)/([^/]+)/', e.get('href', ''))
        d = re.search(r'on ([A-Z][a-z]+ \d{1,2}, \d{4})', e.get('alt', ''))
        if not (m and d and e.get('src')) or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        date = datetime.datetime.strptime(d.group(1), '%B %d, %Y').date().isoformat()
        path = re.search(r'(/[^?]*/(?:p|reel)/[^/]+/)', e['href']).group(1)
        posts.append({'code': m.group(1), 'path': path, 'date': date, 'src': e['src']})
    posts.sort(key=lambda p: p['date'], reverse=True)  # stable: ties keep the grid's order
    return posts


def fetch_square(url, dest):
    from PIL import Image
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15'})
    raw = urllib.request.urlopen(req, timeout=25).read(6_000_000)
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    s = min(im.size)
    left, top = (im.width - s) // 2, (im.height - s) // 2
    im.crop((left, top, left + s, top + s)).resize((640, 640), Image.LANCZOS).save(dest, 'WEBP', quality=74, method=6)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    if not args:
        print(__doc__)
        return 2
    posts = parse(json.load(open(args[0])))
    if len(posts) < MIN_POSTS:
        print(f'NOTE only {len(posts)} dated posts were read from the profile (need {MIN_POSTS}+); the page probably did not load fully, nothing changed')
        return 2
    want = posts[:SHOW]
    data = json.load(open(DATA))
    have = [p['path'] for p in data['posts']]
    if [p['path'] for p in want] == have:
        print('Instagram carousel is current.')
        return 0
    new = [p for p in want if p['path'] not in have]
    for p in want:
        print('CARD', p['date'], p['path'], '(new)' if p in new else '')
    if check:
        return 10
    os.makedirs('assets/img/ig', exist_ok=True)
    fetched = []
    try:
        for p in new:
            dest = f"assets/img/ig/{p['code']}.webp"
            fetch_square(p['src'], dest)
            fetched.append(dest)
            print('DOWNLOADED', dest, os.path.getsize(dest) // 1024, 'KB from', p['src'].split('?')[0])
    except Exception as e:  # noqa: BLE001
        for dest in fetched:
            os.remove(dest)
        print(f'NOTE could not download a new post photo ({type(e).__name__}: {e}); nothing changed')
        return 3
    keep = {f"assets/img/ig/{p['code']}.webp" for p in want}
    for p in data['posts']:
        if p['img'] not in keep and os.path.exists(p['img']):
            os.remove(p['img'])
            print('REMOVED', p['img'])
    data['posts'] = [{'path': p['path'], 'date': p['date'], 'img': f"assets/img/ig/{p['code']}.webp"} for p in want]
    with open(DATA, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    return 10


if __name__ == '__main__':
    sys.exit(main())
