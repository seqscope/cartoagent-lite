---
name: catalog-survey
description: >
  Survey the CartoStore catalog for tissues with Datasets on two or more technologies, and which sets can give a
  figure on three or more; every rule a visible setting. Use for "which tissues can be compared across
  platforms", "survey the catalog".
---

<!-- This file is kept in cartoagent-lite (skills/catalog-survey/). -->

# Survey the catalog: which tissues have several technologies, and which sets can give a figure

This skill answers two questions about the whole of CartoStore: **which tissues have comparable Datasets on two
or more technologies, and which of these sets can give a figure of the same regions on several technologies?** It
reads the index of all Datasets, decides for each one whether it can take part, groups the ones that can, and
ranks the groups. The result is a list of sets (one tissue, one stage, one group of organisms) with the Datasets of
each, and for every set whether it meets the figure rule (column `meets_figure_rule`) and, if not, why. Only a set
that meets it goes on to a figure (skill `cross-platform-benchmark`), and only with the Datasets that count for the
rule (column `counts_for_figure` of `survey.tsv`); a set with two or more technologies that fails it gets one line
with the reason.

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. Python alone; no punkst.

**What it does not do.** It draws no page of its own (the session's results are handed over as the agent's
instructions say: in cartoagent-lite one summary page and one ZIP, skill `present-results`), publishes nothing and
makes no git commit. It does not look at the tissue itself: it reads names and numbers.

## Every rule is a setting

No rule is hidden in the code. All of them are in the settings file `data/catalog_survey.yaml` of the
cartoagent-lite folder, and [reference/rules.md](reference/rules.md) states each rule in one sentence with its
value there. Read that page before you explain a result to the user.

- **The values of the settings file are a starting point, not the user's choice.** A rule the user's prompt states
  is applied as written: the table *How a prompt states a rule* of the rules page gives, for each rule, the option
  of the script or the key of a settings file of the user's own (a key of that file replaces the same key of the
  settings file).
- For each rule the prompt does not state, the value of the settings file applies: say which ones you used.
- Every run writes the settings it used beside its tables, and its summary names the options it was given.
- Every Dataset gets a decision (included or excluded) and one sentence that says why; every set says whether it
  meets the figure rule and, if not, which part it fails.

## 1 · Run the survey

Run it once for the whole catalog (commands page). The first run reads the gene count file of every Dataset, a few
at a time; later runs read them from the working folder. A read that fails is one line, and that Dataset is kept
with the number of genes the index states.

## 2 · Read the result with the user

Start with the few lines at the top of the summary: how many sets have the minimum number of technologies, which
sets meet the figure rule (with the technologies, and the day, that count), and why each of the others does not. Then show the ranked sets: tissue, stage, organisms,
the number of technologies and their names. Then, for the sets the user cares about, show the Datasets with their
full Catalog addresses.

- **Which sets can give a figure is decided from the tables.** A set meets the figure rule when enough
  technologies each have a normal sample that is a section of the whole organ (counted per technology: one
  technology must have both), its "same region" judgement is one that passes, and, for embryonic and fetal sets,
  the Datasets counted are of one day: sections of different days are not comparable. The numbers are those of
  the run (rules page). A set that fails gets one line with the reason, and no figure.
- **Only the Datasets that count can be panels.** For a set that meets the rule, the panels come from its
  Datasets with `counts_for_figure` yes (listed in `figure_datasets` of `survey_sets.tsv`; in an embryonic or
  fetal set, those of `figure_day` only). A diseased Dataset, a section of one part of the organ, or a Dataset of
  another day stays in the set's table, with the reason it does not count.
- **Say what was left out and why.** The counts per reason are at the top of the summary. Cancer and tumour
  samples, protein-only platforms and organisms outside the groups of the settings file are excluded.
- **A technology is a platform, its chemistry and its preparation.** Two preparations of one platform (fresh
  frozen and FFPE) count as two. A Dataset whose preparation is not stated adds no technology.
- **Organisms are compared only inside one group.** The groups of the settings file are
  human with other primates, mouse with rat and other rodents. Two groups are never put in one set.
- **The ranking is a help, not a verdict.** It orders the sets; it does not decide which can give a figure.
- **Give both counts of technologies** when they differ: all technologies, and those with a section of the whole
  organ. A section that holds one part only (an olfactory bulb, a hippocampus crop) stays in the set but is not
  counted in the second number; name the technologies that only such sections give.

## 3 · Check before you rely on a set

The survey reads labels. Labels can be wrong.

- **Check that each section is the tissue its label says.** Look at its top genes and at an overview before you
  choose it. A section labelled as one organ can hold a neighbouring one.
- **Check labels that contradict each other.** A Dataset whose id says cancer while its name says normal is
  excluded with the reason "label conflict". Tell the user about each one.
- **"Same region" is a person's judgement.** It is kept in the settings, one line per set, and a set nobody
  looked at is "not judged". After the user has looked at the sections of a set, add or change its line in their
  own settings file.
- **A stage that is not stated is not a stage.** Most names state none. Such Datasets are put with the adult ones
  so that the sets hold together, and they are marked "not stated". Before you rely on one, look at its source
  for its age, and say "stage not stated" when you show it. A day after birth in a rodent name ("day 5", "P7") puts
  the Dataset in a postnatal set; a day after a treatment, of an organoid or of a culture is not an age. The
  stage is read from words, so read the reason of each Dataset you use: it names the text that gave the stage.
- **Likely duplicate deposits are marked, not dropped.** Datasets of one platform, organism and tissue with the
  same number of genes and of molecules are likely one section deposited twice, or Samples of one Multi-sample
  dataset that share their gene counts. Use one of them per technology, or show that they differ.
- **One Dataset can hold several sections** (serial sections, tissue microarrays). The survey counts it once.
- **A new platform or a new way of naming a preparation** is not known to the rules until someone adds it. When a
  technology label looks wrong, show the Dataset's name and id and propose the change to the settings.

## 4 · Changing a rule

A rule the user's prompt states needs no further question: set it (rules page, *How a prompt states a rule*) and
say so in the summary. Ask the user before you change a rule they did not state; say which sets it would change.
Typical requests:

- a figure needs three, or four, technologies with a normal section of the whole organ: the figure minimum;
- a set judged "partly" may give a figure too: the "same region" values that pass;
- a disease value such as "reactive" counts as normal: the disease values of a normal sample;
- embryos of different days may be compared after all: the stages that must be of one day (none);
- keep diseased samples out of the sets: add the disease words to the cancer list, or filter the table afterwards;
- merge two tissue names: add a line to the tissue mapping;
- list only sets with three technologies: raise the survey's minimum;
- a platform with two chemistries: add a chemistry rule.

Run the survey again with the new values and compare the two lists of sets.
