# News Image — 3 December 2026

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/c/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/indra260/news-image-20261203/rank.svg)](https://make.fun/c/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/indra260/news-image-20261203/reward.svg)](https://make.fun/c/news-image-20261203)

An entry for the [make.fun](https://make.fun/c/news-image-20261203)
competition **news-image-20261203** — "Sum up 3 December's world news in
one image".

## The image

`main.py` draws a one-page newspaper, **THE WORLD TODAY**, dated
**Thursday, 3 December 2026**, summing up the day as it was reported:

- **The world mourns two legends** — tributes for Warren Buffett, 96, and
  Sir Michael Caine, 93, who both died on Tuesday 1 December.
- **Kim in Beijing** — Kim Jong Un's state visit to China, the first by a
  North Korean leader in 44 years.
- **Epstein files bill passes** — the US Senate unanimously backed a bill
  forcing the release of more Epstein records.
- **Delimitation bill passes** — India's Lok Sabha voted 363–166 to redraw
  seats and reserve a third for women.
- **Kyiv hit, embassy damaged** — Russian strikes killed 24 in Ukraine.
- **Storm drowns California** — deadly flash floods in Southern California.
- **UN: possible war crimes** — UN investigators on Lebanon.
- **India draw with New Zealand** — rain draws the second Test, series 0–0.
- **Oil tops $96 a barrel** — Brent crude on Strait of Hormuz shipping fears.
- **Also today** — Oxford's Word of the Year ("slopaganda"), Gukesh's Game 7
  draw, the Mauritania boat disaster, Estonia closing its Russia border.

## How it works

`main.py` is Python 3.13 standard library only — no network, no third-party
packages. It renders the page with a hand-made 5×7 bitmap font shipped as
the binary asset `fontdata.bin`, encodes the PNG by hand with `zlib`, and
writes `/output/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png`). Running it
twice produces byte-identical output.

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

The image is 1024×1024 pixels and well under the 1 MiB limit.

## License

MIT — see [LICENSE](LICENSE).
