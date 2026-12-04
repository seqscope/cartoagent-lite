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
each, and for every set whether it meets the figure rule (column `meets_figure_rule`) and, if not, why. When the
user did not say which figures they want, a set that meets it goes on to a figure (skill
`cross-platform-benchmark`), starting from the Datasets that count for the rule (column `counts_for_figure` of
`survey.tsv`), and a set with two or more technologies that fails it gets one line with the reason. A figure the
user asked for by name (two technologies, diseased beside normal) is made from the set's table all the same.

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. Python alone; no punkst.

**What it does not do.** It draws no page of its own (the session's results are handed over as the agent's
instructions say: in cartoagent-lite one summary page and one ZIP, skill `present-results`), publishes nothing and
makes no git commit. It does not look at the tissue itself: it reads names and numbers.

## The user's request comes first

The settings file `data/catalog_survey.yaml` is a list of defaults, **not the user's choice**. A default applies
only where the user said nothing. A rule the user's prompt states is applied as written and wins over the
default: the table *How a prompt states a rule* of the rules page gives the option or the setting for each.

- **Never make a rule stricter than the user wrote it.** Do not add words for partial sections, evidence for a
  stage, or finer technology names (a chemistry version, say) of your own, unless the user asks for them.
- **Keep a doubtful Dataset and say the doubt.** A label that may be wrong, a stage that is not stated, a section
  that may not hold the regions: keep the Dataset and name the doubt beside it. Leave a Dataset out only by a rule.
- **A default never removes or reshapes what the user asked for.** When a default would leave out something the
  user named (a diseased sample, a tissue, a technology), say so before you run and apply the user's rule.

## Before you start: say which defaults you apply

Before the run, tell the user in a few lines which defaults apply to their request and how to state another.
Then go on: wait only when the request is unclear. The defaults a user most often wants changed:

| Default | Setting (the rules page gives the option) |
|---|---|
| Cancer and tumour samples, and protein-only data, are left out | `exclude` |
| Only a normal sample counts for a figure; a diseased one stays in its set | `ranking.normal_disease` |
| A section of one part of the organ (a hippocampus, an olfactory bulb) counts for a figure, as a panel where it holds the regions | `figure_rule.whole_organ_only` |
| A Dataset whose name states no stage is taken as adult, and its panel is marked "stage not stated" | `stage_not_stated_grouped_with` |
| A figure needs at least three technologies | `figure_rule.minimum_technologies` |
| A figure needs a set whose sections a person judged to show the same region | `figure_rule.same_region` |
| Embryonic and fetal sections are compared only within one day | `figure_rule.one_day_stages` |

After the run, copy the table *Rules applied* of the summary into the session's notes file, under the heading
`## Rules applied` (skill `present-results`): each rule, where its value came from, and its numbers of Datasets.
The table has three numbers per rule, and they mean different things: left out of the survey; kept in the set but
with no figure by this rule; kept and only marked (renamed, taken as adult, marked as a likely copy). Write only
the first as "left out", and never add the three together. The table says, value by value,
where each value was set, not who wanted it: a rule the user stated is listed as "the user's request" also when its value equals the
default, so compare each line with the request. A rule the user did not state is listed as "a default".

## Every rule is a setting

No rule is hidden in the code. All of them are in the settings file `data/catalog_survey.yaml` of the
cartoagent-lite folder, and [reference/rules.md](reference/rules.md) states each rule in one sentence with its
value there. Read that page before you explain a result to the user.

- A rule the user's prompt states is set as the rules page says (*How a prompt states a rule*): an option of the
  script, or a key of a settings file of the user's own (a key of that file replaces the same key of the settings
  file).
- For each rule the prompt does not state, the default applies: say which ones you used.
- Every run writes the settings it used beside its tables, and a table of the rules applied: each rule, its
  value, where it came from (the settings file, an option, or the user's own settings file) and how many Datasets
  it left out, kept with no figure, or kept and only marked.
- Every Dataset gets a decision (included or excluded) and one sentence that says why; every set says whether it
  meets the figure rule and, if not, which part it fails.

## 1 · Run the survey

Run it once for the whole catalog (commands page). The first run reads the gene count file of every Dataset, a few
at a time; later runs read them from the working folder. A read that fails is one line, and that Dataset is kept
with the number of genes the index states.

## 2 · Read the result with the user

Start with the few lines at the top of the summary: how many sets have the minimum number of technologies, which
sets meet the figure rule (with the technologies, and the day, that count), and why each of the others does not.
Then the rules applied. Then show the ranked sets: tissue, stage, organisms, the number of technologies and their
names. Then, for the sets the user cares about, show the Datasets with their full Catalog addresses.

- **Which sets can give a figure is decided from the tables.** A set meets the figure rule when enough
  technologies each have a normal sample (counted per technology), its "same region" judgement is one that passes,
  and, for embryonic and fetal sets, the Datasets counted are of one day:
  sections of different days are not comparable. A section of one part of the organ counts unless the user asked
  for whole organs only. The numbers are those of the run (rules page). A set that fails gets one line with the
  reason, and no figure unless the user asked for one of that set.
- **The Datasets that count are where the panels start from.** For a set that meets the rule, the panels come
  from its Datasets whose `counts_for_figure` starts with yes (listed in `figure_datasets` of `survey_sets.tsv`; in an
  embryonic or fetal set, those of `figure_day` only). After "yes:" it names what to keep in mind: the part of the
  organ a section holds (it is a panel where it holds the regions of the figure, which its overview shows), and a
  stage that is not stated (mark the panel so). A diseased Dataset or a Dataset of another day stays in the set's
  table, with the reason it does not count; it becomes a panel when the user asks for it (diseased beside normal,
  several days).
- **Say what was left out and why.** The table of the rules applied gives, for each rule, how many Datasets it
  left out, how many it kept with no figure and how many it kept and only marked, and whether its value is a
  default or the user's. A Dataset that a rule only marked (a stage not stated, a likely copy) was not left out.
- **A technology is a platform, its chemistry and its preparation, as the survey names them.** Two preparations of
  one platform (fresh frozen and FFPE) count as two. A Dataset whose preparation is not stated adds no technology.
  Do not split a technology further unless the user asks.
- **Organisms are compared only inside one group.** The groups of the settings file are
  human with other primates, mouse with rat and other rodents. Two groups are never put in one set.
- **The ranking is a help, not a verdict.** It orders the sets; it does not decide which can give a figure.
- **Name the technologies that only a part of the organ gives.** A set lists them (sections of one part only);
  for a figure, check on the overview that such a section holds the regions, and keep it when it does.

## 3 · Check before you rely on a set

The survey reads labels. Labels can be wrong.

- **Check that each section is the tissue its label says.** Look at its top genes and at an overview before you
  choose it. A section labelled as one organ can hold a neighbouring one.
- **Check labels that contradict each other.** A Dataset whose id says cancer while its name says normal is
  excluded with the reason "label conflict". Tell the user about each one.
- **"Same region" is a person's judgement.** It is kept in the settings, one line per set, and a set nobody
  looked at is "not judged". After the user has looked at the sections of a set, add or change its line in their
  own settings file.
- **A stage that is not stated is taken as adult.** Most names state none. Such Datasets are put with the adult
  ones and marked "stage not stated"; say so under their panels. Do not look for a published age unless the user
  asks. A day after birth in a rodent name ("day 5", "P7") puts the Dataset in a postnatal set; a day after a
  treatment, of an organoid or of a culture is not an age. The stage is read from words, so read the reason of
  each Dataset you use: it names the text that gave the stage.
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

- a figure needs three, or four, technologies with a normal sample: the figure minimum;
- only sections of the whole organ may be panels: the whole-organ setting of the figure rule;
- a set judged "partly" may give a figure too: the "same region" values that pass;
- a disease value such as "reactive" counts as normal, or diseased beside normal: the disease values of a normal
  sample;
- embryos of different days may be compared after all: the stages that must be of one day (none);
- Datasets with no stated stage in sets of their own: the stage they are put with (empty);
- merge two tissue names: add a line to the tissue mapping;
- list only sets with three technologies: raise the survey's minimum;
- a platform with two chemistries: add a chemistry rule.

Run the survey again with the new values and compare the two lists of sets.
