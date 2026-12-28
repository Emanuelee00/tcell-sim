# tcell-sim

A hybrid simulator of **one** human cell type, the T cell: a core of known rules (mechanistic models), a part
learned from data, and a 3D view in the browser driven by the results. Its purpose is to add one more piece of
evidence, beside eQTL and LD, for deciding **which gene drives a multiple sclerosis risk locus**. The first test
case is TNFRSF1A against PLEKHG6, on variant rs1800693. The output is a hypothesis for a laboratory to test, never
a measurement.

The user writes in Italian; the repo stays in English (code, comments, docstrings, commits, and this file).
**Everything under `docs/` is written in Italian**, because it is what the user and his collaborators read.

**Every value carries its provenance: `simulated`, `learned` or `measured`.** A number whose provenance is unknown
does not enter a result. Never invent a parameter, a dataset name, a gene, or a number: if a thing was not
verified, the text says it was not verified.

Checks before every commit: `make check`. `make` alone lists the commands.

## Map

```
src/tcell_sim/
  core/           the contract between modules: what they exchange, and the provenance
                  label (simulated | learned | measured) every value carries   [phase 5]
  expression/     gene perturbed in, expression change out, read from MEASURED data:
                  measured.py reads the CRISPRi of GSE314342 over range requests,
                  activation.py the CRISPRa of GSE190604 out of a 3.1 GB zip that is
                  never downloaded whole, archive.py pulls one large member of that zip
                  a chunk at a time and resumes (rule 14), recomputed.py redoes the
                  CRISPRa differential expression on every gene the way the authors
                  computed theirs on 173, baseline.py places one perturbation among the
                  others (rule 10), agreement.py asks whether two opposite perturbations
                  of one gene disagree as they should
  signalling/     the TNF pathway, mechanistic, reading SBML                     [phase 2]
  metabolism/     the T cell's metabolism, mechanistic                           [phase 3]
  results/        writing and reading results as Parquet, every row carrying its
                  provenance. table.py writes THE file ms-contradictions reads
  resuming.py     a long read that survives being killed: each step written and closed
                  before the next is asked, and a failure told apart from an absence.
                  Copied from ms-contradictions' src/ms_drylab/resuming.py
models/           SBML model files only. No code here.
viewer/           the TypeScript toolchain root: a browser view that reads Parquet
                  results and never the model itself                             [phase 4]
scripts/          the deterministic work of rule 8, in four groups by what each serves
  data/           what a public dataset says, read without downloading it where that is
                  possible: gene_in_library.py (is a gene perturbed, or only measured, in
                  a 10x .h5 on GEO), perturbation_effect.py, the command line over
                  src/tcell_sim/expression/ -- the reading itself lives in the package --
                  activation_matrix.py, which fetches the one file that cannot be read
                  in pieces, resuming, after saying its name, source and size (rule 12),
                  activation_transcriptome.py, which recomputes one gene's CRISPRa effect
                  and refuses to be believed until it reproduces the published table, and
                  direction_agreement.py, the phase-1 verdict, which reads the cell
                  state from the matrix it is given and counts only the condition-matched
                  comparison, with the control that says whether a correlation belongs to
                  a condition or to a gene list, and agreement_baseline.py, which places
                  that verdict among every other gene the two experiments share (rule 10)
  audit/          reading a result this project already produced and saying what is
                  questionable about it, producing no new data (`make audit`):
                  stimulation_power.py asks whether a flat comparison is a real zero or a
                  failure to measure, which is the difference between a finding and a
                  shrug, and neighbour_lift.py asks whether one perturbation moved one
                  readout gene in particular or whether they all do, which is rule 10
                  pointed at a suspected artifact, and agreement_spread.py says what a
                  whole sweep's distribution looks like rather than only where one gene
                  sits in it, while refusing to call a ranking an enrichment, and
                  pathway_enrichment.py is the test that refusal keeps pointing at: a
                  rank test of a named gene set against a whole sweep, which says "not
                  supported" and "too few to tell" as different answers. Separate from
                  data/ because fetching a number and doubting one are different jobs
  colab/          running work on a rented machine when this one is too small:
                  colab_snapshot.py packs what a run produced, colab_pull.sh fetches it
                  every two minutes, colab_drive_snapshot.py joins the two on the VM
  checks/         the repository checking itself: structure_check.py (`make structure`),
                  rules_check.py (`make rules`), findings.py (`make findings`) and
                  check_environments.py, what this machine can run now (`make env`)
studies/          one folder per piece of work: how it was done, its code, its results
                  together. vecoli-reproduction/ closed phase 0 on 27/12/2026;
                  tnfrsf1a-two-directions/ holds phase 1's method, which says plainly that
                  it was written after the results and which of its controls were born of
                  them -- the numbers themselves stay in docs/findings.md, one place only
tests/            mirrors src/tcell_sim/ and scripts/: expression/, results/,
                  scripts/<group>/, studies/. conftest.py holds the one .h5ad builder
                  every test uses, and puts the script folders on the path once
docs/             prose only, in Italian: findings.md (what has been established, with its
                  source), dati.md (every dataset with its licence, size and link),
                  vecoli-note.md (what vEcoli's architecture is, and what to take from it)
data/             datasets downloaded and run results (not committed)
```

A folder marked with a phase **does not exist on disk until that phase starts**: an empty package for a future
phase is decoration. The map names it so its place is decided now instead of during a refactor.

Data flows one way: `expression | signalling | metabolism -> results -> viewer`. Every module imports only `core`;
no module imports another module. **The viewer reads results, never the model**, so the model and the graphics can
change without touching each other.

## Where this project ends up

**tcell-sim will become part of ms-contradictions**, whose audit asks which gene drives a multiple sclerosis
risk locus. That is the reason this project exists, and it decides the boundary between them:

- **The join is one FILE, written here and read there, never an import.** For a gene and a cell type, what the
  measured perturbation data say, each value carrying its provenance. One way: nothing here reads that project.
- **A file and not an import** because the evidence has to be readable by a person before it is read by code.
  A neurologist checking a verdict opens the file; a function call leaves nothing to open.
- The boundary also survives what this project depends on: vEcoli pins Python `==3.14.11` and this project runs
  3.12, so parts of this work already cannot share one environment. A file is the only join that holds for all
  of them.
- **Never work in that repository from here.** A change there is made there, in its own session, against its
  own rules.

## Where the design comes from

The module architecture is modelled on [vEcoli](https://github.com/CovertLab/vEcoli): one module per biological
process, configuration in files, results in Parquet. **Only the architecture is reused, never the parameters**:
bacterial parameters do not hold for human cells. This is a rule, not a preference.

## Documentation: like a senior team

- **This file** holds the rules for the whole project and the map above. Keep it short.
- **A `CLAUDE.md` inside a package** only when the package is a unit of its own: its contract (what it receives,
  what it returns, what it raises), its traps, how to test it. No `CLAUDE.md` in small sub-folders. Today: none,
  because there is no package yet. Revisit when `expression/` has two backends, which is the first real contract.
- **Every module** starts with a docstring (what it is for). **Every public function** has a docstring: what it
  does, its arguments, what it returns, what it raises.
- **Comments explain the why**: decisions, limits, traps (a licence that forbids redistribution, a parameter that
  holds only at one temperature). Never a comment that repeats the code. A stale comment is worse than none:
  update it in the same change.
- When a change invalidates a package's `CLAUDE.md` or the map above, update them in the same commit.

## Structure: one responsibility per folder

These hold for every language here -- Python, TypeScript, Rust, SBML. Read "file" as a file that groups code (a
Python module, a Rust `mod`, a JS module), and "public" as what it lets others call: an exported name, a `pub fn`.

- Every folder has **one responsibility** and its name says which. Never a `utils`/`misc`/`common` folder.
- Folder size is a warning light: aim for **about 5 entries** (files and sub-folders holding code; `__init__.py`,
  `mod.rs` and non-code files not counted); **past 7**, stop and look again. Split only along a real
  responsibility, never just to make the number fit.
- Files: aim for **at most 5 public functions a file**, 7 at the very most.
- Functions: one thing, readable without scrolling, about **25 lines**. **A reproduction script is the exception**:
  `studies/*/` runs top to bottom on purpose, so a reader can follow it against the paper it reproduces. Split
  those by step, with comments, not into functions.
- A file first, a package later: never a package, module tree or crate for one small file.
- **Depth: two or three levels, three at the most**, counted from the source root. Every level must answer a
  question its parent does not, sayable in one sentence; if you cannot say it, the level is decoration.
- **One toolchain root per language, at the top level**, each with its own manifest, and never runnable code
  inside a folder that means something else: `models/` holds SBML and no code, `docs/` holds prose and no code,
  a study's code lives with that study. Python: `pyproject.toml` with `src/` and `tests/`. TypeScript: `viewer/`
  with its own `package.json`. Rust, if it ever arrives: `rust/` with its own `Cargo.toml`.
- No import cycles. Imports at the top of the file.
- **The rules above are checked by a command, not by memory**: `make structure` (and `make check`) runs
  `scripts/checks/structure_check.py`. A rule broken on purpose is waived **in that script**, with its reason, never
  silenced.

## Working rules

1. **Think before coding.** State assumptions; if several readings exist, say so; if unclear, ask.
2. **Say a mistake or a trap at once.** The moment you see you are getting something wrong, or that there is a
   trap, say so and stop: do not work out the way out alone. A mistake already made, a number of yours that does
   not add up, two runs of the same code that disagree, an estimate that may throw work away, any choice that can
   lose data or time, a licence that turns out to forbid what the plan assumed. One sentence with the fact behind
   it, then wait for the answer. Fixing it alone and reporting afterwards is not acceptable even when the fix
   works: the decision was the owner's.
3. **Simplicity first.** Minimum code that solves the problem; no speculative options or abstractions.
4. **Surgical changes.** Touch only what the task needs; report unrelated problems in `TECH_DEBT.md`.
5. **Goal-driven.** Turn the task into checks: a test that fails, then passes.
6. **Proven libraries before own code.** When a widely used, maintained library already solves the problem (SBML
   parsing, ODE solving, Parquet, single-cell data), use it instead of writing your own. Before adding it, know
   how it works, check it is maintained and **that its licence fits an Apache-2.0 project**, and say in one line
   why it was chosen. Not for a few lines of obvious code: a dependency has a cost too.
7. **Tests never touch the network, a real model, or a downloaded dataset.** Recorded fixtures in
   `tests/<area>/fixtures/`, and a fake backend passed in as an argument. Live calls and real weights are for a
   reproduction run only.
8. **Scripts for everything deterministic.** Numbers, counts, checks, formats, data transforms and statistics are
   done by a script, never by the model: a learned model only predicts what it was trained to predict. The script
   lives in the repo (`scripts/` or the package, with a Makefile target), is tested and committed, and is reused
   or adjusted instead of rewritten. Throwaway exploration stays out until it is needed twice.

## The rules that are specific to this project

9. **No module is added until the previous one reproduces real experimental data.** The phase table in the
   `README.md` says what closes each phase. A phase is not closed because the code runs.
10. **Every module is compared with a simple baseline**, and the comparison is published with the result. A
   complicated model that does not beat the baseline is not kept.
11. **Every result declares its provenance**: `simulated`, `learned` or `measured`. A 3D image declares whether it
    is **illustrative** or **model-driven**; only the second counts as scientific, and the label is on the image,
    not in a caption somewhere else.
12. **A dataset is used only once its licence is read and recorded** in `docs/dati.md`, with its size and link,
    and with what was not verified marked as not verified. **Never download a large file without first telling
    the user its name, source and size, and getting permission.**
13. **A measurement beats a prediction, always.** When a public dataset already answers the question, the answer
    is read from the data, and a learned model is built only for what the data do not cover. This is why phase 1
    starts from GSE314342 and GSE190604 and not from a model.
14. **State's code is never adapted and its weights are never redistributed.** Its code is CC BY-NC-SA 4.0, whose
    ShareAlike clause would make Apache-2.0 impossible here; its weights carry a licence whose section 1.4
    excludes research sponsored by a commercial entity. Only its outputs are free, and only those may ever be
    used. `NOTICE` records this; `docs/findings.md` records the sources.
15. **Perturbation data say what a gene does, not which gene a variant regulates.** The second question belongs
    to eQTL and fine-mapping. Never let a report blur the two: the evidence this project adds is real but weaker,
    and a neurologist will notice the difference before anyone else does.
16. **The handoff of THIS project is long, and that is deliberate.** `HANDOFF.md` is rewritten at the end of
    every session that changed anything, and here it is held to a higher bar than the short note that word
    usually means, because of what this work is made of: the decisions that cost the most were **negative**
    (State dropped over its licence, Recon3D dropped over a missing one, 160 GB of raw data avoided), and a
    negative decision leaves no code behind. Nothing in the repository shows it except the sentence that
    records it. A thin handoff loses those first, and the next session spends a day earning them again.
    Three things also live **outside** the repository and outside `uv.lock` -- the vEcoli checkout on Python
    3.14.11, Nextflow copied by hand, and a 1.8 TB S3 bucket of which only parts are reachable on 8 GB of RAM
    -- so a handoff that names only this repository describes less than half the state.
    It therefore carries, every time: **where each phase stands** and what closes the one in flight; **what is
    running or half-done**, with its exact command and log path; **what was decided and ruled out since the
    last handoff, with the reason**; **the measured numbers a decision rests on**, copied, not recalled; **what
    the next session should do first**; and **what is still unknown**, stated as a question.
    It does not repeat the other two files, and the three never merge: `docs/findings.md` holds what is
    established and stays true, `TECH_DEBT.md` holds what is broken and ages on purpose, `HANDOFF.md` holds
    where the work stands today and goes stale the moment work resumes. A fact that stays true belongs in the
    notebook even when a handoff quotes it.

## Tools

- **What the project establishes is written down** in `docs/findings.md`, by `scripts/checks/findings.py add`, never by
  hand: a result, a value, a verdict, a dataset's terms, a command that failed and why -- anything this project
  would otherwise work out twice. Read it at the start of a session; `make check` verifies every source still
  resolves. **A number is copied from the thing that produced it, never restated from memory or from a summary**,
  with what makes it readable again: its units, its interval, its n. A model compresses; a compressed number is a
  number nobody can check. That is why the notebook is a file in the repository.
- `uv` for Python (3.12). Add dependencies with `uv add`; do not hand-edit `uv.lock`.
- `make check`: `uv lock --check`, `ruff check`, `ruff format --check`, the structure check, the rules check, the
  notebook check, and `pytest`.
- Every language enters `make check` with its own linter, or it does not enter: **TypeScript, never bare
  JavaScript**, with `tsc` and Biome, from phase 4.
- The machine this runs on has **no GPU, 8 GB of RAM and 18 cores**. That is a design constraint, not a detail:
  anything that needs a GPU runs elsewhere, and where it ran is recorded with the result.
- Never commit a secret, a dataset, or model weights.

## Commits

Small, one verifiable unit each, a message that says what and why. No `Co-Authored-By` or other AI attribution.

## End-of-work report

What changed and why; how it was verified (commands and results); what is left open or risky; any rule you did not
follow, and why.
