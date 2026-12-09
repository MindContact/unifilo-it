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
