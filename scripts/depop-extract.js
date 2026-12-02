// Run on a Depop listing page, in a real browser (Depop answers scripts with 403).
// Returns the fields scripts/depop_sync.py compares against data/depop-products.json.
(async () => {
  await new Promise(r => setTimeout(r, 2500)); // let the page's structured data settle
  const out = { url: location.href, ok: false };
  try {
    const tag = [...document.querySelectorAll('script[type="application/ld+json"]')]
      .map(s => { try { return JSON.parse(s.textContent) } catch { return null } })
      .find(d => d && d['@type'] === 'Product');
    if (tag) {
      out.ok = true;
      out.price = tag.offers && tag.offers.price;
      out.availability = tag.offers && tag.offers.availability;
      out.description = tag.description;
    }
  } catch (e) { out.error = String(e) }
  return out;
})()
