# cartoagent-lite

cartoagent-lite is a set of skills for coding agents (a plugin for Claude Code and for ChatGPT, in a web browser:
*Use on the web* below; for OpenAI Codex in a terminal: *Use with
Codex* below, and for Google Antigravity: *Use with Google Antigravity* below) for analysing spatial-omics Datasets deployed in
[CartoStore](https://github.com/seqscope/cartostore) and shown in
[CartoScope](https://main.cartoscope.app/summary/) (closed-source; public issue tracker at
[seqscope/cartoscope-issue-only](https://github.com/seqscope/cartoscope-issue-only)). It needs no install and no
command line of your own: each skill runs the scripts it needs. It works with the tools of the same family,
[cartloader](https://github.com/seqscope/cartloader), [punkst](https://github.com/Yichen-Si/punkst) (FICTURE 2), and it is the base that cartoagent, a separate installed
package, builds on.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/cartoagent_lite_system_dark.svg">
  <img alt="System map: FICTURE output flows through punkst and cartloader into a CartoScope deployment backed by CartoStore/S3. Below, a dashed divider separates the headless zone (https reads, punkst, cartoagent_lite/, scripts/) from the irreducible browser zone (freehand drawing, bookmarks, live-session state, persistence writes) served by js/ + skills/." src="docs/diagrams/cartoagent_lite_system.svg">
</picture>

## What it can do

The user's request comes first. A skill's defaults apply only where the request says nothing; before the work
starts, the agent says in a few lines which defaults it applies and how to state another. A default never
silently removes or changes what was asked for, and no rule is applied more strictly than it is written.

One line per skill (the skill folders are in `skills/`):

| Skill | What it does |
|---|---|
| `section-identification` | Finds the tissue sections on a slide or chip, rejoins torn pieces, numbers them, shows the result on a review figure, keeps the reviewer's grouping as a test, and maps ids to a section catalog. |
| `tissue-domains` | The tissue-domain map of one Sample. Quick route, anywhere: domains and classes from the hexagons of a published factor model (`partition.py`). Full route, on a server: the three-layer map from one config: peel-and-refit beds, thin-tier fine units and coarse families, each kept by the gene home check. |
| `spatial-annotation` | Runs the naming loop for tissue regions, the fine domains inside them and the factors behind both, round by round, with every name resting on cited genes and an anatomy reference. Shared with cartoagent, whose commands call the loop's checks (lights, marker overlap, gate verdicts, stop rule). |
| `cartoscope-roi-geojson` | Gets the ROIs of a live CartoScope session out as GeoJSON, puts ROI files in, renames or deletes ROIs, and holds the rules for working in the user's own browser (each batch confirmed once; an online Bookmark approved on its own, always Unlisted; never sign in for the user). Shared with cartoagent. |
| `cartoscope-annotate-roi` | Reads an ROI's factor composition and gene enrichment from a live CartoScope session (one ROI or a batch). |
| `find-datasets` | Finds a Dataset in CartoStore by words, tissue, platform, organism or disease, opens one by id, address or CartoScope link, and lists its Samples, its models with family, K and layers, and whether given genes are on the panel. Shared with cartoagent. |
| `define-regions` | Finds compact structures or hot spots where chosen factors dominate (immune infiltrates, follicles, glomeruli), writes them as CartoScope ROI files with a table and a review figure, and the settings of a Bookmark file to explore them. |
| `spatial-maps` | Draws a pixel map of the factors of one model, or of up to 4 genes, for an ROI or a box of a deployed Dataset, with the ROI outline, a scale bar and a legend; and stacks several layers in one picture (DAPI or H&E, factors, genes, cell boundaries, ROI outlines). Shared with cartoagent, which draws more kinds of map. Also one program in every Sample of a Multi-sample dataset (one window per Sample, one scale, one grid) and the whole section of a Sample at a coarse scale with boxes as locators (`sample_views.py`). |
| `marker-dotplot` | Draws the marker-gene dot plot of one model of a deployed Dataset (labels in rows, genes in columns), for the whole Sample from the small tables the Dataset publishes or inside ROIs from the molecules punkst reads, with its table and caption. |
| `compare-models` | Finds which factors of one model match those of another (models of one Dataset or of two), from the model tables the Datasets publish: every pair's similarity, the one-to-one pairs, a heatmap with its caption, and a colour table that gives the second model the first one's colours; for two models of one Dataset also where their factors lie on the same molecules; and a report on the published models for choosing K (near-empty factors first). Shared with cartoagent, which also judges a larger K on segmented cells. |
| `compare-conditions` | Says what regions are made of: the share of molecules each factor of one or several pixel models, or each cluster of segmented cells, has inside each ROI or box of a deployed Dataset, with the counts each share rests on, a bar figure and its caption. Tests which genes differ between two regions within each factor (punkst), with a volcano figure, and runs a quick screen of region A against region B. Says how much of each gene's change between two regions or groups of Samples the label composition explains (`explained.py`). Shared with cartoagent, which also compares Samples. |
| `compare-annotations` | Puts two layers of one Sample side by side on the same molecules of the same regions (a pixel model against the clusters of segmented cells, or two pixel models): the crosstab, the agreement of the two layers, how much lies in no cell, a heatmap per region with its caption; label groups (the labels of both layers merged into a few named groups), marker shares (where the molecules of marker genes go) and Sankey flows between two layers. Shared with cartoagent, which also has the test and the marker ceiling. |
| `characterize-programs` | Works out what one or a few labels of a model are, or which label carries a named biology: every label with its size and published marker genes, the labels that carry a gene, the factors that host a factor's signal (hexagons), and whether two labels sit next to each other region by region (soft and hard labels, disk and ring, calls for one label, a plain figure with its caption). Every name is a draft. Shared with cartoagent, which also keeps approved names. Also what lies within given distances of a factor's patches and how far apart the outlines of two factors are, measured by punkst on a whole Sample or a region (`shell_surface.py`). |
| `gradient-profiles` | Shows how labels (programs, cell clusters) and genes change along an axis drawn through the tissue: the shares per bin along the axis, where each label's mass sits, gene curves, zones along the axis as ROI files for tests between them, and candidate axes traced through the hexagons of chosen factors. A plain figure with its caption. Shared with cartoagent, which also has curved bands and the distance to structures. Also genes by the distance to many small structures of one region (islets, glomeruli, follicles), with distance bands, a trend test and the null of moved structures (`distance_profile.py`). Also labels by the distance from an edge, inside and outside (nuclei, a drawn region, places where chosen labels are dense), with named zones (`edge_profile.py`). |
| `annotate-factors` | Names every label of one model at once (factors, cell clusters, external labels): the evidence per label from the published tables, one prompt the agent answers (cartloader's joint scheme), checks of the answer, and a names table whose rows are drafts until the user approves them. Shared with cartoagent, which also has spatial evidence, vetting, an adversarial check and a review page. |
| `visium-hd` | What is different on a Visium HD / SpaceRanger Dataset: a row of the molecule file is one gene in one 2 µm bin; SpaceRanger's square bins and cells are layers placed on the records by position (for composition, crosstabs, Sankey flows and marker shares); maps at the bin size; the H&E under other layers; two decodes of one fit; coverage. Shared with cartoagent, which also draws jittered molecule maps, crops the H&E and writes square pseudo-cells. |
| `cartoscope-bookmark` | Keeps a CartoScope view as a Bookmark file: writes one from a settings file with no browser, checks one against the analysis, reads one back into ROI files and settings, and uploads or downloads it in CartoScope with no account. |
| `cartoscope-burst-draw` | Turns each polygon you draw in CartoScope into a named, numbered ROI, checks the positions with reference ROIs and corrects a drift afterwards. Shared with cartoagent. |
| `cartoscope-xr-segmentation` | Turns Xenium Ranger cell boundaries into CartoScope ROIs, keeping only cells inside a chosen ROI. |
| `catalog-survey` | Surveys the whole CartoStore catalog for tissues that have comparable Datasets on two or more technologies. Every rule is a setting of one file (`data/catalog_survey.yaml`): what is excluded, how organisms are grouped, which tissue names are merged, the stages (a Dataset whose name states none is taken as adult and marked "stage not stated"), the sections of one part of an organ, what makes two Datasets likely copies of one deposit, what makes two technologies, the minimum of two, the ranking, and the figure rule (which sets can give a comparison figure: by default three technologies that each have a normal sample, the same region, and one day for embryonic and fetal sets; a section of one part of the organ counts, and whole organs only is an option). The values of that file are defaults: an option or a settings file of the user's own states another. Each run writes the settings it used, the rules applied (each rule, where its value came from and how many Datasets it left out), for every Dataset whether it was included and why, and for every set whether it meets the figure rule and, if not, which part it fails. |
| `cross-platform-benchmark` | Shows the same regions of a tissue in every platform at one magnification with the same few genes, in one figure per set: a table of which candidate genes of each region every Dataset has, with advice on which genes and Datasets give a figure, a working overview to find the field, then one panel per Dataset (one field size in µm, one dot size per gene, a scale bar on each) as a grid figure with a coverage table, a caption file, a picture of where each field lies and a settings file. Drawn from the data, with no browser. What makes a comparison sound is always kept: the same genes on every panel (no gene swapped on one panel), one field size, one dot size and opacity per gene, a scale bar on every panel. The rest are defaults for when the user did not say (at least three technologies, at least two regions, at most five genes, normal samples, one stage, one figure per tissue), and a request changes any of them: two named technologies, one region, or conditions or days side by side are normal results. A section of one part of an organ is a panel when it holds the regions, every technology that qualifies is shown, and the script says when a panel is full, nearly empty or partly outside the tissue. |
| `boundary-spread` | Measures how far marker genes spread beyond the outline of their region in each platform: the density by the signed distance to the outline over the whole region, with the true area of every distance band, a summary per gene (density inside, background, share outside, edge width) and one figure with a line per Dataset (`boundary_spread.py`). Shared with cartoagent. |
| `present-results` | Keeps the results of an analysis of more than one step in order and hands them over: the user's request saved word for word (`request.md`), numbered steps (`--step`), one figure at a time with its number and title, long tables kept out of the chat, a stop when a step needs the user's eye, and at the end the agent's `notes.md`, written like the Results of a paper, built by `report.py` into `<name>-summary.html` (the question, the answer, the findings with their figures and tags, the limits and the next steps as prompts to copy), `<name>-record.html` beside it (every step, its files and commands, and the rules applied: each rule, whether it is the user's request, a default or a rule that is always kept, and how many Datasets it left out) and `<name>-results.zip`, all results. |

The spatial annotation loop: factor names label regions, an anatomy gate turns labels the section cannot hold into
`unknown`, region labels feed back into the factor names, and a stop rule decides when the catalogs are released.
cartoagent-lite builds the evidence packets, checks and bookkeeping; the naming is done by an agent or a person, and
web, literature or model knowledge reach the code only as a marker catalog file and a proposals file. The code makes no
network call and no LLM call. Procedure: `skills/spatial-annotation/SKILL.md` and `runbooks/annotation_loop.md`; file
formats: `docs/catalog_format.md`.

<img alt="Spatial annotation loop: fits and a label-free setup (QC, K_low, K_fine, lambda), with one feature list per fit (the full gene list for the region fit, technical genes excluded for the program fit) that is also the catalog universe for that model's items, lead to tissue regions and round-0 factor names from genes. Each round then proposes region labels from factor names, passes them through an anatomy gate against a per-section reference (fail: unknown, re-propose; persistent failures: revisit lambda / K), records the region catalog, reads each factor's home and abroad verdicts, renames factors citing distinguishing genes, combines or sub-factorizes programs, updates the factor catalog, and stops when stable or at the budget, releasing catalogs, the unresolved list and provenance. Sources (web, literature, LLM) feed the naming steps; annotview and CartoScope show the catalogs." src="docs/annotation_loop.svg">

## User guide

The user guide, for people who use cartoagent-lite through a coding agent, is at
https://seqscope.github.io/cartoagent-lite-docs/: setup with pictures, how to ask, worked examples, one page per
skill. It is kept in its own repository so that this one stays small. The same repository keeps, in its folder
`development/`, the records and scripts of the development of cartoagent-lite that nothing here reads (section
*Layout*).

## Use on the web

The main way to use cartoagent-lite is in a web browser, with the plugin added to your account once. What
follows is the account of the owner of the repository, of 2026-12-04; a point marked "not tried" is not part
of it. The *User guide* above has the steps with pictures.

- **Claude Code in the cloud** ([claude.ai/code](https://claude.ai/code)). On the page of your Claude account
  that lists Connectors and Skills, choose **Add** > **Add marketplace** > **Add from a repository**, type
  `seqscope/cartoagent-lite` and click **Sync**. The owner says that a ZIP of this repository can be uploaded
  as a plugin as well; the same menu has the entry **Upload plugin** (its steps were not seen). Then start a
  session with no repository added, in the environment named Default.
- **ChatGPT in Work mode.** Upload the plugin ZIP (see the point *The plugin ZIP* below) as a plugin, then type
  your request in Work mode.
- **Not in a plain chat.** cartoagent-lite does not work in a Claude chat without Claude Code, nor in ChatGPT
  in Chat mode, because of the default limits on the network access of a chat (every Dataset is read from
  `cartostore.s3.amazonaws.com`). Google Gemini and Antigravity in a web
  browser have no way to import a plugin yet.
- **Nothing to install.** With the plugin, no package had to be installed and no repository was added to the
  session.
- **To update** in Claude: **Add** > **Manage marketplaces** > **Check for updates**. The automatic sync works
  only when the GitHub App is connected. For a plugin uploaded as a ZIP, upload a new ZIP (not tried).
- **The results** are downloaded from the session: Claude Code lists the summary page and the ZIP under
  **Outputs** (the record page, which the summary page links to, belongs beside it); ChatGPT gives each with a download button, and sometimes fails to give a link that works
  (asking again for the files is one thing to try; not tried).
- A benchmark over the whole catalog (a survey of 457 Datasets and eight figures) took 1 hour and 35 minutes in
  Claude Code with Opus 5.5 at medium effort, and was much faster in ChatGPT.
- The menus, and what a member may do, differ between Personal, Team and Enterprise accounts. On a Team or
  Enterprise account an owner or administrator may first have to allow plugins or marketplaces.
- **The plugin ZIP.** Each release at <https://github.com/seqscope/cartoagent-lite/releases> has it under
  **Assets**, as `cartoagent-lite-<version>.zip` (about 2 MB). To make one yourself from a clone, commit first
  and then run `python3 scripts/make_plugin_zip.py ..`, which writes it into the folder above the clone.
  ChatGPT accepted a ZIP of this form on 2026-12-05. It refused the ZIP that GitHub makes (**Code** >
  **Download ZIP**, and the "Source code" archives of a release) and the one of `git archive`: its upload asks
  for a version in the manifest of Codex, which this repository leaves out on purpose, and the ZIP of the
  script holds no links and no tests. Not tried: this ZIP in **Upload plugin** of Claude. Not checked: the
  labels of the plugin screens of ChatGPT.
- **Which version a ZIP is.** The version names the commit the ZIP was made from: the version of
  `pyproject.toml`, a plus sign, `g` and the first seven characters of the commit, like `0.2.3+g1a2b3c4`. It
  stands in the name of the ZIP (with `-` for `+`), in the manifest inside it, and in the file `VERSION`
  inside it, which also gives the whole commit and its date. To see whether a ZIP is the latest, compare that
  commit with the newest one at <https://github.com/seqscope/cartoagent-lite/commits/main>. The script refuses
  to run while files have changes that are not committed; `--allow-uncommitted` makes a trial ZIP whose
  version ends with `.dirty`, and `--version 0.2.3` sets a version by hand. Not tried: whether the upload of
  ChatGPT accepts a version with a plus sign; if it refuses one, use `--version`.
- **Making a release.** Set the new version in `pyproject.toml` and `.antigravity-plugin/plugin.json` (a test
  checks that the two agree), commit, push, then tag that commit and push the tag:
  `git tag v0.2.3 && git push origin v0.2.3`. GitHub then makes the release and attaches the plugin ZIP
  (`.github/workflows/release.yml`). It stops when the tag is not `v` plus the version of `pyproject.toml`.
- To share or host the results of a large session, `report.py --compact` also writes `<name>-compact.zip`: the
  two pages, the notes, the tables and the preview of every figure (45 MB where the full ZIP of the
  benchmark is 255 MB).

## Install as a plugin

In a terminal, for Claude Code on your own computer. The repository is its own plugin marketplace
(`.claude-plugin/`), so the skills load in any project as `cartoagent-lite:<skill>`:

```bash
claude plugin marketplace add seqscope/cartoagent-lite
claude plugin install cartoagent-lite@cartoagent-lite
claude plugin update cartoagent-lite          # picks up new commits on main; restart or /reload-plugins
```

The marketplace is read from GitHub over https. To try a branch before it merges, add
`seqscope/cartoagent-lite#<branch>` instead.

- `plugin.json` sets no `version` on purpose: the installed version is the commit, and `plugin update` follows
  `main`. A pinned version string would keep every user on the cached copy until someone edited it.
- Install from GitHub, not from a working checkout: a local-path marketplace also copies the checkout's ignored
  files (`local/`, with hex tables of 0.1–0.5 GB, and `__pycache__`) into the plugin cache.
- The install copies the repository into the plugin cache. Each skill finds `cartoagent_lite/`, `js/`, `docs/` and
  `runbooks/` two folders above its own folder, so the commands work from any folder and in any coding agent.
  A skill folder under `.agents/skills/` is a link, and each skill says how to resolve it first
  (`(cd -P "<skill folder>/../.." && pwd)` prints the cartoagent-lite folder).
  Configure an installed copy with the environment variables below: files you add inside the cache are not kept
  across updates.

## Use with Codex

The same skills work in OpenAI Codex (the CLI, the IDE extension and Codex cloud). In ChatGPT in a web browser,
upload the plugin and use Work mode (*Use on the web* above). Codex reads three things of this
repository: `AGENTS.md` (the ground rules, read at the start of every session), the skills in `.agents/skills/` (one
link per skill folder in `skills/`), and, for an install as a plugin, `.codex-plugin/plugin.json` with
`.agents/plugins/marketplace.json`. Pick one of the four ways below; with two of them at once Codex lists every
skill twice.

**1. In a clone (the simplest).** Start Codex in the clone, or in any folder below it:

```bash
git clone https://github.com/seqscope/cartoagent-lite.git
cd cartoagent-lite
python3 -m pip install numpy scipy pandas matplotlib
codex
```

Type `/skills` to see the 23 skills, or ask "Which cartoagent-lite skills do you have?". Codex shows them as
`cartoagent-lite:<skill>`. Write your results into `local/` of the clone (git ignores it) or start Codex in a project
folder of your own with way 2 or 4.

**2. For every folder of one user.** Codex also reads `$HOME/.agents/skills`. Link the skills of a clone there. Use
links, not copies: a skill runs the scripts of the clone it belongs to (`cartoagent_lite/`, two folders above the
skill's folder), and a copied skill folder has no scripts.

```bash
git clone https://github.com/seqscope/cartoagent-lite.git "$HOME/cartoagent-lite"
mkdir -p "$HOME/.agents/skills"
for d in "$HOME/cartoagent-lite"/skills/*/; do ln -sfn "${d%/}" "$HOME/.agents/skills/$(basename "$d")"; done
```

`git -C "$HOME/cartoagent-lite" pull` updates them all. To remove them:
`for d in "$HOME/cartoagent-lite"/skills/*/; do rm "$HOME/.agents/skills/$(basename "$d")"; done`. `AGENTS.md` is not
read this way; its rules are also in the skills.

**3. Codex cloud (not tried; on the web the uploaded plugin of *Use on the web* is the way that was tried).** Choose a repository that holds these files (this one, or your fork) for the cloud environment;
Codex checks it out, reads `AGENTS.md`, and skills stored in the repository are available in cloud tasks. In the
environment's configuration:

- install script: `python3 -m pip install numpy scipy pandas matplotlib`;
- public internet access: either turn on **Enable all public internet access**, or leave it off, allow the
  **Package managers** preset (it holds `pypi.org`, `github.com` and `release-assets.githubusercontent.com`, the
  two hosts the punkst release build is downloaded from) and add `cartostore.s3.amazonaws.com` under **Additional
  allowed domains** (the data, read over https without an account). Without access to that host no Dataset can
  be read. In the older Codex Cloud settings the same is: agent internet access on, domain allowlist *Common
  dependencies* plus `cartostore.s3.amazonaws.com` and `release-assets.githubusercontent.com`, methods `GET`,
  `HEAD` and `OPTIONS`.

The punkst release has a Linux x86_64 build (glibc 2.17 or newer). The skills that drive CartoScope in a browser
(`cartoscope-roi-geojson`, `cartoscope-annotate-roi`, `cartoscope-burst-draw`, and the uploads of
`cartoscope-bookmark` and `cartoscope-xr-segmentation`) need the user's own signed-in browser and are not for the
cloud.

**4. As a plugin.** The repository is its own Codex marketplace, as it is for Claude Code:

```bash
codex plugin marketplace add seqscope/cartoagent-lite
codex plugin add cartoagent-lite@cartoagent-lite
codex plugin marketplace upgrade cartoagent-lite      # later: take new commits
```

Then start a new session (`/plugins` in Codex lists the plugin and can also install it). The plugin is copied to
`~/.codex/plugins/cache/cartoagent-lite/cartoagent-lite/`, and the skills run the scripts of that copy from any
folder. `codex plugin remove cartoagent-lite@cartoagent-lite` and `codex plugin marketplace remove cartoagent-lite`
undo it. As with Claude Code, add the marketplace from GitHub rather than from a working checkout: a local path is
copied with its ignored files.

What was checked, and what was not (2026-12-02, Codex CLI 0.173.0 on macOS, without signing in):

- checked: in a copy of this repository Codex lists the 21 skills from `.agents/skills/` and puts `AGENTS.md` into
  its instructions; with links in `$HOME/.agents/skills` it lists them in an empty folder; `codex plugin marketplace
  add <a local copy>` followed by `codex plugin add cartoagent-lite@cartoagent-lite` installs the plugin, and the
  21 skills are then listed in an empty folder. These checks read what Codex would send to the model
  (`codex debug prompt-input`); no session was run.
- tried since by the owner of the repository (2026-12-04): real sessions in ChatGPT in Work mode, with the plugin
  uploaded as a ZIP. cartoagent-lite worked there with no package to install, and the two result files came
  with a download button (*Use on the web*).
- not checked: a real session in the Codex CLI, the install from GitHub in the CLI
  (`codex plugin marketplace add seqscope/cartoagent-lite`), the plugin browser of the ChatGPT desktop app,
  a Codex cloud environment on a repository (way 3), and a workspace where an administrator manages plugins
  (there an administrator imports the marketplace under Admin > Plugins, and may have switched off marketplaces
  that users add).
- On Windows a clone may hold the links of `.agents/skills/` as small text files (git's `core.symlinks`); use the
  plugin there.

## Use with Google Antigravity

This section states only what Google's documentation says (read on 2026-12-04; the page behind each statement is
linked). Nothing here was run in Antigravity yet: see *Not yet tried* at the end.

**1. Open the repository as a workspace** in the Antigravity App, the Antigravity CLI (`agy`) or the IDE:

```bash
git clone https://github.com/seqscope/cartoagent-lite.git
cd cartoagent-lite
python3 -m pip install numpy scipy pandas matplotlib
agy
```

Antigravity reads `AGENTS.md` in the workspace folder and in each parent folder up to the repository root
([Rules](https://antigravity.google/docs/rules)), and the skills in `.agents/skills/<skill folder>/` of the
workspace ([Skills](https://antigravity.google/docs/skills)). It cuts a rules file above 24,000 bytes; `AGENTS.md`
here is kept under 8,000. `/skills` in the CLI lists the skills it loaded
([CLI reference](https://antigravity.google/docs/cli/reference)).

**2. Install as a plugin.** `.antigravity-plugin/plugin.json` is the manifest; Google names that place for a
repository that also holds the manifests of other tools
([Build plugins](https://antigravity.google/docs/build-plugins)). Install from GitHub or from a local folder
([Plugins](https://antigravity.google/docs/plugins)):

```bash
agy plugin install https://github.com/seqscope/cartoagent-lite
agy plugin install /path/to/cartoagent-lite        # or: a clone on this machine
agy plugin validate /path/to/cartoagent-lite       # checks the manifest and the skills
```

- Run `agy plugin validate` without `--strict`. Google recommends this for a repository that serves several
  tools: the root `AGENTS.md` and the files of the other tools give warnings that are expected, and `--strict`
  turns warnings into a failure
  ([Build plugins, Warnings in multi-tool repositories](https://antigravity.google/docs/build-plugins#warnings-in-multi-tool-repositories)).
- This manifest states a `version` (the one of `pyproject.toml`; `tests/test_agent_files.py` keeps the two
  equal), because a manifest without one gets a warning. The manifests of Claude Code and Codex state none, for
  the reason given under *Install as a plugin*.
- It names no logo, because the repository has no picture. Google asks for a logo only for its Marketplace, and
  takes new plugins for it through a partner intake form
  ([Build plugins, Publish to the Antigravity Marketplace](https://antigravity.google/docs/build-plugins#publish-to-the-antigravity-marketplace)).
  The Marketplace holds curated Google and partner plugins
  ([Marketplace](https://antigravity.google/docs/marketplace)); cartoagent-lite is not in it.
- An installed plugin does not read the root `AGENTS.md`: Google loads the rules of a plugin only from a folder
  `rules/`, which this repository does not have. The ground rules of `AGENTS.md` therefore reach the agent in
  way 1, not in way 2. Until the checks below are made, use way 1.

**3. Remote Agents (antigravity.google.com).** A remote agent runs in a remote environment that Google manages,
not on your machine; it is started from the App, the CLI or a web browser. Make a remote project (**New Remote Project**), click **Add Resource**, choose
GitHub, authorize your GitHub account and select the repository to attach: make a fork of
`seqscope/cartoagent-lite` on GitHub first and select your fork (Google's page speaks of repositories you select
after authorizing GitHub; it does not say whether a repository of another owner can be selected). A conversation
of the project then clones the repository into its workspace
([Remote Agents](https://antigravity.google/docs/remote-agents)). Remote Agents is for Google AI Pro and Google AI
Ultra subscribers who sign in with a personal Google Account, and Google says it is rolling out gradually, so a
subscriber may not have it yet; it is not on the free plan, not on Google AI Plus, and not for business accounts
(Google Workspace or Google Cloud). The skills
that drive CartoScope in a browser need the user's own browser and are not for a remote machine. Google's pages
do not say whether a remote conversation loads the skills of an attached repository, nor which Python and which
network access the machine has: these are the first three checks below.

**Not yet tried.** Each line is one check to run, and what to report (in an issue of this repository):

1. *Does a remote project list the skills of an attached repository?* Attach the repository as in way 3 and ask
   "Which skills do you have?". Report the names it gives (there are 23), or that it gives none, and whether
   **Add Resource** offered `seqscope/cartoagent-lite` itself or only repositories of your own account.
2. *Are the links in `.agents/skills/` followed?* Each entry there is a link to `skills/<name>/`. In a clone, start
   `agy` and type `/skills`; in a remote project, ask as in check 1. Report whether the 23 names appear.
3. *What does the remote machine have?* Ask the remote agent to run `python3 --version` (3.11 or later is
   needed), `python3 -m pip install numpy scipy pandas matplotlib`, and
   `curl -sI https://cartostore.s3.amazonaws.com/metadb/datasets.parquet`. Report the three outputs.
4. *Does a plugin install copy the scripts?* After `agy plugin install`, run
   `ls ~/.gemini/config/plugins/cartoagent-lite`. Report whether `cartoagent_lite/`, `js/`, `docs/` and `data/`
   are there beside `skills/`; the skills find the scripts two folders above their own folder.
5. *Does an installed plugin leave out the root `AGENTS.md`?* Google says it does. With the plugin installed, start
   `agy` in a folder outside the clone and ask "What are your rules about uploading results?". Report whether the
   answer has the rule "Results stay local".

**The Gemini app cannot run these skills.** Google Gemini and Antigravity in a web browser have no way to import
a plugin yet (the owner of the repository, 2026-12-04). The Gemini app takes a skill as a ZIP: one skill per ZIP, at most 100
files, and scripts that need the internet are not supported
([Gemini Apps Help, upload a skill](https://support.google.com/gemini/answer/18977944),
[create a skill](https://support.google.com/gemini/answer/17094296)). Every analysis skill here reads its Dataset
from CartoStore over https, so none of them can work there.

**A ZIP as a fallback to attaching the repository.** A remote project also takes uploaded files, `.zip` archives
among them, of at most 8 MiB each; they are put under `/home/antigravity/upload`
([Remote Agents](https://antigravity.google/docs/remote-agents)). Such a file is a plain file for the agent to
read, not an install of skills. In a clone:

```bash
git archive --format=zip --prefix=cartoagent-lite/ -o cartoagent-lite.zip HEAD
```

The ZIP is about 3.4 MB (on 2026-12-04). Upload it to the remote project and ask the agent to unpack it with
`unzip` and to read `cartoagent-lite/AGENTS.md` before anything else. The ZIP keeps the entries of `.agents/skills/`
as links: `unzip` restores them as links, but an unpacker that does not (Python's `zipfile`, for one) writes each
as a small text file that holds only the path `../../skills/<name>`. Then read the skills from
`cartoagent-lite/skills/<name>/` instead; they work from there. This was not tried either; check 3 applies to it
as well, and check 2 only where the entries of `.agents/skills/` were unpacked as links.

## Where each skill runs

| Runs | Skills |
|---|---|
| Anywhere: a laptop, a server or a hosted chat box | `find-datasets` (it reads the CartoStore index and the Dataset's `catalog.yaml` over https, with Python alone); `section-identification` (the input is a count raster or a hexagon file; no model fit is needed); `cartoscope-bookmark` to write, check and read Bookmark files (it reads the Dataset's public `catalog.yaml` over https); `marker-dotplot` (it reads a few published tables of the Dataset over https; inside ROIs also the regions' molecules with punkst); `compare-models` (it reads the published model tables over https, no punkst); `define-regions`, `spatial-maps`, `compare-conditions` and `compare-annotations` (punkst reads the molecules of the Sample, of the box or of the regions over https: a Linux x86_64 session downloads the checked punkst release by itself, elsewhere punkst must be installed; section *punkst* below); `characterize-programs` (the labels, the genes and the hosts with Python alone; maps, regions and neighbours read the molecules of regions with punkst); `gradient-profiles` (punkst reads the molecules of the box around the axis; candidate axes read the hexagon file with Python and scipy); `annotate-factors` (it reads two published tables of the model over https, with Python alone); `catalog-survey` (it reads the CartoStore index and each Dataset's gene count file over https, with Python alone); `cross-platform-benchmark` (punkst reads the molecules of each field, or Python where no punkst can run); `boundary-spread` (punkst reads the molecules of a box around each region, or Python where no punkst can run); `visium-hd` (the scripts of the skills above, on a Visium HD Dataset) |
| In a browser on the user's machine with CartoScope open, driven with Playwright or Claude in Chrome (not in a hosted session) | `cartoscope-roi-geojson`, `cartoscope-annotate-roi`, `cartoscope-bookmark` (to upload or download a file, no account), `cartoscope-burst-draw`; `cartoscope-xr-segmentation` needs the browser only to read the parent ROI and to upload the result (the extraction reads the cell outlines over https with Python) |
| On a server, with the data as local files | `tissue-domains`, full route (its quick route, `partition.py`, runs anywhere; compute nodes, never a login node; SLURM templates in `scripts/tissue_domains/`; a `punkst` binary); the fit harness (`scripts/fit_harness/`); `spatial-annotation` (needs the punkst fits of the slide as local files; its short route for a deployed Dataset, `region_names.py` on a quick partition, runs anywhere) |

## Python packages

The core modules (dataset registry, CartoScope and ROI tools) use only the Python standard library
(Python 3.11 or later). The analysis modules (sections, tissue domains, the annotation loop and their figures) need
numpy, scipy, pandas and matplotlib; the marker dot plot (`dotplot`, with `figstyle` and `tables`) and the region
detection (`regions`, `region_counts`; `punkst_run` uses the standard library only) and the maps (`maps`) need
numpy, pandas and matplotlib only; the reader of polygon PMTiles (`pmtiles_read`, and so the XR boundary extraction
`xr_boundaries`) needs numpy only; the per-ROI counts (`roi_annotate`, `conditional`) need numpy and pandas when
they read the molecules:

```bash
pip install -e ".[analysis]"      # from a checkout; or put the checkout on PYTHONPATH
```

punkst is the only program outside Python that a script may need (section *punkst*); `tests/test_only_punkst.py`
fails when a script or a skill starts another one. Tests are plain scripts:
`python3 tests/test_<name>.py` (exit 0 = pass); a test that needs numpy or scipy prints SKIP without them.
`tests/test_agent_files.py` is the one check that the files of the plugin fit together: the manifests, the front
matter of every skill, `AGENTS.md`, and that every file, script and option a skill page names exists.

## The architectural rule

**Use the browser only where nothing else can do the job: freehand drawing, live-session state, bookmarks and (for now)
saving changes. Compute everything else headlessly.**

Preference orders, stop at the first that works:

- **Reads**: local file or cache → published S3/CartoStore object (https) → browser extraction.
- **Computation**: local library → punkst, or Python, against pmtiles → browser only where no headless equivalent exists.
- **Writes**: documented API (none today; AppSync is a candidate, see `docs/appsync_graphql.md`) → CartoScope's bulk
  Manage panel (delete, rename) → file-input upload (**one ROI per `uploadRois` call**: batch calls report success
  falsely) → React internals (last resort).
- **Interactive geometry**: freehand drawing stays in the browser; computed polygons are built headlessly and uploaded.
- Never click by pixel coordinates.

## Results in order

An analysis of several steps is kept in the order it was made. Every script that writes results takes two more
options:

```bash
python3 cartoagent_lite/overlay.py --dataset s3://<bucket>/<path>/catalog.yaml --box <x0>,<y0>,<x1>,<y1> \
    --layer dapi --layer cells --out-dir results --work work --step overlay --title "DAPI and cell outlines"
python3 cartoagent_lite/composition.py --dataset s3://<bucket>/<path>/catalog.yaml --models <model> \
    --rois <regions>.geojson --out-dir results --work work --step composition
python3 cartoagent_lite/report.py results
```

- `--step NAME` puts the files of the run into `<--out-dir>/<NN>-<NAME>/` (`results/01-overlay/`,
  `results/02-composition/`), `NN` being the next step number, so a plain listing reads in order. `--title TEXT`
  is one line that says what the run made. Without `--step` a script writes into `--out-dir` as before.
- A run without `--step` whose `--out-dir` is the numbered folder of a step (`--out-dir results/01-overview`) is
  that step again: the same number and title, and the page shows its runs together. A result of another command
  there (a grid drawn from a spec in the gene table's folder) is a step of its own instead.
- `--role result` or `--role working` says what a step is on the page: a figure the reader came for, or material
  made on the way. Without it the script's own default holds (`platform_panels.py`: `draw` is a result,
  `overview` and `genes` are working material), else a step whose figure has a caption file is a result, and a
  step with pictures from a script of the agent's own without a caption is working material.
- Every run adds one line to `results.log.jsonl`: step number, time, script, command line, title, the files
  written with their kind, and the Datasets (from the options, from a spec file given as an option, and those the
  script reads by itself). The first run with `--step` starts the log, in `--out-dir`. A run
  without `--step` is logged when `--out-dir` is that folder or a folder inside it; elsewhere it writes exactly
  what it wrote before. A run that fails is not a step; when it had already written files they are kept apart in `failed-<NN>-<NAME>/` (with `--step`) or marked in the log as written by a run that failed (without `--step`), and the number is free again. A log that cannot be written never fails a script. A run that starts while another logged run is still going in the same results folder prints one warning: run one step at a time.
- `report.py` reads the log, `results/notes.md` and `results/request.md`, and writes into the results folder the files to hand over. `<name>-summary.html` is the page to read, for a scientist who was not in the session: the question as the headline, the answer in one short paragraph, the findings at a glance, an introduction (the question, the approach, what follows, the terms used, the request as written), the findings, each with its tags (such as Holds or Runs the other way, and Solid, Suggestive or Exploratory), a few sentences, one figure and a fold of details, then "Look for yourself" (pictures to switch between, a table to sort and filter, more figures), what the results do not show, and next steps as prompts with a Copy button. `<name>-record.html` beside it is the record: the request, the Datasets, the rules applied (the section `## Rules applied` of the notes: each rule, where it came from, and how many Datasets it left out; when the notes have none, the tables `rules_applied.tsv` of the steps are shown in its place, and after a run of `catalog_survey.py` or `platform_panels.py` the script prints one line that asks for the section), a list of the main figures, then each step in the order of its number with what was run, the agent's note, the figures the summary page does not show with their captions, the first rows of small tables, its files and its command lines; working steps folded; at the end what was done to keep the page under its size. Each page is one file with its style, its script and its pictures inside: it loads nothing from the network, has a light and a dark look, and stays complete with the script switched off. The summary page links to the record page by its file name, so the two stay in one folder. The summary page stays under `--max-mb` (default 20), the record page under `--record-mb` (default the same): pictures that matter less are made smaller or only named first. `<name>-results.zip` holds all results under one top folder, with both pages, `index.md`, the notes, the request and `MANIFEST.tsv` (every file with its size). Files above 50 MB and working folders (`work`, `tiles`, `tmp`, `cache`, `punkst`) are left out and named; `--include-large` puts them in. A file name used in two step folders gets its folder's name in front inside the ZIP. `<name>` is the folder's name and the date and minute of the first step (`--name` sets another). The pages, `index.md` and the copies of the log, the notes and the request in the ZIP write the home folder as `~`. `index.html` (a copy of the summary page) and `index.md` are written too. The script warns, and never stops, when the notes miss a part a reader needs (an introduction, limits, next steps, the request), when a text is longer than advised, or when a file the notes name cannot be used. Run it again to build the files anew. Notes written before `## Findings` existed still build. Run on an unpacked results ZIP, it first gives the files that got their folder's name in front inside the ZIP back the names the log has (`MANIFEST.tsv` lists both). Without the Python package Pillow no picture can be made smaller: above the size limit the working pictures are then only named.

Where a script already had an option `--step` or `--title`, the two are written `--session-step` and
`--session-title`. `docs/presenting_results.md` has the details, and how an agent shows results in a chat: one
figure at a time with its number and title, short tables, full paths of files that exist, how to write the notes behind the pages, every option and warning of `report.py`, and how the user gets the files in each product.

## Worked examples

Each row's record is in this repository. The records of four earlier examples (the MOSTA fit launch, factor
vetting, the domain partition, and the scripts of the Conditional parity study) are in `development/` of
https://github.com/seqscope/cartoagent-lite-docs.

| Example | Outcome | Record |
|---|---|---|
| Conditional parity | The browser's Compare > Conditional grid reproduced headlessly (hard argmax over `{decode_id}_K1`). The browser capture files it was scored against are not distributed, so the study cannot be re-run from a fresh clone; the document is the record | `docs/conditional_parity.md` |
| AppSync bookmark read | Captured GraphQL shapes; the bookmark read replayed headlessly as a guest | `docs/appsync_findings.md` · `cartoagent_lite/appsync.py` |
| Bulk ROIs in the Manage panel | Bulk delete and rename through CartoScope's Manage panel, replacing most file-input automation | `docs/COMPAT.md` §1 · `js/cartoscope_roi_io.js` |
| Per-cell ROI verification | A dozen segmented cells whose automated reading needs a human eye, uploaded as titled ROIs, verdicts merged back by cell id | `skills/cartoscope-roi-geojson/reference/lite.md` · `cartoagent_lite/percell_rois.py` |
| Section identification | Sections on multi-section Xenium Prime and Stereo-seq slides found, rejoined, reviewed, pinned and mapped to reference ids | `runbooks/section_identification.md` · `cartoagent_lite/sections.py` |
| Tissue domains | Three-layer domain map of a punkst slide from one config, fitted slide-wide and judged per section (P1 pup, VisiumHD E17 and Stereo-seq E18.5) | `runbooks/tissue_domains.md` · `cartoagent_lite/tissue_domains.py` · `scripts/tissue_domains/` |

## Layout

| Path | What |
|---|---|
| `skills/` | The skills: thin procedures over `js/` and `cartoagent_lite/`. `section-identification`, `cartoscope-bookmark`, `marker-dotplot`, `define-regions`, `spatial-maps`, `find-datasets`, `compare-models`, `compare-conditions`, `compare-annotations`, `characterize-programs`, `gradient-profiles`, `annotate-factors`, `spatial-annotation` and `visium-hd` keep their commands in `reference/lite.md`; cartoagent copies these skill folders and adds its own commands page |
| `cartoagent_lite/` | The Python package: dataset search (`datasets`, over the CartoStore index in `cartostore`, read with `parquet_read`, a small Parquet reader that needs no pyarrow), dataset registry, per-ROI factor and gene counts (`roi_annotate`), headless Conditional, AppSync bookmark read, Bookmark files (`bookmark_file`, with `miniyaml`, a small YAML reader and writer), ROI converters, XR boundary extraction, section identification, the marker dot plot (`dotplot`, with the figure style `figstyle` and the TSV reader `tables`), region detection (`regions`, the counts inside ROIs `region_counts`, the sums per region `roi_sums`, the saved molecules of regions that later runs read again `roi_cache`, written by the script `cache_roi.py`, and `punkst_run`, which finds or downloads punkst and runs it), factor and gene maps of an ROI or a box (`maps`), several layers in one picture and the view of a Bookmark as a still picture (`overlay`), a Python reader of polygon and image PMTiles (`pmtiles_read`: cell outlines, hexagons and a box of a DAPI or H&E image, with no outside program), punkst readers, the domain kit, peel, thin tier, home check and the `tissue_domains` orchestrator, and the spatial annotation loop (`annotview`, `ksuggest`, `catalog`, `anatomy_gate`, `subfactor`, `factor_catalog`; `region_names` writes the loop's inputs for the regions of a quick partition of a deployed Dataset, with no fit) Also: punkst's shell and outline distances (`shell_surface`), genes by the distance to structures (`distance_profile`), labels by the distance from an edge (`edge_profile`), the gene changes that the label composition explains (`explained`), and views across Samples (`sample_views`). The log of the runs and the numbered step folders (`session_log`), and the page of the results in order (`report`), and the spread of marker genes beyond a region's outline (`boundary_spread`). |
| `js/` | CartoScope browser modules injected through Playwright: one fiber walk, one data-grid reader, ROI input and output, UI helpers, multi-step flows, burst draw, and the Bookmark file upload and download scripts |
| `scripts/` | `link-skills.sh` (the links of `.agents/skills/`), `fit_harness/` (punkst sbatch template, renderer, per-dataset configs), `tissue_domains/` (SLURM templates and an example config), `partition_payloads.py` (splits a large ROI file for upload), and `equiv_*.py`, the checks of the tissue-domain ports against the original scripts (not distributed) |
| `runbooks/` | Procedures: punkst deploy, cartloader Docker, multi-species runs, SLURM sweeps, per-cell ROI verification, section identification, tissue domains, tree regions, the annotation view, the annotation loop |
| `docs/` | Tested builds (`COMPAT.md`), dataset profiles (`profiles.md`), how results are presented (`presenting_results.md`), file formats, the AppSync and parity studies; `docs/diagrams/` holds the picture at the top of this page |
| `data/examples/` | A Bookmark settings file for a public Dataset, with its ROI, names and colours files (`docs/bookmark_files.md`) |
| `data/catalogs.json` | Default dataset registry; overlay with `--catalogs` or `CARTOAGENT_LITE_CATALOGS` |
| `data/profiles/` | Dataset profiles: every tuned value with where it came from (`docs/profiles.md`) |
| `tests/` | Tests of the calculations, the file formats, the summary page and the drawing rules, each a runnable script; `test_agent_files.py` checks that the files of the plugin fit together |
| `AGENTS.md`, `.agents/skills/`, `.codex-plugin/`, `.agents/plugins/` | For OpenAI Codex: the instructions it reads, one link per skill (`scripts/link-skills.sh` makes them), and the plugin manifest and marketplace beside Claude Code's `.claude-plugin/` |
| `.antigravity-plugin/` | For Google Antigravity: the plugin manifest (*Use with Google Antigravity*); it reads `AGENTS.md` and `.agents/skills/` as well |
| not here | Development records that nothing in the plugin reads were moved out on 2026-12-04, to `development/` of https://github.com/seqscope/cartoagent-lite-docs, under the same paths: `PROVENANCE.tsv` (the import record that file headers name), `docs/DESIGN.md`, `docs/inference_levels.md`, `docs/gate_audit_1027.tsv`, `docs/mosta_launch.md`, `docs/factor_vetting.md`, `docs/domain_partition.md`, the factor-vetting and domain-partition scripts and data, `scripts/parity_conditional.py`, `scripts/compare_roi_annotation.py` and four runbooks |
| `assets/`, `scripts/make_plugin_zip.py` | The logo the manifest of Codex names, and the script that writes the ZIP for **Upload plugin** in ChatGPT (*Use on the web*); its version names the commit |
| `LICENSE` | MIT |

## Environment variables

Everything runs unconfigured except where a path or a tenant identifier is involved. None is needed to import
`cartoagent_lite`.

| Variable | What | Default |
|---|---|---|
| `CARTOAGENT_LITE_CATALOGS` | dataset registry path (also `--catalogs`) | `data/catalogs.json` beside the package |
| `CARTOAGENT_PUNKST` | the `punkst` program (also `--punkst`); cartoagent reads the same name. The older name `CARTOAGENT_LITE_PUNKST` is still read after it | an earlier download, `PATH`, else a download (section *punkst*) |
| `CARTOAGENT_LITE_PUNKST_RELEASE` | the web folder of the punkst release to download | the release named in section *punkst* |
| `CARTOAGENT_LITE_APPSYNC_ENDPOINT` | CartoScope AppSync GraphQL URL | none: `cartoagent_lite.appsync` refuses to run without it |
| `CARTOAGENT_LITE_COGNITO_IDENTITY_POOL` | Cognito Identity Pool id for the guest read | same |
| `CARTOAGENT_LITE_STAGE` | which stage of a rendered fit sbatch runs: `prep`, `fit` or `all`; a prep stage inside a multi-task array is refused | `all` |
| `CARTOAGENT_LITE_CACHE` | download cache for alias tables (`aliases/<catalog_id>/` under it) | `~/.cache/cartoagent_lite` |
| `CARTOAGENT_LITE_TMPDIR` | scratch folder the fit harness passes to punkst as `--temp-dir`; point it at fast local disk | `<out_dir>/tmp` |
| `CARTOAGENT_LITE_CARTOSCOPE_SITE` | the CartoScope site of Bookmark files (also `--site`) | `https://main.cartoscope.app` |
| `CARTOAGENT_LITE` | the cartoagent-lite folder, for the `scripts/tissue_domains/*.sbatch` templates | none: the templates stop without it |

The two AppSync values may instead live in an untracked `local/appsync.json`
(`{"endpoint": …, "identity_pool_id": …}`). They are tenant identifiers, not secrets, and are kept out of the
repository (`docs/appsync_graphql.md`, Rules).

## Bookmark files

A Bookmark file is the JSON that CartoScope downloads ("Save and share current work" > Offline > Download) and opens
again (the **Bookmark** button of the catalog page), with no account. `cartoagent_lite/bookmark_file.py` writes one
from a small settings file (the Dataset by the address of its `catalog.yaml`, the layers, the ROI files, the view)
with no browser, checks a file (ours or CartoScope's) against the analysis, and reads one back into ROI files and
settings:

```bash
python3 cartoagent_lite/bookmark_file.py write data/examples/igan_infiltrates.bookmark.yaml
python3 cartoagent_lite/bookmark_file.py check data/examples/igan_infiltrates.bookmark.json --settings data/examples/igan_infiltrates.bookmark.yaml
python3 cartoagent_lite/bookmark_file.py read downloaded.json -o back/session
```

The site is https://main.cartoscope.app; one setting changes it (`CARTOAGENT_LITE_CARTOSCOPE_SITE` or
`--site`). Two limits of CartoScope are stated, not worked around: rotation and flip are not restored from a file,
and a file whose Dataset was changed by hand opens without a warning (the writer builds every link from one
`catalog.yaml`, and `check` reports such a file). Details: `docs/bookmark_files.md`; the skill is
`cartoscope-bookmark`.

## Marker dot plot

`cartoagent_lite/dotplot.py` draws the marker dot plot of one model of a deployed Dataset from the small tables the
Dataset publishes (the gene-by-label count table, the marker table, the colours and the names), read anonymously
over https; no map file, no model fit:

```bash
python3 cartoagent_lite/dotplot.py --dataset s3://<bucket>/<path>/catalog.yaml --model <model>
```

Every label is a row and every gene a column (by default the two top marker genes of each label). Dot size is the
share of the gene's counts that the label holds (count in the label / count in all labels of the model); dot colour
is the log2 enrichment of the gene in the label against all other labels of the model (the fold change of the
published marker test where it has the pair, else the ratio of rates of the count table). It is never the fraction
of cells or pixels that express the gene. It writes the figure (PNG, PDF), the table behind it, how the genes were
chosen and a caption into `results/marker-dotplot/`. cartoagent draws its dot plots with this same code. The skill
is `marker-dotplot`. With `--rois FILE ...` it draws the same plot from the molecules inside ROIs, read with punkst
(sizes and colours computed inside the regions).

## Which tissues have two or more technologies, and the same structure in every platform

`cartoagent_lite/catalog_survey.py` reads the CartoStore index and every Dataset's gene count file and lists the
tissues that have comparable Datasets on two or more technologies:

```bash
python3 cartoagent_lite/catalog_survey.py --out-dir results/catalog-survey --work work
```

Every rule is a setting of `data/catalog_survey.yaml` (the words that mean cancer, the protein platforms, the
organism groups, the tissue names that are merged, the stages and where a Dataset with no stated stage goes, the
sections of one part of an organ, what makes two Datasets likely copies, what makes two technologies, the minimum
of two, the ranking, the figure rule). The values of that file are defaults, for what the user did not say: an
option states another value, and `--settings` gives your own file. It writes `survey.tsv` (every Dataset,
included or excluded, with the reason), `survey_sets.tsv`, `SURVEY.md`, `rules_applied.tsv` and the settings
used. A Dataset whose name or id states no stage is put with the adult Datasets and marked "stage not stated";
likely copies of one deposit (same platform, organism, tissue, gene count and molecule count) are marked, not
dropped; a set counts its technologies twice, all of them and those with a section of the whole organ. The ranked
sets come first in `survey.tsv`.

The survey also says which sets can give a comparison figure. The setting `figure_rule` of
`data/catalog_survey.yaml` holds the rule: at least 3 technologies that each have a normal sample
(`--figure-min-technologies N`), the same region in the sections (`--figure-same-region VALUE ...`), and, for
embryonic and fetal sets, Datasets of one day (`--figure-one-day-stages STAGE ...`). A section of one part of
the organ (a hippocampus, an olfactory bulb) counts, since it can be a panel of a figure whose regions it holds;
`--figure-whole-organ-only` counts sections of the whole organ only. `survey_sets.tsv` gives per set
`meets_figure_rule` (yes or no), `figure_rule_failed` (every part that fails, in words), the technologies
counted, those that only a part section gives, and the days. In `survey.tsv` the column `counts_for_figure`
starts with yes or no; after "yes:" it says what to keep in mind for a panel ("a section of one part of the organ
(hippocampus)", "stage not stated, taken as adult"). The panels of a figure start from these Datasets; another
Dataset becomes a panel when the user asks for it. `SURVEY.md` and the printed lines begin with the sets that
meet the rule and, for each other set with two or more technologies, the reason. The minimum of two for the
listing and the ranking is unchanged.

`rules_applied.tsv`, and the section "Rules applied" near the top of `SURVEY.md`, have one line per rule: the
rule, its value, where the value came from (a default of `data/catalog_survey.yaml`, an option, or the user's
settings file), how many Datasets it left out or did not count, and what it did to them. The rules, one sentence
each: `skills/catalog-survey/reference/rules.md`. The skill is `catalog-survey`.

`cartoagent_lite/platform_panels.py` then shows the same regions of one tissue in every platform, in one figure
per set:

```bash
python3 cartoagent_lite/platform_panels.py genes --tissue kidney \
    --regions "glomerulus=NPHS2; thick ascending limb=UMOD; collecting duct=AQP2" --datasets \
    s3://cartostore/data/batch=2026_01/visiumhd-public-dataset-collection/visium-hd-human-kidney-ffpe-20260102/catalog.yaml \
    s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml \
    s3://cartostore/data/batch=2026_02/g4x-public-data-collection/singular-g4x-human-kidney-normal-agbt26-20260211/catalog.yaml \
    --out-dir results --work work --step genes
python3 cartoagent_lite/platform_panels.py overview --spec results/01-genes/panels.yaml \
    --out-dir results/01-genes --work work
python3 cartoagent_lite/platform_panels.py draw --spec results/01-genes/panels.yaml --out-dir results --work work \
    --step figure
```

A set takes two steps: the gene table with its overview, then the figure.

`genes` takes the candidate genes grouped by the region each marks (`--regions "region=GENE,GENE; ..."`, the
preferred gene of a region first; `--genes` adds genes that belong to no region). It writes which candidate genes
each Dataset has and how many molecules. A gene listed by a Dataset with no molecules counts as lacking; a gene
listed without counts is kept, and the advice names it so that you check it on the overview. A Dataset given twice
is counted once, and of two Datasets of one technology the first is used. Per region it prints the genes measured on every Dataset and, for each other gene, the Datasets that
lack it, and then one line that starts with `advice:`: the gene to use for each region, a region to drop, a
Dataset to leave out, or "no figure" with the reason. It starts `SELECTION.md` and the spec `panels.yaml` with
the chosen gene of each region; with the advice "no figure" it starts no spec.

`overview` draws a working picture to find the field: the Datasets of the spec on one sheet, each under its
technology, with each field as a box once its centre is filled in. Give it the gene table's folder as
`--out-dir` and no `--step`: the sheet is then a file of that step, not a step of its own.

`draw` reads the molecules of each field from the gene tiles (punkst, or Python where no punkst can run) and
draws one panel per Dataset: the same field size in µm of tissue, one colour, dot radius and opacity per gene, a
scale bar on every panel, and a legend that reads "region: GENE". It writes the panels, `figure.png`,
`figure_preview.png` (2000 px wide), `coverage.tsv`, the caption as `figure.caption.md`, `field_locations.png`
(each Dataset's whole Sample with its field as a box; `--no-field-picture` leaves it out) and `settings.json`.

`draw` checks two kinds of rule, and says in one sentence per rule why it stops.

What makes the comparison sound is always kept, and has no option:

- every gene, whatever its role, is measured on every panel. A gene is never replaced by another one on a single
  panel;
- one field size in µm, one dot size and opacity per gene, and a scale bar on every panel;
- no value of the spec is still `TODO` and no centre is still `[0, 0]`;
- every panel has two of the genes (one, in a figure of one gene), every field holds molecules of the genes, and
  every gene has molecules in the fields of at least the minimum number of panels.

The others are defaults, for when the user did not say. A request states another value with the option, to
`genes` (for its advice) and to `draw`, and the figure is a result like any other:

| Default | Option | A request that changes it |
|---|---|---|
| at least 3 panels, one per technology | `--min-panels N` | two named technologies: `--min-panels 2` |
| at least 2 regions, one gene per region | `--min-regions N` | one region and one gene: `--min-regions 1` |
| at most 5 genes | `--max-genes N` | more genes; a sixth needs its own colour in the spec |
| the panels differ in technology | `--compare condition`, `--compare day` or `--compare section` | diseased beside normal, several days, or two sections of one technology: two panels may then be of one technology, each label says its condition or day, and two panels are enough |
| technologies named as the survey names them | `--survey-settings FILE` | the settings file of the user's own survey; the panel key `technology:` states another name |

Every run of `genes` and `draw` first prints one line: the defaults it applied, each with the option that states
another, and the values that were stated. `settings.json` keeps the same list. A stop that names a default says
so, and how to state another value. `--draw-anyway` is only for a picture that breaks a rule of the first kind:
its caption then begins "Not a comparison of like with like." with the sentences of the rules it fails, and the
step is working material, not a main figure.

A section of one part of an organ is a panel like any other when it holds the regions. The panel key `mark:`
puts a few words into a panel's label, the caption and `coverage.tsv` ("part section: hippocampus", "stage not
stated"). Every technology that qualifies is shown: without the spec key `columns` the grid takes the number of
columns that gives it about the shape of a page (16 panels: 4 by 4). No wrapper script is needed around the
script: the options and the spec keys cover these requests.

Per panel `draw` prints the share of the field under dots and the share that is tissue, and a note when a panel is
full, nearly empty or partly outside the tissue (the same columns are in `coverage.tsv`). Several specs after
`--spec` are drawn in one call; with `--step` each is a step of its own. On a platform of squares the molecules of
a square are drawn at random places inside it. An expansion assay is drawn over the same tissue area
(`data/expansion.tsv`). Which Datasets, genes and fields to use is the user's and the agent's choice from
references; the advice line helps, and the script offers no score. The skill is `cross-platform-benchmark`.

### How far marker genes spread beyond their region

The panels show where a gene lies; this measure gives a number for how far it spreads.

```bash
python3 cartoagent_lite/boundary_spread.py measure --rois xenium_regions.geojson \
    --genes Prox1,Rasl10a,Calb1 --pool --control-genes Aqp4 --out-dir results --step xenium --dataset \
    s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-ff-mouse-brain-coronal-subset-ctx-hp-20251228/catalog.yaml
python3 cartoagent_lite/boundary_spread.py measure --rois visiumhd_regions.geojson \
    --genes Prox1,Rasl10a,Calb1 --pool --control-genes Aqp4 --pixel 2 --out-dir results --step visiumhd --dataset \
    s3://cartostore/data/batch=2026_02/cartloader-pipeline-example-collection/visiumhd_3prime_mouse_brain/catalog.yaml
python3 cartoagent_lite/boundary_spread.py compare --table "Xenium V1=results/01-xenium/01-xenium.bands.tsv" \
    --table "Visium HD=results/02-visiumhd/02-visiumhd.bands.tsv" --genes "(markers together)" \
    --out-dir results --step platforms
```

`measure` takes an outline file of regions (GeoJSON, in the Dataset's µm; holes and several parts are read) and the marker genes of each region. It reads the molecules of one box around each region, gives every marker molecule its distance to the region's outline (below 0 inside, above 0 outside), and counts molecules per distance band over the true area of that band around the whole region, in tissue only. It writes a band table, a summary per gene (density inside and in the core, background, the share of the gene's molecules above background that lie outside, and the edge width: the distance over which the density falls from 90 % to 10 % of the core level, with a standard error from counting noise; given only when the core is above the background by more than counting noise), one line figure and one check map per region, and caption files. Measuring takes seconds once the molecules are read, also for regions several millimetres across. `--pixel` is the side of a square on a platform of squares; `--mask-others` and `--mask` leave out neighbours that also express the gene; `--control-genes` and the line of all molecules show whether the tissue itself changes at the outline, and a note says so when they are not flat. `compare` draws one line per Dataset from the band tables. The numbers describe; none is a test. The skill is `boundary-spread`.

## Compare models

`cartoagent_lite/compare_models.py` says which factors of model A match those of model B, from the model tables the
Datasets publish (no punkst); the two models may come from one Dataset or from two:

```bash
python3 cartoagent_lite/compare_models.py --a s3://<bucket>/<path>/catalog.yaml:<model A> \
    --b s3://<bucket>/<path>/catalog.yaml:<model B> --out-dir results/compare-models
python3 cartoagent_lite/match_colors.py results/compare-models/<A>_vs_<B>.compare-models.tsv --out-dir results/colors
```

It writes the similarity of every pair, the one-to-one pairs with their margins and top genes, a heatmap (PNG, PDF)
with a caption file, and a settings file with the values used. `match_colors.py` writes a colour table for model B in
which each matched factor takes model A's colour; `maps.py factors --color-table` draws with it. cartoagent's
`compare-models` and `colors match` use this same code (with scipy's matching; numpy here). The skill is
`compare-models`.

`cartoagent_lite/k_report.py` helps to choose K among the factor models a Dataset publishes. Rule of thumb: the fits
saturate, so prefer the larger K and check its near-empty factors. Per model it reports the number of factors, how
many are near-empty (the top factor of almost no hexagon), coherence, near-duplicate factor pairs and what the two
K rules of `ksuggest.py` say, with a table per model and per factor, a plain figure, its caption file and a settings
file. It reads the model tables and the hexagon files; no punkst.

```bash
python3 cartoagent_lite/k_report.py --dataset s3://<bucket>/<path>/catalog.yaml --out-dir results/k-report
```

cartoagent's `models qc` applies the same rules with this same code.

For two models of one Dataset, `--spatial --rois <regions>.geojson` (or `--box`) also reads the molecules inside the
regions with punkst, both models' labels on each molecule, and says where the factors of the two models lie on the
same molecules: a crosstab table, spatial columns in the two tables and a second heatmap. cartoagent's
`compare-models --spatial` adds up with this same code.

## Composition of regions

`cartoagent_lite/composition.py` says what regions are made of: for each ROI of the ROI files and each box, the
share of molecules each factor of a model has there. For pixel models punkst sums every region and model in one
call (`punkst tiles2rois`, punkst v0.1.6 or newer; no molecule table is downloaded); for the clusters of cells and
for `--groups` the molecules inside each region are read first (*Molecules inside ROIs*, below):

```bash
python3 cartoagent_lite/composition.py --dataset s3://<bucket>/<path>/catalog.yaml --models <model> \
    --rois <regions>.geojson --box "control=<x0>,<y0>,<x1>,<y1>" --out-dir results/composition --work work
```

By default a molecule is shared among its up to three most probable factors by their probabilities (`--hard`
counts it once, for the most probable one). It writes the table (per region, model and factor: mass, share,
molecules, coverage), a summary line per region, a bar figure (`--bars stacked` or `grouped`; PNG, PDF) with a
caption file, and a settings file with the values used. `--models <model>,<cell model>-cell` also reads the clusters
of segmented cells (each molecule takes the cluster of its cell). Where the molecules carry no cell id (Visium HD), a
square-bin model's or a cell model's layer `<model>-cell` is placed by position instead: each molecule takes the
cluster of the square or cell outline that holds it (`cartoagent_lite/position_labels.py`, outlines read in Python).
`--groups` merges the labels into label groups (below). `--mask LAYER:K,K` counts only the molecules of some labels,
`--by` splits a region by a property of the molecule, `--pool` puts the regions together as one (a molecule in several of
them counts once; `--count-overlaps`: once per region), and `--exclude-labels` or `--within` adds shares after some
labels are left out beside the shares of all. Whole Samples are not read yet. The skill is `compare-conditions`.

## Genes that differ between two regions

`cartoagent_lite/region_de.py` tests, within each factor of a model, which genes differ between region A and region
B of one Sample (each one ROI or several taken together, or boxes):

```bash
python3 cartoagent_lite/region_de.py --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --a <regions>.geojson --a-name <name A> --b-box "<x0>,<y0>,<x1>,<y1>" --b-name <name B> \
    --out-dir results/region-de --work work
```

The test is punkst's (`conditional-de-region-pixel`: grid units of 20 µm per factor are the observations). It
writes the table per factor and gene (beta > 0: higher in B; the false discovery rate over all rows; `low_n` and
`absent_in` flags), the abundance of each factor in the two regions, a volcano figure with one panel per factor
(`--factors`, else the factors with most molecules) and its caption file, and a settings file with every threshold
used. `--screen` runs the quick screen instead: punkst `de-chisq` on the two regions' gene counts per factor
(fold_change > 1: higher in A); its p-values treat every molecule as independent, so it finds candidates only.
cartoagent's `de region`, `plot de` and `markers --compare` use this same code. The skill is `compare-conditions`.

## Two layers on the same molecules

`cartoagent_lite/crosstab.py` says which label of one layer goes with which label of another, inside each ROI or
box: a pixel model against the clusters of segmented cells, or two pixel models.

```bash
python3 cartoagent_lite/crosstab.py --dataset s3://<bucket>/<path>/catalog.yaml --a <cell model>-cell --b <model> \
    --rois <regions>.geojson --box "control=<x0>,<y0>,<x1>,<y1>" --out-dir results/crosstab --work work
```

The molecule file gives each molecule's cell id; the cluster of each cell is read with punkst from the cell model's
file of cells (the column `topK`) and joined on the cell id. It writes the crosstab table (joint mass, expected,
log2 observed over expected, the share of each row and column), with rows of their own for the molecules in no cell
and in a cell without a cluster; a summary per region with the agreement of the two layers (NMI, ARI); a heatmap
per region (PNG, PDF) with a caption file; and a settings file with the values used. For two pixel models punkst
joins the models itself (`punkst tile-op --prob-dot --prob-dot-paired`, punkst v0.1.6 or newer, one call per region,
no molecule table), and the table holds punkst's test of each pair: `log10p` and the log2 fold change `log2fc` (log2 of observed
over expected; a table written before 2026-12-03 calls it `log2or`). The
p-values rank the pairs; molecules are not independent observations, so they are far too small to quote.
`compare_models.py --spatial` rests on the same table. cartoagent's `crosstab`, `plot crosstab` and its cell-label join use this
same code. The skill is `compare-annotations`.

## Label groups, marker shares and Sankey flows

A groups table merges the many labels of each layer into a few named groups (immune, tubule, ...), the same for both
layers. `cartoagent_lite/groups.py <groups>.tsv --dataset ... --models <layer>,<layer>` checks one: it gives every
label its group and writes the table of them. `--groups <groups>.tsv` on `composition.py`, `crosstab.py` and
`marker_shares.py` then reports groups instead of labels, with the members of each group.

`cartoagent_lite/marker_shares.py` says where the molecules of marker genes go: for each gene set (given in a small
table of set, genes and the labels that should own them, or on the command line), the share of its molecules that
each label of a layer receives inside each ROI or box, with the share in the matching labels, a bar figure and its
caption file. `cartoagent_lite/sankey.py` draws a crosstab table as flows, the labels of one layer on the left and
those of the other on the right, one figure per region; it needs no punkst. The skill is `compare-annotations`.

## What a label is, and what it sits next to

`cartoagent_lite/programs.py --dataset ... --model <model>` lists every label of a model with its share of the
counts and its top marker genes, and writes the marker genes of chosen labels, from the small tables the Dataset
publishes. `cartoagent_lite/hosts.py` says where a factor's signal sits: which other factors lead the hexagons that
hold it (from the model's hexagon file), and which factors carry the counts of given genes. Neither needs punkst.

`cartoagent_lite/coloc.py --dataset ... --model <model> --rois <regions>.geojson [--focus K]` asks whether two
labels sit next to each other more often than chance, region by region: labels in different 2 µm pixels within a
distance are counted against a null fitted inside windows, with soft and with hard labels, for disks and rings. It
writes the tables, a plain dot figure of all labels with its caption file, a settings file with every value used
and, with `--focus`, the calls for one label. cartoagent's `coloc`, `coloc calls`, `plot neighbours`, `hosts` and
`markers` (published table) use this same code. The skill is `characterize-programs`.

`cartoagent_lite/shell_surface.py --dataset ... --model <model> --focal K,K --pair A,B --radii 10,20,50` answers
"what lies around this factor, and how far apart are these two" with punkst's own measurement (`punkst tile-op
--shell-surface`, read from the Dataset's molecule file over https, for the whole Sample or a box or ROIs). The
script counts nothing itself: it gives lengths in µm, turns punkst's pixels back into µm, adds factor names and
shares, and draws a plain figure per focal factor and per pair, each with a caption file, and a settings file.

`cartoagent_lite/gene_neighbours.py --dataset ... --genes <GENE>,<GENE> --rois <regions>.geojson --radii 5 10 20`
answers "which genes are found near this gene more often than expected". The pairs of molecules within each radius
are counted by punkst (`punkst cooccurrence --radii`, punkst v0.1.6 or newer) on the region of the Dataset's molecule
file; the script adds the pairs expected if the molecules around the gene were a random draw from all molecules of
the region, and the fold. A molecule is never paired with itself, and only pairs inside one of punkst's windows
(500 µm, starting at the corner of the region's box) are counted. It writes the table, one plain figure per focal
gene with its caption file, and a settings file. No test is run. `coloc.py` answers the same question for labels,
with a test; `shell_surface.py` describes what lies around a factor.

## Gradients along an axis

`cartoagent_lite/axis_profile.py --dataset ... --models <model>[,<cell model>-cell] --axis-file <axis>.geojson`
places the molecules near a line drawn through the tissue along it (position from the first vertex, distance from
the line, > 0 on the left of the direction of travel as CartoScope shows the tissue) and sums the labels and chosen
genes per bin: the profile tables, where each label's mass sits along the axis, the axis and its band as ROI files
to draw on a map, `--zones` as one ROI file per zone for `region_de.py` and `composition.py`, a plain figure with its
caption file and a settings file. The band and zone outlines are drawn with numpy (no shapely).
`cartoagent_lite/axis_trace.py options | pick` traces candidate axes through the hexagons of chosen factors and
writes the picked one as an axis file. cartoagent's `profile axis`, `profile axis-options`, `profile axis-pick` and
`plot profile` (its table helpers) use this same code. The skill is `gradient-profiles`.

`cartoagent_lite/distance_profile.py --dataset ... --genes G,G --structure-genes S,S --box ...` asks whether genes
of a host tissue change with the distance to many small structures of one region (acinar genes by the distance to
islets). The structures come from genes, from factors or from a file of outlines; the tissue around them is cut
into square bins; each gene is summed by distance band and tested for a trend, with a null that moves the
structures. It writes the band table with the counts behind it, the trend table, a map of the structures, a plain
figure, caption files and a settings file with every threshold (their defaults were tuned on pancreas islets). No
scipy: the image steps are numpy and the test is in `stat_tests.py`. cartoagent's `profile distance` uses this same
code. Whole Samples, cells as units and the meta-analysis across Samples stay in cartoagent.

`cartoagent_lite/edge_profile.py --dataset ... --models <model> --structure-file <outlines>.geojson --rois ...
--bins=-3:16:1` gives every molecule its distance to the nearest edge of a structure (below 0 inside) and sums the
labels per distance bin and per named zone. The structures are outlines of a file, or the places where chosen labels
or genes are dense. Shares of all labels are always written; `--exclude-labels` or `--within` adds shares of the kept
labels beside them. It writes tables, a map to check first, the structures as an outline file that can be corrected and
given back with `--structure-file`, one small panel per label, a caption and a settings file. It only sums (no test),
and it needs scipy. cartoagent's `profile edge` uses this same code and also counts hexagons and
cells.

## Naming all labels of a model

`cartoagent_lite/annotate_labels.py evidence --dataset ... --model <model> --organism <organism> --tissue "<tissue>"`
reads the model's published gene-by-label and marker tables and writes the evidence of every label (marker genes,
abundance, marker support, specificity) with the prompt an agent answers: cartloader's scheme for naming all labels
jointly (`annotate_scheme.py`, its prompt joint.v2). `annotate_labels.py apply <answer>.json` checks the answer
against the evidence (`annotate_review.py`) and writes the review and diff tables and a names table whose new rows
have the status `draft`; approved rows are never overwritten. `annotate_labels.py candidates` makes a list of
candidate labels for a tissue. No punkst, no molecules, no API call. cartoagent's `annotate evidence` and `annotate
apply` use this same code. The skill is `annotate-factors`. (The naming loop over regions and domains of a
tissue-domain run is `catalog.py`, `factor_catalog.py` and `annotview.py`, skill `spatial-annotation`.)

## The quick tissue-domain map

`cartoagent_lite/partition.py --dataset ... --model <model> --min-hex <N>` reads the hexagon file of a published
factor model (each hexagon once; no punkst) and cuts it into domains (connected hexagons with one leading factor
after a majority vote, above a size floor that the user gives, `--min-hex` or `--min-area-um2`) and classes (domains with a similar factor make-up). It writes the CartoScope
ROI file, a table per hexagon, the classes, the groups under the floor, a plain map with its caption file and a
settings file. The steps are those of `domains.py`; cartoagent's `domains partition` and `domains subfloor` use
this same code. The classes are not tested for stability: the three-layer map with its checks is the pipeline
(`tissue_domains.py`, on a server). The skill is `tissue-domains`.

## Views across Samples, and a whole section

`cartoagent_lite/sample_views.py windows --dataset <multi-sample dataset> --model <model> --factors K,K` finds, in
each Sample, the window where a program is strongest (on the model's hexagon file, no punkst), draws every window
at one scale with the layers of `overlay.py`, and puts them in one grid with the Sample names, one scale bar and one
legend, with a table of the windows. `sample_views.py overview` draws the whole section of one Sample at a coarse
scale from the factor picture or an image the Dataset publishes, with boxes as locators. The skill is
`spatial-maps`.

## The Samples of a Multi-sample dataset

`cartoagent_lite/samples.py` compares the Samples of a Multi-sample dataset from small published tables, with no
punkst, in seconds. One Sample is one observation.

```bash
python3 cartoagent_lite/samples.py sheet --dataset <multi-sample dataset id> --out results/samples/sheet.tsv
python3 cartoagent_lite/samples.py abundance --dataset <multi-sample dataset id> --model <model> \
    --sheet results/samples/sheet.tsv --order <control>,<disease>
python3 cartoagent_lite/samples.py profile --dataset <multi-sample dataset id> --model <model>
```

`sheet` writes a first Sample sheet (one row per Sample; the condition is the disease field of the CartoStore
index): a draft to check. `abundance` gives, for each factor of a model fitted on all Samples together, its share
of every Sample's molecules, and compares the groups of the Sample sheet: the fold of the group medians, a
rank-sum permutation p, a false discovery rate over the factors, the smallest p the design can give, a figure with
one dot per Sample, its caption file and a settings file. `profile` shows how much of each factor each Sample has
and which Sample is most like it, to spot an odd one. `cartoagent_lite/sample_de.py` tests which genes differ
between two groups of Samples within each factor, with one region per Sample (punkst's
`multi-conditional-de-pixel`); its observations are grid units, not Samples. The tests written in Python are in one
file, `cartoagent_lite/stat_tests.py` (numpy only). cartoagent's `da samples`, `samples profile`, `plot da` and
`de samples` use this same code. The skill is `compare-conditions`.

`cartoagent_lite/explained.py` says how much of the change of each gene between two regions, or two groups of Samples,
the label composition explains. It reads tables of genes by labels, predicts each gene from the label shares with one
gene profile per label (from the other Samples when there are several), and writes the log2 change, the predicted
change and the change left. `explained` = 1 - left² / change² is squared: half of a change left reads 75 %. No test is
made. cartoagent's `explained` uses this same code.

## Regions

`cartoagent_lite/regions.py` finds compact structures or hot spots where chosen factors dominate, with numpy alone
(no scipy, no shapely): punkst reads every molecule of the Sample once, the target factors' share is smoothed on a
4 µm grid, and the dense patches become CartoScope ROI files, a table, a review figure and, with `--bookmark`, the
settings of a Bookmark file:

```bash
python3 cartoagent_lite/regions.py detect --dataset s3://<bucket>/<path>/catalog.yaml --model <model> --factors-list
python3 cartoagent_lite/regions.py detect --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --factors <K,K> --shape blob --name <name> --out-dir results/<what> --bookmark
```

The factors must be given; every other value has a starting value for the shape, and the run prints every value it
used. punkst reads the molecules (section *punkst*). cartoagent detects with this same code and passes its own
outline step. The skill is `define-regions`.

## Maps

`cartoagent_lite/maps.py` draws a pixel map of a region of a deployed Dataset: the factors of one model, or up to 4
genes. The region is an ROI file or a box in the Catalog's µm. punkst reads only the tiles the box needs and draws
the map; the script adds the ROI outline and a scale bar, and writes the map, a small file that says where it sits
on the tissue (`<png>.json`), a legend table, and the map with its legend as one picture. With punkst v0.1.6 a gene
map, and a factor map of chosen factors without `--top-only`, is drawn straight from the Dataset's molecule file;
a factor map of every factor and a `--top-only` map read the molecule table of the box first. One printed line
says which.

```bash
python3 cartoagent_lite/maps.py factors \
    --dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml \
    --model t12-f48 --box 900,4000,1100,4200 --factors 13 --others '#404040' --name factor13
python3 cartoagent_lite/maps.py genes \
    --dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml \
    --genes PTPRC,CD3E --roi data/examples/igan_infiltrates/infiltrates.geojson --scale 2 --density-background
```

The first shows where factor 13 of the 48-factor model is in a 200 µm box, every other factor in dark grey. The
second draws two genes over every molecule in grey, one map per region of the ROI file. Results go to
`results/maps/`, working files to `work/`. cartoagent's `draw factors` and `draw genes` use the same pixel grid,
outline, scale bar and punkst commands, so the same box and scale give the same image in both when both read the
molecule table. A map drawn straight from the molecule file can differ in single pixels (0.05 to 0.5 % of them in
a box of a Xenium Sample): the table keeps positions with two decimals, which moves a molecule on a pixel edge
into the next pixel. Not drawn here yet:
a whole Sample, hexagons, single molecules, panels and turned maps. The skill is `spatial-maps`.

`cartoagent_lite/overlay.py` stacks several layers in one picture: an image of the tissue (DAPI, H&E), factors,
genes, cell boundaries and ROI outlines. `--layer` is given once per layer, the bottom layer first.

```bash
python3 cartoagent_lite/overlay.py \
    --dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml \
    --box 900,4000,1100,4200 --layer dapi --layer cells --layer genes:PTPRC+CD3E --name dapi-cells-genes
```

This draws the DAPI image, the cell boundaries over it and two genes as dots on top. Images keep the colours of
their tiles; punkst draws the factors and the genes; cell boundaries are read in Python. Auto mode (the default)
chooses opacity, line and dot styles and gene colours, and changes a factor colour that is too close to a stain.
It writes the stack (`<name>.overlay.png`, with `<png>.json`), a figure with the legend and a scale bar, a legend
table, and the caption as a separate Markdown file (`<name>.overlay.caption.md`).

Two more layers need no punkst: `hexagons:<model>` (the model's hexagons, each filled with the colour of its top
factor) and `cells,fill=cluster` (cells filled with the colour of their cluster). `--from` draws the view of a
Bookmark, as a Bookmark file or its settings file: the layers, colours, ROIs and area that CartoScope would show.

```bash
python3 cartoagent_lite/overlay.py --from data/examples/igan_infiltrates.bookmark.yaml --name infiltrates
```

## Cell outlines and hexagons

`cartoagent_lite/pmtiles_read.py` reads the polygon files of a deployed Dataset (cell outlines, the hexagons of a
factor model) with Python and numpy alone, over https, and only the tiles a region needs.

```bash
python3 cartoagent_lite/pmtiles_read.py show \
    s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/xeniumranger-boundaries.pmtiles
python3 cartoagent_lite/pmtiles_read.py polygons \
    s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/xeniumranger-boundaries.pmtiles \
    --box 700,3700,1200,4200 --out cells.tsv
```

The first prints what the file holds: its zoom levels, its bounds in µm and its attribute names. The second writes
one row per cell outline that touches the box, with its vertices. The table has the same bytes as the one
`pmpoint export-polygon --write-vertices` writes (`tests/test_pmtiles_read.py` compares it with stored tables). In Python, `cells()` gives one outline per cell and `hexagons()` one row per hexagon.
`xr_boundaries.py` (skill `cartoscope-xr-segmentation`) reads the cell outlines with it, and `domains.py` (the domain
partition) the hexagon table.

## Molecules inside ROIs

`roi_annotate.py` (the factor composition and the gene counts of each ROI) and `conditional.py` (the genes each
factor accounts for inside an ROI; skill `cartoscope-annotate-roi`) count the molecules of the Dataset's `genes_all.pmtiles` inside each ROI with one `punkst tiles2rois` call when punkst is v0.1.6 or newer (each ROI on its own: a molecule inside two ROIs counts in both). With a punkst v0.1.5, without punkst, or with `--transcript-cache` they read the molecules around the ROIs and count them in Python as before (`roi_annotate.py` then gives a molecule inside two ROIs to the first one only). One line `Counting: ...` says which way was used.

**Sums per region.** `composition.py` and `marker_shares.py` (pixel models, no `--groups`), `roi_annotate.py`, `conditional.py`, `dotplot.py --rois` and `region_names.py --genes molecules`
do not read molecules into Python at all when punkst is v0.1.6 or newer: one `punkst tiles2rois` call sums every
region by gene and by factor (`cartoagent_lite/roi_sums.py`), and `crosstab.py` and `compare_models.py --spatial`
have punkst join two pixel models (`tile-op --prob-dot --prob-dot-paired`). punkst decides which molecules are
inside a region: the corners and the molecules are placed on a 0.01 µm grid, a molecule on the outline is inside,
a hole is left out, and a molecule inside two regions counts in both. One known gap: punkst v0.1.6 leaves out a
molecule that lies exactly on the edge of a PMTiles tile, wherever it is in the region (on one public Dataset, 5 of
11,884 molecules of an 80 µm square); a region without a hole can therefore hold a few molecules fewer than the
molecule table gives. Without any punkst, `composition.py`, `marker_shares.py` and `region_names.py --genes
molecules` read the molecules with Python by the rule of `punkst tiles2rois` (with the same gap at tile edges), so
their sums are the molecules punkst v0.1.6 counts; `roi_annotate.py` and `conditional.py` read the molecule table instead (above).
With a punkst v0.1.5 they read the molecule table as below and say so in one line. The scripts that need each molecule
(`crosstab.py`, `composition.py` and `marker_shares.py` with a layer of cell clusters, `coloc.py`, `axis_profile.py`, and everything with `--groups`) read the molecule table. That reader (`punkst export-pmtiles`,
or Python in its place) cuts a region by its outer outline only and places corners and molecules on a 0.1 µm grid.
For a region with a hole it therefore also counts the molecules inside the hole, which is wrong: in one real
region the sums of punkst v0.1.6 counted 27,689 molecules and the molecule table (the same with any punkst) 31,845; the
27,689 of punkst v0.1.6 leave the hole out, as they should. `crosstab.py`, `composition.py` and `marker_shares.py` name a region with a hole in one warning line whenever they
read the molecule table, and so does every script that reads it because the punkst found is v0.1.5
(`compare_models.py --spatial` included). Without punkst, `crosstab.py` reads two pixel models with Python by the rule of `punkst tiles2rois`, so
it leaves the hole out. For a region without a hole the two counts differ only by
a few molecules on the outline or on a tile edge (up to about 0.5 % for a small region). `--allow-partial-labels` is the same on every route: the check looks at all the molecules of a region (in `marker_shares.py` too, not only those of the marker genes), and when fewer than half of them carry a label of a model (and at least 10 carry none) the script stops with one sentence, unless the option is given; the run then goes on, says so in a note and in its settings file. `gene_neighbours.py` does not rank or draw a gene with fewer molecules than `--min-molecules`; it gives that gene one table row marked "too few molecules".

**Saving the molecules of regions read again and again.** When several analyses will read the same large regions
(a composition, marker shares, the region test), `cartoagent_lite/cache_roi.py` saves their molecules once in the
working folder, `<work>/weighted-rois/` (`cartoagent_lite/roi_cache.py`). The copy is "weighted": each molecule keeps
the factors each model gives it with their probabilities, so it counts toward each factor by its probability, as
when it is read from the Dataset. One analysis alone is faster without it. It needs punkst v0.1.6.

```bash
python3 cartoagent_lite/cache_roi.py \
    --dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml \
    --models t12-f48 --rois data/examples/igan_infiltrates/infiltrates.geojson --work work
```

`composition.py`, `marker_shares.py`, `dotplot.py --rois` and `region_de.py` then read the copy by themselves when the working folder, the outlines, the models (in the same order) and the
punkst program are the same and the molecule file has not changed (one small web request per run checks it); a run of
`composition.py`, `marker_shares.py` or `region_de.py` that reads it says so in its printed line, and `composition.py` and
`region_de.py` in their settings file too (`dotplot.py --rois` reads it without a line). The
copy holds a box around each outline, 1 µm wider, and the reading script decides which molecules are inside, so
the numbers are the same with and without it. `--refresh` saves a new copy; deleting `<work>/weighted-rois/` is
always safe. The skill `compare-conditions` has the options.

punkst v0.1.5 or newer is used. Where no working punkst can be had (the release has no build for this machine, the
download fails, or the punkst found is older or does not run), the scripts that only need the molecules of a small
region read them with Python instead (`cartoagent_lite/molecules.py`, `pmtiles_read.molecule_table`): `roi_annotate.py`,
`conditional.py`, `composition.py`, `crosstab.py`, `marker_shares.py`, `coloc.py`, `axis_profile.py` and
`region_names.py --genes molecules`. One line of the log says that the slower Python reader is used and why. It
keeps the molecules punkst keeps (`punkst export-pmtiles` cuts a region on a 0.1 µm grid and counts a molecule on
the outline as inside; the Python reader follows the same rule for a molecule table, and the rule of `punkst
tiles2rois` for the sums per region), so the results are the same. A path given with `--punkst` that is
not a program is still a stop. The scripts that need punkst to draw a map or to run a test (`maps.py`, `overlay.py`,
`regions.py`, `region_de.py`, `sample_de.py`, `dotplot.py --rois`) stop with one sentence, as before.

No script calls pmpoint any more. The old option `--pmpoint-bin` is accepted and ignored with a note, and a molecule
table kept with `--transcript-cache` by an earlier version is still read. The counts are those of the pmpoint days
except for molecules within 0.01 µm of an ROI outline: pmpoint wrote every y 0.0093 µm too far south.
The script that measured the differences, `scripts/compare_roi_annotation.py`, is kept with the development files
(section *Layout*).

## punkst

punkst is the one program outside Python that the scripts may need: it reads the molecules of a Dataset over https
and draws maps. The skills `define-regions`, `spatial-maps` and `marker-dotplot` (inside ROIs) need it, and
`cartoscope-annotate-roi` uses it for its counts inside ROIs. A script
looks for it in this order (`cartoagent_lite/punkst_run.py`):

1. the option `--punkst PATH`;
2. the variable `CARTOAGENT_PUNKST` (cartoagent reads the same name; the older `CARTOAGENT_LITE_PUNKST` is still
   read after it);
3. an earlier download of this release in the working folder, `<work>/punkst/bin/punkst`;
4. `punkst` on `PATH`;
5. a download: the release build for this machine, fetched into `<work>/punkst/` and used only when it matches the
   release's `SHA256SUMS` (`<work>/punkst/RELEASE.txt` then says which release and file it is);
6. when the release has no build for this machine, a script that needs punkst to draw or to test stops with one
   sentence (install punkst and set `CARTOAGENT_PUNKST` to it), and a script that only counts the molecules of
   regions reads them with Python (*Molecules inside ROIs*, above).

The download is [punkst v0.1.6](https://github.com/Yichen-Si/punkst/releases/tag/v0.1.6) (2026-12-03). It reads
files over https behind a proxy (it uses the certificate bundle named by `SSL_CERT_FILE` or `CURL_CA_BUNDLE`, and
says why a read failed; since v0.1.4). punkst v0.1.5 or newer is needed: a script stops with one sentence when the
punkst it found is older. Three things need v0.1.6: the sums per region in one call (`tiles2rois`), punkst's test
of two models (`tile-op --prob-dot --prob-dot-paired`) and gene neighbours (`cooccurrence --radii`). A script tells
the two apart by one option of the sub-command's `--help`; with v0.1.5 the first two fall back to the molecule
table with one line, and `gene_neighbours.py` stops with one sentence. It has builds for Linux x86_64 (glibc 2.17 or newer) and for
macOS (arm64 and x86_64); on Windows punkst must be installed. A
release that adds files named `punkst-<version>-macos-arm64.tar.gz` or `punkst-<version>-windows-x86_64.zip` is
used with no change of the code. To use another release, set `CARTOAGENT_LITE_PUNKST_RELEASE` to the web folder of
its files (the release's download address, such as
`https://github.com/Yichen-Si/punkst/releases/download/<tag>`).

punkst has no version option, so a script asks the punkst it found for the sub-commands it needs and stops with
one sentence when one is missing ("too old"). Inside cartoagent nothing is ever downloaded: cartoagent looks for
punkst in `CARTOAGENT_PUNKST`, then in its checkout (`extern/punkst/bin/punkst`), then on `PATH`, and stops when
there is none.

## How it relates to cartoagent

cartoagent is a separate installed package, for a laptop or an HPC server. It holds
cartoagent-lite as a git submodule and adds model fits, pipelines, Runbooks, notebooks and reports. A skill both
packages have is kept once, here; cartoagent copies it and adds its own commands page.

## Licence and author

MIT (`LICENSE`), the same licence as cartoagent. Primary author: ChangHee Lee.

Some code comes from other projects under the MIT licence (cartloader's naming scheme and prompt texts in
`cartoagent_lite/annotate_scheme.py`, and earlier analysis code by ChangHee Lee, not distributed); their copyright notices are in
`THIRD_PARTY_NOTICES.md`. punkst, which cartoagent-lite downloads or finds when a step needs it, is not part of this
package and has its own licence, CC BY-NC 4.0: it is for non-commercial use only (`THIRD_PARTY_NOTICES.md`).

