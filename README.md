# Cairn website

This branch holds the website of [Cairn](https://github.com/krokoko/cairn) and nothing else. GitHub Pages serves it from the root of this branch, at <https://krokoko.github.io/cairn/> (Settings > Pages > Deploy from a branch > `site`, folder `/`). The branch shares no history with `main`.

- `index.html`, `site.css`, `site.js`: the page. No build step and no dependency. Every address in it is relative, and it loads nothing from another origin.
- `fonts/`: Fraunces and Geist Mono, under the SIL Open Font License. The licence texts are beside the files.
- `og.png`: the image shown when the address is shared. `icon-32.png` and `apple-touch-icon.png`: the icons.
- `tools/site-map/`: draws the map, the stones, Fig. 1 and Fig. 2, and pastes them into `index.html` between `<!-- gen:name -->` markers. Change the drawing there, run `node tools/site-map/paste.mjs`, and never edit between the markers. The two panoramas and Fig. 3 are drawn by hand in the page.
- `tools/check.py`: checks the page by itself (links, files, origins, the generated art) and against `main` (every command with a Copy button is a line of a code block in the README; the level names, the scores, the kinds of mistake and the file names are those of the plugins). Run `python3 tools/check.py` before you push. It reads `main` from `origin/main`, so fetch first.

Preview: run `python3 -m http.server 8000` in this folder and open <http://localhost:8000/>. Look at a phone width and at a desktop width, with reduced motion and with scripts off: nothing may be missing in either.

To publish, push this branch. GitHub Pages rebuilds within a few minutes.

To work on the page beside the code: `git worktree add ../cairn-site site`.
