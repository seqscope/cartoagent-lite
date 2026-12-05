# Your request comes first

What you ask for decides. The skills of cartoagent-lite have [defaults](../reference/glossary.md#default): values
they use where your request says nothing. A default never removes or changes what you asked for, and the agent
never makes a rule stricter than it is written. This page says what a default is, which ones you will most often
want to change, and how to read the list "Rules applied" that comes with your results.

## What a default is, and why there are some

A short request leaves many choices open. "Compare platforms on human colon" does not say whether diseased
samples count, how many technologies a figure needs, or which regions to show. A skill fills each open choice with
a default, so that a short request still gives a result.

Three things hold for every default:

- **It applies only where you said nothing.** When your request states a rule, your rule is used, also when it
  says something else than the default.
- **The agent tells you which defaults it applies.** In a session where you are talking to it, it says so in a few
  lines before it starts, with how to state another. In a run that does not stop for you, it writes them into its
  notes, and you find them on the summary page under "Rules applied".
- **A default never reshapes what you asked for.** When a default would leave out something you named (a diseased
  sample, a tissue, a technology), the agent says so and follows your request.

The agent follows these rules from its instructions,
[AGENTS.md](https://github.com/seqscope/cartoagent-lite/blob/main/AGENTS.md).

## Defaults in an everyday request

Most requests are small: a map, a dot plot, a region. They have defaults too. These three come from the worked
examples; each was a choice the agent made because the request left it open, and each has a sentence that
settles it.

| What the request left open | What the agent chose | To state your own |
|---|---|---|
| Which model ([a map of genes and factors](../examples/map-genes.md)) | The smallest factor model, `t18-f12`, for an overview | "Use the model t18-f24." |
| Which piece of tissue (the same example) | A field it chose by eye on a picture of the whole section | "Draw the box x 2700 to 4700 µm, y 2100 to 3200 µm." |
| Which genes ([marker genes as a dot plot](../examples/marker-genes.md)) | Two genes per factor, taken by the script from the Dataset's marker table | "Draw the dot plot with my genes, in this order: UMOD, AQP2, SLC4A1." |

The same holds for any choice you care about: say it in the request, and it is no longer a default. The agent
names the choices it made in its answer, so you can see which ones to state next time.

## Defaults when technologies are compared

These defaults belong to the skills [catalog-survey](../skills/catalog-survey.md) and
[cross-platform-benchmark](../skills/cross-platform-benchmark.md), which compare technologies across the
catalog. They matter more than the everyday ones, because they decide which Datasets are used at all. Each
section says what the default does and gives a sentence you can add to your request to state another rule.

### Cancer and tumour samples are left out of the survey

The survey of the catalog leaves out cancer and tumour samples, and data of protein only. To keep them:

```text title="Type this as part of a request"
Keep cancer and tumour samples in the survey.
```

### Only normal samples are panels

In a comparison figure, only a normal sample is a panel. A diseased, injured, inflamed, reactive or mutant sample
stays in the survey's tables, but it is not drawn. To draw diseased samples beside normal ones:

```text title="Type this as part of a request"
Show the diseased samples beside the normal ones, and label every panel with its condition.
```

### A figure needs at least three technologies

A figure that compares technologies needs at least three of them. A tissue with fewer gets one line that says
why, and no figure. To change the number:

```text title="Type this as part of a request"
Two technologies are enough for a figure.
```

Naming two technologies does the same: "on Xenium and on Visium HD" gives a figure of two panels.

### One figure per tissue, with all regions together

One figure shows all the regions of a tissue together. To get one figure for each region:

```text title="Type this as part of a request"
Make one figure for each region instead of one figure with all regions together.
```

### A stage that is not stated is taken as adult

Most Dataset names do not state the age of the sample. Such a Dataset is put with the adult ones, and its panel is
marked "stage not stated". To keep them apart:

```text title="Type this as part of a request"
Keep the Datasets whose stage is not stated apart from the adult ones.
```

### Part sections count

A section of one part of the organ (a hippocampus, an olfactory bulb) can be a panel when it holds the regions of
the figure. To use whole organs only:

```text title="Type this as part of a request"
Use sections of the whole organ only.
```

### Other defaults

The two skills list more: one Dataset per technology, at least two regions, at most five genes, one gene per
region, human and mouse never in one figure, embryonic sections only of one day. You do not need to look them
up. Ask the agent:

```text title="Type this as part of a request"
Before you start, list the defaults you will apply to my request, and how I can change each one.
```

## The list "Rules applied"

When rules decided which Datasets were used (a survey of the catalog, a comparison across technologies), the
summary page has a block "Rules applied" right under the answer. It has one line per rule: the rule, which kind
of rule it is, and how many Datasets it left out. There are three kinds:

- **Your request.** A rule you stated. It is yours also when it says the same as a default.
- **A default.** A rule that applied because you said nothing. The line says how to state another.
- **Always kept.** A rule without which the comparison is not sound: the same genes on every panel, one field size
  for all panels, one dot size and opacity per gene, a scale bar on every panel. They are not defaults: a picture
  that breaks one is not a comparison (see the last section of this page).

This is the list from the run of the request with two named technologies on human kidney
([the example](../examples/cross-platform.md)), as its summary page shows it:

> - Normal human kidney (the user's request): left out 4 Datasets (3 IgA nephropathy, 1 cancer) and 1 rhesus Dataset.
> - Xenium and Visium HD only, two panels (the user's request; the default of at least 3 technologies gave way to it): left out 2 Datasets of another platform (Singular G4X).
> - The three regions the user named, all kept (the user's request; the default of at least 2 regions was set to 3): left out 0 Datasets.
> - One Dataset per technology, one of each group of likely copies (a default; ask for sections side by side to change it): left out 2 Xenium Datasets that have the same molecule count as the one used.
> - One gene and one colour per region, at most 5 genes (a default; ask for two genes of a region to change it): left out 0 Datasets.
> - The same genes on every panel, one field size, one dot size and opacity per gene, a scale bar on every panel (always kept): left out 0 Datasets; it ruled out NPHS2 and SLC12A1 as genes, which the Xenium panel lacks.

Read it this way: the first three lines are what you asked for; the fourth and fifth are defaults, each with how to
change it; the last is always kept, and it is the reason the usual podocyte gene could not be used for the
glomerulus.

**Check the list against your request.** Read your request again line by line. Every rule you wrote should be
there as "the user's request". A default you did not want is the one to state in your next request.

**The counts.** "Left out" counts Datasets that a rule took out. The survey also counts Datasets that were kept but
are not panels, and Datasets that were only marked (taken as adult, marked as a likely copy). The agent reports
only the first as "left out", and never adds the three together.

## When the agent should not be stricter than you wrote

A default can be stricter than your rule without your noticing. In the whole-catalog trial the agent found three
places where the survey's own settings were stricter than the request, and said so; keeping the doubtful samples
is what let one more tissue qualify. The page
[A whole-catalog benchmark](../examples/catalog-benchmark.md#the-survey) has the details.

To ask for this in any request, add:

```text title="Type this as part of a request"
My rules are stated here in full. Where a skill, its settings file or a default of a script says something else, my rule wins: tell me every place where they differed. Do not make any rule stricter than it is written. When a Dataset is doubtful under a rule, keep it and say what the doubt is.
```

The agent is told the same by its instructions; saying it makes the list of differences part of what you get
back.

## When your request and good practice disagree

The agent does what you asked, also when it would advise otherwise, and it says its advice. Two cases differ:

- **A rule that is always kept.** A request that would break one (another gene on one panel, a larger field for
  one technology) does not give a comparison. The agent says so before it draws and offers the nearest figure that
  keeps the rule. If you still want the picture, it draws it, and the caption begins by saying that it is not a
  comparison.
- **What a figure can show.** With two panels, a difference between the technologies cannot be told from a
  difference between the two samples. The agent draws the figure you asked for and adds one sentence on what it
  can and cannot show.
