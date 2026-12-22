# The Cat Clearly Did Not Knock Over That Mug

[![make.fun bounty](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/Hagai17/cat-mug-innocent-dec22/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/Hagai17/cat-mug-innocent-dec22/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

One square picture of a house cat sitting calmly beside a freshly
knocked-over coffee mug, acting completely innocent.

A big orange tabby sits primly on the kitchen table wearing its most
convincing innocent face — enormous wide eyes locked on the viewer,
brows raised, a crooked halo slipping off one ear. The evidence,
however, is overwhelming: one paw is still raised toward the tipped
"#1 CAT" mug and dripping coffee, a glossy puddle spreads across the
table with a paw-print pressed into it, and the fish picture on the
wall hangs crooked. The cat has no comment.

## How it works

`main.py` draws the whole scene from scratch with the pure Python
standard library only — no PIL, no network, no randomness. Flat
vector-style shapes (scanline polygon fills, ellipses, capsules,
stroked arcs, a tiny 5x7 block-letter font for the mug) are
rasterised at 2x supersampling and box-downsampled for
anti-aliasing, then written as a PNG with `zlib`/`struct`. The output
is byte-for-byte deterministic across runs.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024x1024)
python3 main.py out.png    # or pass an explicit output path
ENTRY_OUT=out.png python3 main.py
```
