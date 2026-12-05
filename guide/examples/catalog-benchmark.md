# Example: a whole-catalog benchmark

This example asks one large question of the whole of CartoStore: **which tissues can show the same named regions
on three or more technologies, and what does each such figure look like?** It uses three skills one after the
other: [catalog-survey](../skills/catalog-survey.md) to read the catalog, [cross-platform-benchmark](../skills/cross-platform-benchmark.md)
to draw one figure per tissue, and [present-results](../skills/present-results.md) to hand everything over.

!!! warning "An advanced request"
    Start with a smaller example if you are new: [the same regions on several technologies](cross-platform.md)
    draws one such figure for Datasets you name.

    Run as written: no. The wording below was revised after one trial and has not been run in its present form.
    The trial ran an earlier wording, drew two of the nine tissues that qualified, and took about 40 minutes. A
    run of all nine tissues was not made, so its time is not known.

A request of this size works best when it states its rules in full. Every rule left out is filled in with a
default, and over hundreds of Datasets a default you did not expect changes which tissues get a figure. The
request below states every rule.

## What you type

The request is long on purpose: 17 rules in three stages. It is folded here; open it, copy it, and change the
rules you want to state differently.

??? example "The full request"
    ```text title="Type this"
    Use cartoagent-lite. Survey every Dataset in CartoStore and make one cross-platform figure for each tissue where the same regions can be shown on at least three technologies. The figures are candidates for display items in a paper: I want one informative figure per tissue, each showing the same named regions, with their well-known marker genes, on as many technologies as hold them. A tissue without such a figure gets one line, not a figure.

    Read first: the skills catalog-survey, cross-platform-benchmark and present-results.

    Work in one results folder, with numbered steps, and tell me its path. Upload nothing, publish nothing, commit nothing.

    My rules are stated here in full. Where the survey's settings file, a skill or a default of a script says something else, my rule wins: set it with the script's option or with a settings file of your own, and tell me every place where they differed. Do not make any rule stricter than it is written. When a Dataset is doubtful under a rule, keep it and say what the doubt is. Do not wrap a script of cartoagent-lite in a script of your own; if an option is missing, say so.

    Stage 1 - Survey (skill catalog-survey)
    Run the survey over the whole catalog with these rules:
    1. Leave out cancer and tumour samples and protein-only data. Keep a Dataset with RNA and protein for its RNA part.
    2. Only normal samples can be panels: not diseased, injured, inflamed, reactive, treated or mutant. A Dataset whose disease field mixes normal with something else, or whose labels contradict each other, is doubtful: list it, and use it only if its technology has no clearly normal Dataset.
    3. A section can be a panel when it holds the regions of the figure, whether it is a whole organ or a part of it (a hippocampus section is a good panel for a hippocampus figure). Do not leave a Dataset out because its section is partial, a core, a strip or a capture area.
    4. Merge tissue names of one organ (hippocampus, cortex, cerebellum, olfactory bulb and forebrain become brain).
    5. Group human with other primates, and mouse with rat and other rodents. Never put the two groups in one figure. Inside a group prefer one species (mouse over rat) and say so when a panel is another species.
    6. One stage per figure. Where a Dataset's name states no stage, take it as adult unless its name, its genes or its anatomy say otherwise, and mark such panels "stage not stated". Do not ask for a published source of the age. Embryonic or fetal sections only when they are of the same day.
    7. A technology is a platform with its chemistry and its preparation, as the survey names them (fresh frozen and FFPE are two technologies). Do not split technologies further. A Dataset whose preparation is not stated is not a technology of its own when its platform has Datasets with a stated preparation. Use one Dataset per technology, and one of any likely copies or crops of the same deposit.
    8. A tissue qualifies when at least 3 technologies each have a Dataset that passes rules 1 to 7.
    Show me: the tissues that qualify, with their technologies; the tissues that do not, each with the rule it failed; how many Datasets were left out for each reason; the doubtful Datasets of rule 2; and where my rules differed from the settings file. Tell me if any exclusion, tissue merge or judgement looks wrong to you. Then continue without waiting.

    Stage 2 - One figure per qualifying tissue, in the survey's order (skill cross-platform-benchmark). Two steps per tissue: the gene table with the overview sheet, then the figure.
    9. Choose the regions first: 2 to 4 named regions that lie next to each other in one field and that the most technologies hold. For mouse brain this is the hippocampus: dentate gyrus, CA1 and CA3. For kidney: glomerulus, thick ascending limb and collecting duct. For other tissues choose the best-known such group. For each region list its well-known marker genes, the preferred first, with a reference for each, and say which references you opened and which are from memory.
    10. Choose one Dataset per technology among all Datasets whose section holds these regions. Where a technology has several Datasets with different gene panels, take the one whose panel has the marker genes. Write each choice and its reason in the selection file. Show every technology that qualifies, in one figure, however many there are.
    11. Make the gene table and choose one gene and one colour per region. Every gene of the figure must be measured in every panel. Never replace a gene on one panel. The named regions with their well-known genes come first: a technology whose panel lacks those genes is left out by name, as long as at least 3 technologies stay. Do not weaken a region to a gene that is not a known marker of it only to keep one more technology. If you use a gene that is not the preferred one, first check it against the preferred gene on one whole-transcriptome Dataset and show that the two mark the same structures.
    12. In the tissue's line, name the other way that was open (for example "with gene X instead, technology Y would stay but region Z would have no gene").
    13. Draw one overview sheet of the tissue's Datasets and find, in each section, the field that holds the regions. Turn and mirror the panels so that the regions face the same way. Leave a Dataset out only when its section does not hold the regions at all, and say so. If fewer than 3 technologies remain, the tissue gets one line and no figure.
    14. Draw exactly one figure: all regions together, at most 5 genes in clearly distinct colours, a legend that reads "region: GENE". One field size in micrometres for all panels, one dot size and opacity per gene for all panels, a scale bar of the same length on every panel, and no caption inside the figure. Keep the full-size figure under 100 million pixels. No figure options and no second figure for the same tissue.
    15. After drawing, write for every panel and region "seen: yes", "yes, faint", "no" or "cannot tell". Keep a panel where a region is faint or cannot be told: that is a finding about the technology. Take a region out only when it is seen (yes or faint) on fewer than 3 panels, and then draw once more, keeping a copy of the first draw in the working step. With fewer than 2 regions left there is no figure, and the tissue gets one line.
    16. Never force a figure for a tissue that fails a rule.
    17. Describe what each panel shows. Do not give a ratio of molecule counts as the sensitivity of a platform, and give no cause for a halo or blur.

    Stage 3 - Outputs
    - For every figure: the PNG at full size, the preview at 2000 px wide, the single panels in one folder, the coverage table, the caption file and the settings file.
    - In the notes file, first the survey in a few lines. Then "Rules applied": each rule, whether it is mine, a default or one that is always kept, and how many Datasets it left out. Then one line per tissue with a figure: the technologies shown and left out, the regions with gene and colour, and one sentence on what differs between the technologies. Then one line per tissue without a figure, with the rule it failed.
    - Then rank the figures by how well they would serve as a paper display item (number of technologies, how clearly every region is seen, how well the fields match), with one sentence of reason each.
    - Then a table of every Dataset you left out that passed rules 1 and 2, with the reason, so that I can check you were not stricter than my rules.
    - At the end, build the summary page and the ZIP of the whole session as present-results says.
    - Lessons that would apply to any tissue: list them for me at the end. Do not edit the skills.

    Run fully: do not ask me to confirm intermediate steps. Stop only when a choice changes the result and my rules do not settle it, and then give me the options. If the whole run is too long for one session, finish the tissues in order, say which are left, and still build the summary page.
    ```

**Ask for one tissue first.** The survey still reads the whole catalog, but you can ask for one figure only. Add
this sentence at the end of the request:

```text title="Type this as the last sentence of the request"
For this session only: after the survey of Stage 1, make the figure for mouse kidney only, and give the other qualifying tissues one line each saying "not drawn in this session".
```

The trial used the same sentence for two tissues, and it worked as asked: two figures, and one line for each of
the other seven qualifying tissues. The sentence for one tissue was not tried in a run. A figure of one tissue
on Datasets you name, with no survey, is the example
[The same regions on several technologies](cross-platform.md).

??? note "What each part of the request is for"
    **The first paragraph** says the goal (one informative figure per tissue, for a paper) and what a tissue without
    a figure gets: one line, not a figure. It starts with "Use cartoagent-lite" (see
    [How to write a request](../ask/how-to-ask.md#1-use-cartoagent-lite)).

    **"Read first"** names the three skills, so the agent reads them before it starts.

    **One results folder, numbered steps, upload nothing** keep the run in order and on your computer
    ([What you get back](../ask/results.md)).

    **"My rules are stated here in full"** tells the agent that the rules below win over the survey's settings file,
    over a skill and over a default of a script, and asks it to list every place where they differed. It also says:
    do not be stricter than written, keep a doubtful Dataset and say the doubt, and do not wrap a script of
    cartoagent-lite in a script of your own. [Your request comes first](../ask/rules-and-defaults.md) explains why
    this matters.

    **Stage 1, rules 1 to 8: which Datasets count.**

    - Rules 1 and 2 decide which samples can be panels: no cancer, no tumour, no protein-only data, normal samples
      only, and what to do with a doubtful label.
    - Rule 3 lets a part section (a hippocampus, a core, a strip) be a panel when it holds the regions.
    - Rule 4 merges the tissue names of one organ, and rule 5 keeps human and mouse apart.
    - Rule 6 sets one stage per figure and takes a Dataset with no stated stage as adult.
    - Rule 7 says what one technology is: a platform with its chemistry and its preparation.
    - Rule 8 is the bar: at least 3 technologies.
    - "Show me" lists what the survey must report before the figures start, then "continue without waiting".

    **Stage 2, rules 9 to 17: one figure per tissue.**

    - Rule 9 chooses the regions first, named pieces of anatomy that lie next to each other, with their well-known
      marker genes and a reference for each.
    - Rules 10 and 11 choose one Dataset per technology and one gene per region. The same gene must be measured on
      every panel. When a technology lacks the well-known gene of a region, the technology is left out by name, as
      long as 3 stay; the region is not weakened to a lesser gene to keep one more technology.
    - Rule 12 asks for the other way that was open, so you can judge the choice.
    - Rules 13 and 14 set the fields and the figure: one field size, one dot size per gene, a scale bar on every
      panel, no caption inside the figure, under 100 million pixels.
    - Rule 15 asks for a judgement of every panel and region ("seen: yes", "yes, faint", "no", "cannot tell") and
      says when a region is taken out.
    - Rules 16 and 17 forbid forcing a figure for a tissue that fails a rule, and forbid reading a ratio of counts as
      the sensitivity of a platform.

    **Stage 3: outputs.** The files of every figure, the notes in a fixed order (the survey, "Rules applied", one
    line per tissue with and without a figure), a ranking of the figures, a table of every Dataset left out that
    passed rules 1 and 2 (so you can check the agent was not stricter than you), the two files, and lessons for any
    tissue.

    **"Run fully"** lets the agent go on without asking at each step, and says when it must still stop: when a
    choice changes the result and the rules do not settle it.

## What the trial gave

A trial of this request was run before it reached its present form. **It ran an earlier wording of the
request.** The present wording was written after the trial, from what the trial showed. The earlier wording is
not kept with this guide. What the trial's notes show of it: they cite the rules after rule 11 with numbers one
lower than here (the rule on taking a region out is "rule 14" there and rule 15 here). **It was asked to draw
only two tissues.** One sentence was added at the end of the request for that:

> (For this session only: after the survey of Stage 1, make the figures for mouse brain and mouse kidney only,
> and give the other qualifying tissues one line each saying "not drawn in this session".)

What follows is what that trial gave.

### The survey

The survey read 457 Datasets and kept 276. It left out 170 as cancer or tumour, 8 as protein-only data and 3 of
organisms outside the two groups (zebrafish, Arabidopsis, soybean). Another 39 Datasets stayed in their sets but
could not be panels, because their samples are not normal.

Nine tissues have a normal sample on at least 3 technologies:

| Tissue | Technologies in the survey | In this trial |
|---|---|---|
| Mouse brain | 16 | drawn: 13 technologies |
| Mouse kidney | Illumina-StrataMap, Stereo-seq FF, Stereo-seq FFPE, VisiumHD probe FFPE, seqFISH+ | drawn: 5 technologies |
| Human colon | CosMx-SMI 1k, Singular-G4X, VisiumHD probe, Xenium-V1 FFPE | not drawn |
| Human kidney | Singular-G4X, VisiumHD 3' FF, VisiumHD probe FFPE, Xenium-V1 FFPE | not drawn |
| Human pancreas | CosMx-SMI 1k FFPE, CosMx-SMI WTx FFPE, VisiumHD probe FFPE, Xenium-V1 FFPE | not drawn |
| Human lymph node | VisiumHD 3', VisiumHD probe FFPE, Xenium-V1 FFPE | not drawn |
| Human tonsil | Singular-G4X, VisiumHD 3', VisiumHD probe FF | not drawn |
| Mouse and rat liver | MERFISH, Seq-Scope-X WTA, VisiumHD probe | not drawn |
| Human lung | Singular-G4X, Xenium-Prime, Xenium-V1 FFPE | not drawn |

Human lung qualifies only through a doubt: its Xenium-Prime Datasets are tissue microarrays whose disease field
says "multiple". The request says to keep a doubtful Dataset, so the agent kept them and said so.

The tissues that do not qualify each got one line with the rule they failed. For example: the mouse whole embryo
failed rule 6, because no embryonic day has more than one technology; mouse testis failed rule 8 with 2
technologies with a normal sample; 14 tissue sets have one technology only.

**Where the request differed from the settings file.** The agent found three places and listed them. The settings
file asks for a "same region" judgement that the request does not ask for (it changed no set). It leaves out a
Dataset named "Normal_P3" whose id ends in "p5crc" as a label conflict; the agent kept it as doubtful. And it
counts only the disease value "normal"; the agent kept "multiple", "wounded+normal" and "normal + abdominal aortic
aneurysm" as doubtful, which is what lets human lung qualify.

### The brain figure

<figure markdown="span">
  ![Thirteen panels of the mouse hippocampus in four rows, one per technology. Most panels show a yellow arc, a magenta V shape and a cyan arc](../assets/catalog-benchmark/mouse-hippocampus-13-technologies.jpg)
  <figcaption>Mouse brain, the hippocampus on 13 technologies. Fibcd1 marks CA1 (yellow), Prox1 the dentate gyrus
  (magenta), Cpne4 CA3 (cyan; it also marks deep cortex layers outside the hippocampus). Each field is
  3000 x 2400 µm; the scale bar is 500 µm. The panels are turned so that CA1 is at the top; the fields are not
  registered and the cutting planes differ.</figcaption>
</figure>

- **Shown:** 13 technologies. **Left out:** CosMx-SMI 1k and MERFISH, whose panels lack the three genes of the
  figure, and Pixel-seq, whose section is an olfactory bulb.
- All three regions are seen on 12 or 13 panels. They are dense and sharp on Illumina-StrataMap, STARmap, the
  three VisiumHD probe panels and both Xenium panels; faint on Nova-ST, Open-ST, Seq-Scope and VisiumHD 3' FF; and
  look blurred in this picture on Salus-STS.
- **The other way that was open:** one MERFISH Dataset has Calb1 and Satb2. With those, MERFISH would stay, but
  CA3 would have no gene and both genes are broad markers.
- Only the four VisiumHD panels state an age (8 weeks); the other nine are marked "stage not stated".

### The kidney figure, and why it is weak

<figure markdown="span">
  ![Five panels of mouse kidney, one per technology, with magenta and yellow dots; some panels show clear tubules, one is sparse](../assets/catalog-benchmark/mouse-kidney-5-technologies.jpg)
  <figcaption>Mouse kidney on 5 technologies. Hsd11b2 marks the collecting duct (magenta), Ppp1r1a the thick
  ascending limb (yellow). Each field is 1600 x 1600 µm, from the capsule to the outer medulla; the scale bar is
  200 µm. The third named region, the glomerulus, was taken out after the first draw.</figcaption>
</figure>

The request named three regions, and the figure shows two, with second-choice genes:

- One technology, seqFISH+, has a targeted panel of 219 genes. It lacks the well-known genes of all three regions
  (Nphs1, Nphs2, Podxl, Umod, Slc12a1, Aqp2). Because every gene must be measured on every panel, the agent took
  genes that all five have: Hsd11b2 and Ppp1r1a.
- For the glomerulus the only shared candidates were genes of blood-vessel cells. Drawn with Egfl7, the glomerulus
  was seen for certain on no panel, so it was taken out and the figure drawn once more.
- On Stereo-seq FFPE neither region can be told. The tubules are sharp on seqFISH+ and clear on VisiumHD probe
  FFPE.

**The other way that was open:** without seqFISH+, four technologies share Nphs2, Umod and Aqp2, which would show
all three named regions. The trial kept seqFISH+ and looked for genes that all five have. The present rule 11
says the opposite: the named
regions with their well-known genes come first, and a technology that lacks them is left out by name. It was
written after this trial and has not been run.

In the agent's ranking as display items, the brain figure came first (13 technologies, three regions seen on
nearly every panel) and the kidney figure second.

### What not to trust in the trial

From the trial's own list:

- The references for the genes were written from memory and not opened.
- "Normal" and the stage were read from the labels of the catalog; no sample sheet was read.
- The "seen" judgements were made by eye on the previews of 2000 px, not on the full-size panels.
- The seven tissues that were not drawn had no gene table and no overview; their number of technologies is an
  upper bound. In the brain, 16 technologies in the survey became 13 in the figure.

## How long it takes

The trial ran the survey and two tissues. From its first step to its last took about 40 minutes. The slowest
command was the first draw of the 13 brain panels: 18 minutes and 43 seconds, with no progress line. Drawing the
same figure again took 2 minutes, because the molecules were already in the working folder.

A run of all nine tissues was not made, so its time is not known. The request says what to do when the run is too
long for one session: finish the tissues in order, say which are left, and still build the summary page.
[When something goes wrong](../help/troubleshooting.md#a-long-run-is-cut-off) says what to do when a long run
is cut off.
