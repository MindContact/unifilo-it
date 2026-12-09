# unifilo.it

The presentation site of Unifilo, a text-driven CAD for electrical panels: you describe the panel
as text and get the single-line diagram, the front view, the bill of materials with costs, the
circuit table, labels and a PDF with your title block. One static page, in Italian (`/`) and English (`/en/`), published with GitHub Pages.

The app itself lives elsewhere; this repository holds only the site.

## Status

Ready to publish. The copy is a proposal still to be reviewed.

## Build and check

Requirements: Python 3 (standard library only).

```bash
python3 build.py       # page.html + texts.json → site/index.html, site/en/index.html
scripts/test.sh        # gate: fails if site/ was stale or a page holds an email address
scripts/test.sh -u     # same, accepting the regenerated pages
python3 -m http.server -d site 4311   # preview at http://localhost:4311
```

Edit `page.html` (layout) or `texts.json` (copy, it/en) and rebuild. The pictures of the "what you get" list in `site/assets/`
(`schema-*.svg`, `front-*.svg`, `shot-*.png`) are real output of the app for the sample text in
`texts.json` (`code`), with example firm data and example articles: `scripts/shots.py` asks a
running Unifilo API for them, signed in as a development account, and takes the pictures with a
headless Chrome (`scripts/shots.py -h`). Run it again when the sample text or the app's documents
change. Their order is `OUTPUT_IMAGES` in `build.py`, the same as `outputs` in `texts.json`. `site/index.html` and
`site/en/index.html` are generated and committed: never edit them by hand. The rest of `site/`
(`assets/`, `favicon.svg`) is edited directly.

## Configuration

| Where | Name | What |
|---|---|---|
| Repository variable | `APP_URL` | Public address of the app (`https://…`). The workflow writes it into `site/assets/site.js` at publish time; in the repository it stays empty. While the variable is not set, the "open the editor" buttons open a "coming soon" notice instead of the app |
| Repository variable | `API_URL` | Public address of the app's API (`https://…/api`). The launch offer is read from its `/promo` and shown only while the app says the offer is on, one card at a time: the founders with the seats left, then, once the seats are all taken, "bring a colleague". Every figure is the app's. Not set: no offer on the page. On `localhost` the page asks the app's dev API on port 4312 |

The contact form is the [mindcontact-forms](https://forms.mindcontact.net) widget. It takes the
site from the page's host name: that host must be listed in the `SITES` of the forms service,
otherwise sends are refused (as they are on `localhost`). No email address appears on any page, and
nothing is loaded from third parties but that widget: the typeface (IBM Plex, SIL Open Font
License) is served from `site/assets/fonts/`, and there are no analytics or cookies.

## Publication

`.github/workflows/pages.yml` runs the gate and publishes `site/` at every push to `main` that
touches the pages or their sources. To set up, once:

1. Settings → Pages: source "GitHub Actions", custom domain `unifilo.it`.
2. Settings → Variables: `APP_URL`, when the app opens to the public (then run the workflow again).
3. DNS of `unifilo.it`: the records GitHub Pages asks for an apex domain, without proxy.
4. Add `unifilo.it` to the `SITES` of mindcontact-forms.

## Layout

| Path | Content |
|---|---|
| `page.html` | Layout of the page, with `{{placeholders}}` |
| `texts.json` | Copy, Italian and English. `claims` are the headlines: the first is in the page, the script rotates the others in |
| `build.py` | Builds the two pages; a missing text stops the build |
| `site/` | What is published: the generated pages, `assets/` (styles, script, the sample diagrams, the IBM Plex typeface in `fonts/` with its licence), `favicon.svg` |
| `scripts/test.sh` | Verification gate |
| `scripts/shots.py` | Remakes the pictures of the "what you get" list from a running app (needs Pillow and Chrome) |
| `.github/workflows/pages.yml` | Publication to GitHub Pages |
