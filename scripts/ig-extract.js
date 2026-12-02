// Run on https://www.instagram.com/chumpchangecrochet/ in a real browser (Instagram blocks scripts).
// Reads the public post grid from the page as it stands: it does not log in, click anything or dismiss
// the sign-up prompt. Returns the list scripts/ig_sync.py compares against data/instagram.json.
(async () => {
  await new Promise(r => setTimeout(r, 4000)); // let the grid render
  return [...document.querySelectorAll('a[href*="/p/"], a[href*="/reel/"]')].map(a => {
    const i = a.querySelector('img');
    return { href: a.getAttribute('href'), src: i && i.src, alt: i && i.alt };
  }).filter(x => x.src).slice(0, 9); // the newest nine is plenty
})()
