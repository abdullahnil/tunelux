# Tunelux website

A single static page (`index.html`) in English and Turkish, with a light and dark theme. At the
top there is a working demo of the top bar pill: click WS, power and WG to see how it behaves.

`python3 site/build.py` builds it into `_site/`:

- **Version:** `{{VERSION}}` in the page is replaced with the current version from `tunelux/ortak.py`. When the page loads, it also asks GitHub for the latest release and updates the version, the package file names (.rpm, .deb, Arch) and the download links. So the site stays right after a release even without a rebuild.
- **Logo and screenshots:** copied from the app (`veri/io.github.abdullahnil.Tunelux.svg`, `docs/logo.png`) and from the README (`docs/screenshots/`), so there is only one copy of each to keep up to date.

## GitHub Pages

`.github/workflows/site.yml` builds and publishes the site. It runs when the site, the logo, the screenshots or the version changes. Every release changes the version on `main`, so releases are covered too. In the repository settings, **Pages → Source** must be **GitHub Actions**.

## Cloudflare Pages

In the Cloudflare dashboard, go to **Workers & Pages → Create → Pages → Connect to Git**, choose this repository, and use these settings:

| Setting | Value |
|---|---|
| Production branch | `main` |
| Build command | `python3 site/build.py` |
| Build output directory | `_site` |

Cloudflare then rebuilds the site on every push to `main`.
