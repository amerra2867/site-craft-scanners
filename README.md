# site-craft-scanners

Two small, dependency-free Python scanners for looking at a public website honestly.

They came out of an audit practice: before you tell a business something is wrong with its site,
you should be able to say exactly what you measured and let anyone re-check it. Both scripts do
that — one fetch per page, no crawling, no logins, no exploitation, no models.

## craft.py — is this site built, or assembled?

A 0–100 score from six dimensions, each one re-checkable with **view-source**:

| Dimension | Points | What is measured |
|---|---|---|
| Semantics | 20 | `lang`, exactly one `h1`, landmarks (`main`, `nav`), `article`/`section`, `figure`/`picture` |
| Images | 15 | Share of `<img>` with an `alt`; a decorative `alt=""` counts as correct |
| Metadata | 20 | Title length, description, canonical, Open Graph title + image, JSON-LD |
| Weight | 15 | HTML size, `<script>` count, inline CSS bytes (proxies for bloat, not speed) |
| Content | 20 | Visible words, paragraph count, link density |
| Machine | 10 | `robots.txt`, `sitemap.xml`, `llms.txt` reachable |

Grades: **85+ crafted**, **70–84 solid**, **55–69 template**, **<55 thin**.

```bash
python3 craft.py example.com github.com
```

Output is JSON per domain: `score`, `grade`, the six sub-scores, word count, HTML size, fetch date.

A grade is a measurement, not an insult: it says how much of the page was made for a reader, and it
comes with the sub-scores so you can disagree with exactly one of them.

## hygiene.py — what the public surface gives away

Passive checks only. It reads response headers, asks four DNS questions and fetches four
conventional paths. It does not port-scan, log in, or exploit anything, and if it finds a file
publicly readable it records that fact and never copies the contents.

- TLS validity and days to expiry
- `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`,
  `Referrer-Policy`, `Permissions-Policy`
- `/.git/HEAD`, `/.env`, `/wp-config.php.bak`, `/backup.zip` — **content type and magic bytes are
  verified before anything is reported**, because soft-404 pages answer `200` with HTML for every
  path and a naive scanner will call that a leak
- SPF and DMARC (including a DMARC record set to `p=none`, which reports but blocks nothing)
- administrative paths advertised in `robots.txt`

```bash
python3 hygiene.py example.com
```

## Why they are shaped like this

- **No dependencies.** Python 3 standard library and `dig`, nothing to install.
- **One fetch per page.** Politeness is a feature; these are meant to be run against a site whose
  owner asked for it, or a small public sample.
- **Everything dated.** A score is true on the day it was taken. Files change.
- **Verified or not said.** The only leak report this code will produce is one where the response
  body actually matched the file type it claims to be.

Docs: <https://amerra2867.github.io/site-craft-scanners/> (GitHub Pages, built by CI on every push)

## Hosted

A hosted version of the craft score is free, 30 checks a minute:

```
GET https://rowanhexen.com/api/craft?domain=example.com
```

Rubric and a browser checker: <https://rowanhexen.com/store/craft.html>

## Licence

MIT. Take them, change them, run them on your own sites.
