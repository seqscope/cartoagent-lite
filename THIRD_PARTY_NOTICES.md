# Third-party notices

cartoagent-lite's own code is under the MIT licence in `LICENSE`. Some of that code was taken from other projects,
and cartoagent-lite runs punkst, a program that is not its own. Each keeps its licence. This file gives their
copyright notices and licences.

Which file came from where is listed in the file `development/PROVENANCE.tsv` of the user guide's repository:
https://github.com/seqscope/cartoagent-lite-docs/blob/main/development/PROVENANCE.tsv. Files taken from another
project also say so in a comment at their top.

## Code taken into cartoagent-lite

| Project | Copyright | Licence | What cartoagent-lite took from it |
|---|---|---|---|
| cartloader | Copyright (c) 2024 SeqScope | MIT | the scheme and prompt texts for naming every factor of a model at once (`cartoagent_lite/annotate_scheme.py`, ported line by line from cartloader's `annotate_factors_with_llm.py` and `generate_candidate_labels_with_llm.py`) |
| earlier analysis code by Changhee Lee (not distributed) | Copyright (c) 2026 Changhee Lee | MIT | code such as the Benjamini-Hochberg correction in `cartoagent_lite/stat_tests.py` |
| cartoagent | Copyright (c) 2026 Hyun Min Kang | MIT | code moved from cartoagent into this package, which both packages now use |

cartloader's `LICENSE` file is the MIT licence below; its package settings (`pyproject.toml`, `setup.cfg`) name
Apache-2.0 instead.

Each of these projects gives its code under the MIT licence, with the copyright line in the table above:

```
MIT License

Copyright (c) 2024 Hyun Min Kang, Weiqiu Cheng, Yichen Si, and Michael Sweeney (cartloader)
Copyright (c) 2026 Changhee Lee          (earlier analysis code, not distributed)
Copyright (c) 2026 Hyun Min Kang         (cartoagent)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## punkst

| Tool | Where | Licence |
|---|---|---|
| punkst | https://github.com/Yichen-Si/punkst | Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0) |

punkst is not stored in this repository. On a Linux x86_64 machine without punkst, cartoagent-lite downloads a
punkst release build from https://github.com/Yichen-Si/punkst/releases when a step needs it
(`cartoagent_lite/punkst_run.py`); elsewhere you install punkst yourself. Its licence text is the `LICENSE` file
of the punkst repository: https://github.com/Yichen-Si/punkst/blob/main/LICENSE.

**punkst is for non-commercial use only.** Its licence, CC BY-NC 4.0, does not allow commercial use. The skills
that read molecules need punkst, so using them for a commercial purpose needs the punkst authors' permission.

## Python packages

The Python packages that some steps use (numpy, pandas, matplotlib and others, named in `pyproject.toml`) are
installed from PyPI under their own licences; no copy of them is kept in this repository.
