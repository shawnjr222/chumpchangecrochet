/* ================= data ================= */
/* Names, prices and descriptions come from data/depop-products.json, which scripts/depop_sync.py keeps in step with the
   Depop listings. build.py fills these two placeholders; edit the JSON, not this file. */
const PRODUCTS = /*__PRODUCTS__*/[];
/* Where each piece lives on Depop. Several site photos show the same design, so some share a listing.
   Anything without a confirmed listing falls back to the shop page. */
const DEPOP_SHOP = 'https://www.depop.com/chumpchangecrochet/';
const DEPOP = /*__DEPOP__*/{};
const depopUrl = id => DEPOP[id] || DEPOP_SHOP;
/* Prices are whole dollars, before the marketplace fee Depop adds for shoppers (scripts/depop_sync.py takes it off). A piece without a confirmed listing has no price. */
const money = n => n == null ? '' : '$' + n;
const ariaPrice = p => p.sold ? ', sold' : p.price == null ? '' : ', ' + money(p.price);
/* "sold": true in the JSON shows Sold in place of the price, and the quick view stops offering to buy. */
const priceLabel = p => p.sold ? 'Sold' : money(p.price);
const byId = id => PRODUCTS.find(p => p.id === id);

const heroImg = fillPhoto($('#heroPh'), GEN.hero, GEN.hero.widths.map(w => `assets/img/hero-1-${w}.webp ${w}w`).join(', '),
  { sizes: '(max-width:900px) 92vw, 560px', eager: true, alt: byId('starburst-no-1').name });

/* ================= grid ================= */
function cardHTML(p) {
  return `<article class="pcard" data-reveal data-open="${p.id}" tabindex="0" role="button" aria-label="View ${p.name}${ariaPrice(p)}">
    <div class="ph pimg" data-piece="${p.n}">
      <span class="quick" aria-hidden="true">View details</span>
    </div>
    <div class="pmeta"><h3>${p.name}</h3><span class="price">${priceLabel(p)}</span></div></article>`;
}
/* Latest listings rule. PRODUCTS is the shop's #crochet listings, newest first (the order the Depop shop page shows them).
   Six or more listings: show six. Fewer than six: show up to three. */
const SHOWN = PRODUCTS.slice(0, PRODUCTS.length >= 6 ? 6 : Math.min(PRODUCTS.length, 3));
const grid = $('#grid');
grid.innerHTML = SHOWN.map(cardHTML).join('');
$$('.pimg', grid).forEach(ph => {
  const n = +ph.dataset.piece, p = PRODUCTS.find(x => x.n === n);
  const img = fillPhoto(ph, GEN.lqip[n], srcset(n), { sizes: '(max-width:720px) 46vw, (max-width:1020px) 31vw, 290px', alt: p.name + ', crocheted wall art' });
  ph.insertBefore(img, ph.firstChild);   // keep the quick-add button above the photo
});

/* ================= overlays: focus trap, inert page, scroll lock ================= */
const page = $('#page'), scrim = $('#scrim');
let lastFocus = null, openLayer = null;
const lockPage = on => { page.toggleAttribute('inert', on); document.body.style.overflow = on ? 'hidden' : ''; };
function trap(e, root) {
  if (e.key !== 'Tab') return;
  const f = $$('button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])', root).filter(el => el.offsetParent !== null || el === document.activeElement);
  if (!f.length) return;
  const first = f[0], last = f[f.length - 1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
}
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (openLayer === 'qv') closeQV(); else if (openLayer === 'cm') closeCM(); else closeMenu(); }
  if (openLayer === 'qv') trap(e, $('#qv'));
  if (openLayer === 'cm') trap(e, $('#cm'));
});

/* ================= quick view: the sheet rises, the photo is already there ================= */
const qv = $('#qv');
let qvId = null;
function openQV(id) {
  const p = byId(id); if (!p) return;
  qvId = id; lastFocus = document.activeElement;
  const img = $('#qvImg'), ph = $('#qvPh');
  ph.style.backgroundImage = `url(${GEN.lqip[p.n].b64})`;
  img.classList.remove('loaded'); img.alt = p.name + ', crocheted wall art';
  img.sizes = '(max-width:1020px) 100vw, 470px'; img.srcset = srcset(p.n);
  img.onload = () => img.classList.add('loaded');
  if (img.complete && img.naturalWidth) img.classList.add('loaded');
  $('#qvName').textContent = p.name; $('#qvPrice').textContent = priceLabel(p) || 'See the price on Depop'; $('#qvBuyText').textContent = p.sold ? 'View on Depop' : 'Buy on Depop'; $('#qvDesc').textContent = p.desc; $('#qvDesc').hidden = !p.desc; $('#qvBuy').href = depopUrl(id);
  qv.classList.add('open'); qv.setAttribute('aria-hidden', 'false');
  scrim.classList.add('open'); lockPage(true); openLayer = 'qv';
  $('#qvClose').focus({ preventScroll: true });
  const card = $('#qvCard');
  card.getAnimations().forEach(a => a.cancel());   // drop the previous exit's held end state
  if (reduced()) card.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 160 });
  else {
    const mobile = matchMedia('(max-width:720px)').matches;
    card.animate([{ transform: mobile ? 'translateY(40px)' : 'translateY(20px)' }, { transform: 'none' }], { duration: SP.serious.d, easing: SP.serious.e, fill: 'backwards' });
    card.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FX.slow, easing: EASE.fx, fill: 'backwards' });
  }
}
function closeQV() {
  if (openLayer !== 'qv') return;
  const card = $('#qvCard');
  scrim.classList.remove('open');
  const finish = () => {
    qv.classList.remove('open'); qv.setAttribute('aria-hidden', 'true');
    card.getAnimations().forEach(a => a.cancel());
    if (openLayer === 'qv') { openLayer = null; lockPage(false); }
    if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
  };
  if (reduced()) return finish();
  card.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(12px)' }], { duration: FX.base, easing: EASE.exit, fill: 'forwards' });
  setTimeout(finish, FX.base);
}
$('#qvClose').addEventListener('click', closeQV);
qv.addEventListener('click', e => { if (e.target === qv) closeQV(); });

/* ================= custom pieces popup: same sheet motion, one control (Close) ================= */
const cm = $('#cm');
function openCM() {
  lastFocus = document.activeElement;
  cm.classList.add('open'); cm.setAttribute('aria-hidden', 'false');
  scrim.classList.add('open'); lockPage(true); openLayer = 'cm';
  const card = $('#cmCard'); $('#cmScroll').scrollTop = 0;
  steps.forEach((s, i) => setStep(s, i === 0));   // always start on step 1
  $('#cmClose').focus({ preventScroll: true });
  card.getAnimations().forEach(a => a.cancel());
  if (reduced()) card.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 160 });
  else {
    const mobile = matchMedia('(max-width:720px)').matches;
    card.animate([{ transform: mobile ? 'translateY(40px)' : 'translateY(20px)' }, { transform: 'none' }], { duration: SP.serious.d, easing: SP.serious.e, fill: 'backwards' });
    card.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FX.slow, easing: EASE.fx, fill: 'backwards' });
  }
}
function closeCM() {
  if (openLayer !== 'cm') return;
  const card = $('#cmCard');
  scrim.classList.remove('open');
  const finish = () => {
    cm.classList.remove('open'); cm.setAttribute('aria-hidden', 'true');
    card.getAnimations().forEach(a => a.cancel());
    if (openLayer === 'cm') { openLayer = null; lockPage(false); }
    if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
  };
  if (reduced()) return finish();
  card.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(12px)' }], { duration: FX.base, easing: EASE.exit, fill: 'forwards' });
  setTimeout(finish, FX.base);
}
/* steps: one open at a time; tapping the open one closes it */
const steps = $$('#cmSteps > li');
function setStep(li, open) { li.classList.toggle('open', open); $('.cm-head', li).setAttribute('aria-expanded', open ? 'true' : 'false'); }
steps.forEach(li => $('.cm-head', li).addEventListener('click', () => {
  const open = !li.classList.contains('open');
  steps.forEach(s => setStep(s, s === li ? open : false));
}));
$('#customOpen').addEventListener('click', openCM);
$('#cmClose').addEventListener('click', closeCM);
cm.addEventListener('click', e => { if (e.target === cm) closeCM(); });

/* open on click / keyboard; the only way to Depop is the "Buy on Depop" link inside the quick view */
scrim.addEventListener('click', () => { if (openLayer === 'qv') closeQV(); else if (openLayer === 'cm') closeCM(); });
document.addEventListener('click', e => {
  const open = e.target.closest('[data-open]');
  if (open) openQV(open.dataset.open);
});
grid.addEventListener('keydown', e => {
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-open]')) { e.preventDefault(); openQV(e.target.dataset.open); }
});

/* ================= store price tag: a gentle pendulum =================
   Swings on its own. On hover (or keyboard focus) it glides back to centre and rests. On leaving it carries on in
   the direction it was travelling, building back up slowly. Angle and speed are always continuous, so it never jumps. */
document.querySelectorAll('.store-tag').forEach(tag => {
  const SWING = 2, OMEGA = 2 * Math.PI / 6;   // degrees each way; one full swing every 6 s
  const SETTLE = 1.2, BUILD = .8;             // how fast it glides to centre, and how fast the swing builds back
  const RAMP = 1.4;                           // seconds to ease the brake on (and off), so the stop is never abrupt
  let angle = -SWING, speed = 0, dir = 1, held = false, brake = 0, last = 0;
  tag.style.transform = `rotate(${angle}deg)`;
  const hold = () => { held = true; };
  const release = () => {
    if (tag.matches(':hover') || tag.matches(':focus-within')) return;
    held = false;
    speed = dir * Math.max(Math.abs(speed), SWING * OMEGA * .15);   // a small push the same way it was going
  };
  tag.addEventListener('pointerenter', e => { if (e.pointerType !== 'touch') hold(); });
  tag.addEventListener('pointerleave', e => { if (e.pointerType !== 'touch') release(); });
  tag.addEventListener('focusin', e => { if (e.target.matches(':focus-visible')) hold(); });
  tag.addEventListener('focusout', () => setTimeout(release));
  requestAnimationFrame(function step(now) {
    const dt = Math.min((now - (last || now)) / 1000, 1 / 30);
    last = now;
    if (reduced()) { tag.style.transform = ''; return requestAnimationFrame(step); }
    // `brake` slides between free swinging (0) and settling at centre (1), so the forces change gradually, never at once.
    brake = Math.min(1, Math.max(0, brake + (held ? dt : -dt) / RAMP));
    const e = brake * brake * (3 - 2 * brake);                                 // ease in and out
    const energy = (angle * angle + (speed / OMEGA) ** 2) / (SWING * SWING);  // 1 = swinging at full size
    const pull = OMEGA * OMEGA + e * (SETTLE * SETTLE - OMEGA * OMEGA);
    const drag = e * 2 * SETTLE + (1 - e) * BUILD * (energy - 1);
    const accel = -pull * angle - drag * speed;
    speed += accel * dt;
    angle += speed * dt;
    if (Math.abs(speed) > .05) dir = Math.sign(speed);
    tag.style.transform = `rotate(${angle.toFixed(3)}deg)`;
    requestAnimationFrame(step);
  });
});

/* ================= intro ================= */
startIntro(heroIntro);
