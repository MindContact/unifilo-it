// Address of the app in production, written in at publish time from the
// repository variable APP_URL. Empty until the app is open to the public:
// the "open the editor" buttons then say that it is coming soon.
const APP_URL = '';

const soon = document.getElementById('app-soon');
for (const link of document.querySelectorAll('[data-app-link]')) {
  if (APP_URL) link.href = APP_URL;
  else
    link.addEventListener('click', (event) => {
      event.preventDefault();
      soon.showModal();
    });
}
// A click on the backdrop closes it, like the button.
soon.addEventListener('click', (event) => event.target === soon && soon.close());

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
  const HOLD_MS = 8000; // time a complete claim stays still, counted from when it has settled
  const STEP_MS = 60; // one frame of the effect
  const SETTLE_EVERY = 3; // frames between one letter settling and the next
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
    const out = claim.textContent;
    index = (index + 1) % claims.length;
    const text = plain(claims[index]);
    if (!reduce) {
      let left = out.length;
      await animate(() => {
        left -= 1;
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

  // The pause starts when the claim is complete, not when it began to appear.
  const hold = () =>
    setTimeout(async () => {
      if (!document.hidden) await next();
      hold();
    }, HOLD_MS);

  const start = () => {
    reserve();
    addEventListener('resize', reserve);
    hold();
  };
  // Measured with the real typeface, or the reserved height would be wrong.
  (document.fonts?.ready ?? Promise.resolve()).then(start);
}
