---
name: catalog-survey
description: >
  Survey the whole CartoStore catalog for tissues that have comparable Datasets on two or more technologies, with
  every rule a visible setting and a reason per Dataset. Use for "which tissues can be compared across
  platforms", "survey the catalog".
---

<!-- This file is kept in cartoagent-lite (skills/catalog-survey/). -->

# Survey the catalog: which tissues have two or more technologies

This skill answers one question about the whole of CartoStore: **which tissues have comparable Datasets on two or
more technologies?** It reads the index of all Datasets, decides for each one whether it can take part, groups the
ones that can, and ranks the groups. The result is a list of sets (one tissue, one stage, one group of organisms)
with the Datasets of each. A set is where a comparison between platforms can start (skill
`cross-platform-benchmark`).

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. Python alone; no punkst.

**What it does not do.** It draws no page of its own (the session's results are handed over as the agent's
instructions say: in cartoagent-lite one summary page and one ZIP, skill `present-results`), publishes nothing and
makes no git commit. It does not look at the tissue itself: it reads names and numbers.

## Every rule is a setting

No rule is hidden in the code. All of them are in one settings file that ships with cartoagent-lite, and
[reference/rules.md](reference/rules.md) states each rule in one sentence with its shipped value. Read that page
before you explain a result to the user.

- To change a rule, copy the settings file, edit the copy and give it to the script (commands page). A key in the
  user's file replaces the same key of the shipped file.
- Every run writes the settings it used beside its tables.
- Every Dataset gets a decision (included or excluded) and one sentence that says why.

## 1 · Run the survey

Run it once for the whole catalog (commands page). The first run reads the gene count file of every Dataset, a few
at a time; later runs read them from the working folder. A read that fails is one line, and that Dataset is kept
with the number of genes the index states.

## 2 · Read the result with the user

Show the ranked sets first: tissue, stage, organisms, the number of technologies and their names. Then, for the
sets the user cares about, show the Datasets with their full Catalog addresses.

- **Say what was left out and why.** The counts per reason are at the top of the summary. Cancer and tumour
  samples, protein-only platforms and organisms outside the two groups are excluded by rule.
- **A technology is a platform, its chemistry and its preparation.** Two preparations of one platform (fresh
  frozen and FFPE) count as two. A Dataset whose preparation is not stated adds no technology.
- **Organisms are compared only inside one group:** human with other primates, mouse with rat and other rodents.
  The two groups are never put in one set.
- **The ranking is a help, not a verdict.** It counts technologies first; the other criteria only break ties.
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

Ask the user before you change a rule; say which sets it would change. Typical requests:

- keep diseased samples out: add the disease words to the cancer list, or filter the table afterwards;
- merge two tissue names: add a line to the tissue mapping;
- ask for three technologies: raise the minimum;
- a platform with two chemistries: add a chemistry rule.

Run the survey again with the user's file and compare the two lists of sets.
