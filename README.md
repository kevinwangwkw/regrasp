# Regrasp

Regrasp finds where a robot's policy fails, records how to recover, and proves it helped. This repository holds the website.

Live at **https://kevinwangwkw.github.io/regrasp/**

## Pages

| Page | File |
| --- | --- |
| Home | `index.html` |
| Sample report | `report/index.html` |
| Why recovery | `why/index.html` |
| Page not found | `404.html` |

Plain HTML, CSS and JavaScript, with no build step. To run it locally:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000. Opening `index.html` straight from disk won't work, because browsers block JavaScript modules there. Pushing to `main` publishes the site.

## Editing

- **Contact address.** `CONTACT_EMAIL` in `js/config.js`. The brief form and the Contact link in the footer both use it.
- **Words.** They're all in the three HTML files.
- **Sample report data.** `js/sample.js` generates it for the map on the home page and for the whole report, so changing it there keeps them in step.
- **Colours and type.** The first 30 lines of `css/site.css`.
- **Web address.** When you move to another domain, replace `kevinwangwkw.github.io/regrasp` in the `<head>` of each page, and the font paths in `404.html`.

## Graphics

The robot arm, humanoid, person, glasses, hand grips and rooms are modelled in code with Blender's Python module, in `studio/`:

- `lib.py`, `arm.py`, `kit.py`, `figures.py`, `pose.py`: the models
- `rooms.py`, `variants.py`, `pov.py`, `kit.py`: the rendered pictures
- `drift.py`, `wordmark.py`: the essay diagram and the wordmark
- `export_arm.py`, `export_figures.py`: the small mesh files the browser loads
- `stills.cjs`: pictures taken from the running site, such as the link preview
- `export_images.py`: turns renders into WebP

The site doesn't need any of this to run.

## Third-party parts

- [three.js](https://threejs.org), MIT licence, bundled in `vendor/`
- [Stack Sans](https://github.com/DylanYoungKoto/Stack-Sans), SIL Open Font License, in `assets/fonts/`
