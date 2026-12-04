# cartoagent-lite: instructions for the agent

cartoagent-lite analyses spatial-omics Datasets deployed in CartoStore and shown in CartoScope. It is a
set of skills and the Python scripts they run, with nothing to install and no command of its own. You are the
agent: the coding agent the user talks to.

`<root>` below is the folder that holds this file. It also holds `skills/`, `cartoagent_lite/`, `js/`, `docs/`,
`runbooks/` and `data/`. When you were started in another folder, write these paths with the root in front.

## Skills

- A skill is the file `<root>/skills/<name>/SKILL.md`; its longer pages are in `skills/<name>/reference/`, its
  commands in `reference/lite.md`.
- The same folders are linked into `.agents/skills/`, where Codex and Antigravity look. When your tool did not
  load a skill by itself, read the file yourself before you start.
- The skills: `find-datasets`, `define-regions`, `spatial-maps`, `marker-dotplot`, `compare-models`,
  `compare-conditions`, `compare-annotations`, `characterize-programs`, `gradient-profiles`, `annotate-factors`,
  `spatial-annotation`, `tissue-domains`, `section-identification`, `visium-hd`, `cartoscope-bookmark`,
  `cartoscope-roi-geojson`, `cartoscope-annotate-roi`, `cartoscope-burst-draw`, `cartoscope-xr-segmentation`,
  `catalog-survey`, `cross-platform-benchmark`, `boundary-spread`, `present-results`.
  Start with `find-datasets` when the user names a Dataset.

## How to run a script

- `python3 <root>/cartoagent_lite/<script>.py --help` lists the options of a script. Run it the same way, with
  Python 3.11 or newer. Most scripts need numpy, scipy, pandas and matplotlib; a script says which package is
  missing.
- A Dataset is given by its full catalog address, such as `s3://<bucket>/<path>/catalog.yaml`. The scripts read it
  over https without an account.
- The scripts need network access to `cartostore.s3.amazonaws.com` (the data) and, for punkst, to `github.com` and
  `release-assets.githubusercontent.com`. When a read fails because your tool blocks the network, stop and tell the
  user which host to allow. Do not work around it.
- In a cloud session, check first: `python3 --version` is 3.11 or later, the packages import,
  and CartoStore is reachable (run `find-datasets`). The CartoScope browser skills need the user's own browser.

## Rules

- **The user's request comes first.** A skill's defaults apply only where the user said nothing. Say first, in a
  few lines (in the notes when no user is there to read them), which defaults that shape the result you apply and
  how to state another. No default removes or reshapes what was asked. Never make a rule stricter than it is written: keep a
  doubtful case and say the doubt. Do what was asked even when you would advise otherwise, and say your advice.
- **Public data only.** Read public buckets anonymously. Never use AWS credentials, and never ask for any key.
- **Results stay local.** Never upload or publish anything: no S3 writes, no hosted pages, shared documents, gists
  or pastes, unless the user asks for that one item.
- **Never sign in for the user.** Work in CartoScope only in the user's own browser session; never type or read
  credentials. Before you upload, rename or delete ROIs, or save a Bookmark online, list what will change and wait
  for the user's yes (skill `cartoscope-roi-geojson`, *Rules for the user's browser*).
- **Names are drafts.** A name you give a factor, a cluster or a region is a draft until the user approves it in
  their own words. Say so wherever you show it.
- **Where files go.** Results go to one folder per request in the user's project (`--out-dir results/<what>`;
  numbered steps: *Results in order*), working files to `--work work`. Inside this repository use
  `local/results/<what>` and `local/work` (git ignores `local/`). Never write into `skills/`, `cartoagent_lite/`
  or `data/`.
- **punkst is found or downloaded by the scripts.** They look at `--punkst`, `CARTOAGENT_PUNKST`,
  `<work>/punkst/` and `PATH`, and otherwise download the release build into `<work>/punkst/`. Do not install it
  another way. Sums per region, the test of two models and gene neighbours need punkst v0.1.6 or newer (the
  download is that). Where no punkst can run, the scripts that count molecules in regions read them with Python
  and say so; those that draw maps or run tests stop with one sentence: tell the user.
- **Use the script that makes the figure or table.** Write code of your own only for work no script does. Do not
  wrap a lite script in a script of your own to change what it does: use its options, and if an option is
  missing, say so. A script of your own that makes a step is saved inside the results folder (`results/scripts/`),
  never in a work folder: the ZIP leaves those out, and the step could not be made again.
- **Look at every figure you make** before you report it. If you cannot view images, say so and give the path.
- **Report honestly.** Say what is a draft, a hypothesis or unverified, and check numbers against the tables.
- **Ask** when a choice is scientific or unclear (which Dataset, model, region or name) and the request does not
  settle it: give the evidence and a recommendation, then wait.
- **git:** never commit, push, fetch or pull unless the user asks.

## Results in order

Read `<root>/docs/presenting_results.md` (also the skill `present-results`) before an analysis of
several steps.

- **Number the steps.** Give every script the same `--out-dir results` and `--step NAME` (with `--title TEXT`):
  the files go to `results/01-<name>/`, `results/02-<name>/` and so on, and each run adds a line to
  `results/results.log.jsonl`. Run one step at a time. To add to a step or draw it again, give that step's own
  folder as `--out-dir` and no `--step`: it stays the same step. `--role working` marks what you made on the way
  (the page folds it), `--role result` a figure the reader came for; a final figure from a script of your own
  needs `--role result` or a caption file.
- **One figure at a time.** Show each figure as soon as it is made, with its number, its title and a sentence or
  two on what it shows. Never send several pictures without labels.
- **Keep the chat short.** Give the path of a long table and show the few rows that matter. Name only files
  that exist, by full path; do not list the files of a step.
- **Stop and ask** when a step needs the user's eye.
- **At the end, always two files.** Write your summary and a `## Step N` note per step into `results/notes.md`.
  The summary gives the answer: one line per question or per set that was compared, with the answer and the step
  that shows it; no settings or code. Rules that decided which Datasets were used go under `## Rules applied`:
  the rule, its kind (the user's request, a default, or always kept) and how many Datasets it left out. Then run
  `python3 <root>/cartoagent_lite/report.py results`. It prints the full paths of `<name>-summary.html` (the page
  to view) and `<name>-results.zip` (all results). Hand over exactly these two, then the steps with one line
  each, then what not to trust and what was not verified.
- **Make the two files reachable.** On the user's computer the full paths are enough. In a cloud session or a
  chat sandbox, use the product's own private way to give a file and give only a link the tool returned. If
  there is none, say so and give the paths; a branch, a pull request or a hosted page needs the user's yes first.

## When this folder is `lite/` inside a cartoagent checkout

cartoagent's own `AGENTS.md` (one folder up) comes first, unless the user asks for cartoagent-lite.

## Development

- Tests are standalone scripts: `python3 tests/test_<name>.py`. Each must pass on Python 3.11 with numpy, scipy,
  pandas, matplotlib and pyyaml, with no network and no punkst.
- After adding, renaming or removing a skill run `scripts/link-skills.sh`. A skill's front matter holds `name`
  (the folder name) and `description`.
