"""Keeps data/depop-products.json in step with the live Depop listings.

Depop blocks scripts (HTTP 403), so the pages are read in a real browser. depop-extract.js
runs on each listing page and returns its structured data; the browser step saves the
results as a JSON list and passes the file here:

    python3 scripts/depop_sync.py results.json          # compare and update the data file
    python3 scripts/depop_sync.py results.json --check  # compare only, change nothing

results.json: [{"url": ..., "ok": true, "price": "42.70", "availability": "https://schema.org/InStock",
                "description": "<raw listing text>"}, ...]

What it changes: price, description and name, when they differ from Depop. Prices are saved as whole dollars, with Depop's marketplace fee taken off.
What it never changes, only reports: a listing that is sold, removed or unreadable, or a price that moves by more than 50%.
Exit code: 0 nothing changed, 10 the data file changed (rebuild, commit, push), 2 bad input.
"""
import json
import re
import sys

DATA = 'data/depop-products.json'


def tidy(s: str) -> str:
    """Drop markdown stars and emoji, collapse runs of spaces."""
    s = s.replace('*', '')
    s = ''.join(c for c in s if ord(c) < 0x2000 or c in '\u2019\u2018\u201c\u201d\u2013\u2014')
    return re.sub(r'[ \t]+', ' ', s).strip()


def base_price(shown: float):
    """Depop shows shoppers the price plus a marketplace fee of about 5% + $0.70. Returns the whole-dollar price
    before the fee, or None if the fee doesn't fit (it may have changed)."""
    base = round((shown - 0.70) / 1.05)
    return base if abs(base * 1.05 + 0.70 - shown) < 0.02 else None


def clean_desc(raw: str):
    """Depop's description is: title line, then the body, then hashtags. Returns (title, body)."""
    lines = [tidy(l) for l in raw.replace('\r', '').split('\n')]
    lines = [l for l in lines if l]
    if not lines:
        return '', ''
    title, rest = lines[0], lines[1:]
    rest = [l for l in rest if not all(t.startswith('#') for t in l.split())]
    return title, '\n'.join(rest)


def norm_name(s: str) -> str:
    s = re.sub(r'\s+', ' ', s.strip().lower())
    return s[7:] if s.startswith('framed ') else s


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    if not args:
        print(__doc__)
        return 2
    results = {r['url']: r for r in json.load(open(args[0]))}
    data = json.load(open(DATA))
    changed, notes = [], []
    for p in data['products']:
        r = results.get(p['url'])
        if not r or not r.get('ok'):
            notes.append(f"{p['id']}: could not read the Depop listing (removed or blocked); left as is")
            continue
        in_stock = 'InStock' in (r.get('availability') or '')
        if in_stock and p.get('sold'):
            notes.append(f"{p['id']}: back in stock on Depop but marked sold on the site; left as is, your call")
        if not in_stock and not p.get('sold'):
            notes.append(f"{p['id']}: no longer in stock on Depop ({r.get('availability')}); left on the site, your call")
        title, body = clean_desc(r.get('description') or '')
        shown = float(r['price']) if r.get('price') else None
        price = base_price(shown) if shown is not None else None
        if shown is not None and price is None:
            notes.append(f"{p['id']}: Depop shows ${shown:.2f}, which is not a whole-dollar price plus the usual fee; left as is, your call")
        if price is not None and price != p['price'] and (price <= 0 or abs(price - p['price']) / p['price'] > 0.5):
            notes.append(f"{p['id']}: price ${p['price']:.2f} -> ${price:.2f} looks like a misread (over 50% change); left as is, check Depop")
        elif price is not None and price != p['price']:
            changed.append(f"{p['id']} price ${p['price']:.2f} -> ${price:.2f}")
            p['price'] = price
        if body != p['desc']:
            changed.append(f"{p['id']} description changed")
            p['desc'] = body
        if title and norm_name(title) != norm_name(p['name']):
            new = title[0].upper() + title[1:]
            changed.append(f"{p['id']} name '{p['name']}' -> '{new}'")
            p['name'] = new
    for line in changed:
        print('CHANGED', line)
    for line in notes:
        print('NOTE', line)
    if not changed:
        print('Everything matches Depop.')
        return 0
    if check:
        return 10
    with open(DATA, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')
    return 10


if __name__ == '__main__':
    sys.exit(main())
