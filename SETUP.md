# Putting this live

## 1. Create the repo

The profile README only works from a repo named **exactly** your username.

- Go to <https://github.com/new>
- Repository name: **`prince-raveled`**
- **Public**
- Do **not** tick "Add a README" — this folder already has one

GitHub will show a "✨ You found a secret!" banner when the name matches. That's the one.

## 2. Push

From this folder:

```bash
git init -b main
git add .
git commit -m "anime profile"
git remote add origin https://github.com/prince-raveled/prince-raveled.git
git push -u origin main
```

Open <https://github.com/prince-raveled> — the scene should be there.

## 3. Let the Action write back

The workflow commits to the repo, so it needs write access:

**Settings → Actions → General → Workflow permissions → "Read and write permissions" → Save**

Then run it once by hand (**Actions** tab → pick the workflow → *Run workflow*):

| Workflow | What it does | How often |
| :-- | :-- | :-- |
| `refresh stats card, contribution meadow and snake` | Re-renders `assets/stats-*.svg` from the GitHub API, and `assets/meadow-*.svg` and `assets/snake-*.svg` from the public contribution calendar | every 6 hours (00:17, 06:17, 12:17, 18:17 UTC; GitHub may start it late), and on any push that changes `tools/` or the workflow |

It only commits when one of those six files actually changed. The commits use an address that
belongs to no GitHub account (`profile-refresh@noreply.invalid`), on purpose: an automated refresh
should neither count as a contribution (each one would change the meadow and trigger the next, a
fake green square every day) nor show up as a second contributor.

---

## Changing things

Regenerate every illustration:

```bash
pip install fonttools brotli
python tools/build_all.py
```

Fonts download to `tools/.fontcache/` on first run (gitignored). Then commit `assets/`.
The output is deterministic, so a rebuild with no source changes leaves `assets/` untouched.

`build_all.py` regenerates everything except the stats card, the meadow and the snake, which depend
on live data; the workflow refreshes those, or run `python tools/build_stats.py`,
`python tools/build_meadow.py` and `python tools/build_snake.py` yourself.

| File | What lives there |
| :-- | :-- |
| `tools/_core.py` | Colour palettes (`DAY` / `NIGHT`) and the font→path converter |
| `tools/build_scene.py` | The hero: a valley that runs through a whole day, sky, hills, tree, the figure |
| `tools/build_ui.py` | Section headers, proof strip, treeline divider, skill vines, terminal, quotes |
| `tools/build_cards.py` | Project cards, the research figure, the journey path |
| `tools/build_stats.py` | The stats card (talks to the GitHub API) |
| `tools/build_meadow.py` | The contribution meadow (reads the public contribution calendar) |
| `tools/build_snake.py` | The contribution snake (same calendar; the snake eats each active day) |
| `tools/build_all.py` | Runs the scene, UI and card builders in one go |

Common edits:

- **Your name / tagline** → `build_scene.py`, the `# ---- title card` block in `build_cycle`
- **Headline numbers** → `PROOF` in `build_ui.py`
- **Skills** → `VINES` in `build_ui.py`
- **The terminal session** → `LINES` in `build_ui.py`
- **Quotes** → `QUOTES` in `build_ui.py`
- **Projects** → `PROJECTS` in `build_cards.py` (and a `<picture>` block in `README.md` for a new one)
- **Journey** → `JOURNEY` in `build_cards.py`
- **Colours** → `DAY` and `NIGHT` in `_core.py`

Preview locally without pushing:

```bash
python -m http.server 8777
```

then open <http://localhost:8777/preview.html> (renders the real README) or
`preview-assets.html` (every asset, light and dark, in README order).

## A caching gotcha

GitHub proxies README images through its own cache. After you push new art, the profile can keep
showing the old version for a while. Force it by bumping a version query on the URLs in
`README.md` — `...scene-light.svg` → `...scene-light.svg?v=2`.

## Deliberate choices

- **No phone number in the README.** It is on the portfolio, but a GitHub profile is crawled far
  more aggressively than a personal site. It can go under CONNECT if that ever changes.
- **LinkedIn** points at `linkedin.com/in/prince-kumar-392b28353`, the same profile the portfolio
  links. Update both together if it moves to a vanity URL.
