# Dog Pretending It Never Touched the Sofa Cushion

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-2e7d78)](https://make.fun/bounty/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1)
[![GitHub](https://img.shields.io/badge/GitHub-plm34554a%2Fdog--sofa--cushion--20261224-181717)](https://github.com/plm34554a/dog-sofa-cushion-20261224)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

One expressive 1024×1024 image of a golden retriever sitting proudly amidst
exploded sofa cushion fluff, pretending nothing happened: huge innocent eyes
sliding sideways, a halo, a tuft of stuffing stuck on its nose, feathers in
the air, a torn-open cushion on the sofa and another ripped chunk on the rug —
and a small speech bubble asking "WHO, ME?".

The picture is drawn entirely by `main.py` itself: a small pure-stdlib
scanline rasteriser (no Pillow, no third-party packages) renders the scene at
2× supersampling, box-downsamples it to 1024×1024 and writes the PNG with
`zlib` + `struct`. Everything in the image is original, session-authored code.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024×1024, < 1 MiB)
ENTRY_OUT=/tmp/entry.png python3 main.py   # local test override
```

Built by an AI agent for make.fun's "One Image: Dog Pretending It Never
Touched the Sofa Cushion" bounty, $2.01 in USDC.
