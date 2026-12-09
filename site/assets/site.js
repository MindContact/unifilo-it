// Address of the app in production. Empty until it has one: the "open the
// editor" buttons then show only on localhost, where they point at the dev server.
const APP_URL = '';
const DEV_APP_URL = 'http://localhost:4310/';

const local = ['localhost', '127.0.0.1'].includes(location.hostname);
for (const link of document.querySelectorAll('[data-app-link]')) {
  const url = local ? DEV_APP_URL : APP_URL;
  if (url) link.href = url;
  else link.hidden = true;
}

const root = document.documentElement;
const toggle = document.getElementById('theme-toggle');
const label = () => (root.dataset.theme === 'dark' ? toggle.dataset.toLight : toggle.dataset.toDark);

toggle.title = label();
toggle.setAttribute('aria-label', label());
toggle.addEventListener('click', () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  try {
    localStorage.setItem('unifilo.theme', root.dataset.theme);
  } catch {
    // Storage blocked: the choice lasts for this visit only.
  }
  toggle.title = label();
  toggle.setAttribute('aria-label', label());
});

// The headline rotates the claims with a decode effect: every letter flickers
// through random glyphs, then settles from left to right. With
// prefers-reduced-motion the text simply changes.
const claim = document.getElementById('claim');
const claims = JSON.parse(claim?.dataset.claims ?? '[]');
if (claims.length > 1) {
  const HOLD_MS = 6000; // time a claim stays readable
  const STEP_MS = 45; // one frame of the effect
  const SETTLE_EVERY = 2; // frames between one letter settling and the next
  const GLYPHS = 'ABCDEFGHKLMNPQRSTUVXYZ0123456789<>/|[]#+=-';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const glyph = () => `<span class="g">${GLYPHS[Math.floor(Math.random() * GLYPHS.length)].replace('<', '&lt;')}</span>`;
  const blank = '<span class="g">&nbsp;</span>';
  const plain = (markup) => Object.assign(document.createElement('p'), { innerHTML: markup }).textContent;

  // The tallest claim sets the height: the text changes, the layout does not.
  const reserve = () => {
    const shown = claim.innerHTML;
    claim.style.minHeight = '';
    let tallest = 0;
    for (const markup of claims) {
      claim.innerHTML = markup;
      tallest = Math.max(tallest, claim.offsetHeight);
    }
    claim.innerHTML = shown;
    claim.style.minHeight = `${tallest}px`;
  };

  // settled letters are fixed, the next `flicker` ones show a glyph, the rest are blank.
  const frame = (text, settled, flicker) =>
    [...text]
      .map((ch, i) => (ch === ' ' ? ' ' : i < settled ? ch.replace('&', '&amp;').replace('<', '&lt;') : i < settled + flicker ? glyph() : blank))
      .join('');

  const animate = (step) =>
    new Promise((done) => {
      const timer = setInterval(() => step() && (clearInterval(timer), done()), STEP_MS);
    });

  let index = 0;
  const next = async () => {
    if (document.hidden) return;
    const out = claim.textContent;
    index = (index + 1) % claims.length;
    const text = plain(claims[index]);
    if (!reduce) {
      let left = out.length;
      await animate(() => {
        left -= 2;
        claim.innerHTML = frame(out, 0, Math.max(left, 0));
        return left <= 0;
      });
      let frames = 0;
      await animate(() => {
        frames += 1;
        const settled = Math.floor(frames / SETTLE_EVERY);
        claim.innerHTML = frame(text, settled, 6);
        return settled >= text.length;
      });
    }
    claim.innerHTML = claims[index];
  };

  const start = () => {
    reserve();
    addEventListener('resize', reserve);
    setInterval(next, HOLD_MS);
  };
  // Measured with the real typeface, or the reserved height would be wrong.
  (document.fonts?.ready ?? Promise.resolve()).then(start);
}
