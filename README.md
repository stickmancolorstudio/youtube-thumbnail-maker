# YouTube Thumbnail Maker

Bold, readable video thumbnails rendered entirely with code — no design app,
no AI image quota, no GPU. Give it a title, get a PNG.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Why

Thumbnails decide clicks, but opening a design tool for every video is slow —
and AI image generators burn quota on simple text layouts. This tool renders
the classic high-CTR layout directly: huge extra-bold words, one highlighted
keyword in an accent colour, an optional badge pill (`PART 3`, `NEW`), and a
gradient theme or your own background photo with a dark scrim so text always
stays readable.

## Quick start

```bash
pip install Pillow
python thumbnail_maker.py "10 SAAL *BERMUDA* MEIN AKELA" --badge "PART 3"
```

Words wrapped in `*asterisks*` are highlighted in the accent colour.
Output defaults to a slug of the title, e.g. `10-saal-bermuda-mein-akela.png`.

## Options

| Option | What it does |
| --- | --- |
| `--theme` | `midnight` (default), `sunset`, `forest`, `candy`, `mono`, `paper` |
| `--size` | `youtube` 1280×720 (default), `reel` 1080×1920 cover, `square` 1080×1080 |
| `--badge "PART 3"` | Small pill label in the top-left corner |
| `--bg photo.jpg` | Use your photo as background (cover-cropped + darkened) |
| `--align center` | Centre the title instead of left-aligning |
| `--font path.ttf` | Use your own bold font |
| `--out thumb.jpg` | Output file (`.png` or `.jpg`) |
| `--batch jobs.json` | Make many thumbnails from a JSON list |
| `--demo` | Generate 3 sample thumbnails |

## Examples

```bash
# Reel / Shorts cover
python thumbnail_maker.py "LIFT MEIN *13TH FLOOR*?" --theme sunset --size reel --badge NEW

# Over your own artwork or photo
python thumbnail_maker.py "BIG *SECRET* REVEALED" --bg artwork.png

# A whole series in one go
python thumbnail_maker.py --batch examples/batch.json --out-dir out/
```

Batch file format (`examples/batch.json`):

```json
[
  {"title": "10 SAAL *BERMUDA* MEIN AKELA", "badge": "PART 1", "theme": "midnight"},
  {"title": "10 SAAL *BERMUDA* MEIN AKELA", "badge": "PART 2", "theme": "sunset"}
]
```

## Tips for clicks

- 3–5 big words beat a full sentence — the tool warns you past 7 words.
- Highlight exactly one keyword; two highlights cancel each other out.
- Use the badge for series parts so returning viewers spot the next episode.
- Keep the same theme across a series so your channel grid looks like a set.

## Tests

```bash
python -m unittest discover tests
```

## Part of a free creator-tools set

Made by [Stickman Color Studio](https://github.com/stickmancolorstudio) —
free tools for coloring-book and video creators, including a KDP cover maker,
caption sticker maker and code-rendered cartoon video maker.

## License

MIT — see [LICENSE](LICENSE).
