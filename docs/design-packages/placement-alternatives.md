# Where composite assets and event loss should live: inside CRC or outside it

Design note for both packages (`composite-assets.md`, `event-loss.md`) · 2 December 2026 · draft for the
repository owner's review; not sent to, or discussed with, the maintainers of crc-sdk or crc-framework.

Read against crc-framework 1.1.0 and crc-sdk 1.1.0. Statements marked *observed* were run on the
installed 1.1.0 packages on 2 December 2026; the two snippets are at the end.

## 1. The question

Both pieces of work can be built in three places: in the Climate Risk Commons (CRC) packages themselves,
in separate libraries that call CRC, or split between the two. The first drafts of the packages assumed
changes in CRC for composite assets and a separate library for event loss. This note sets the options
side by side and answers one question in particular: **if the work stays outside CRC, can it keep the
rigour CRC has**, such as refusing to read a damage curve outside its range, and offering more than one
stated way of treating a curve?

Short answer: mostly yes, because a library that hands every curve evaluation and every probability
figure to CRC inherits CRC's behaviour instead of copying it. Four things cannot be had from outside
today; section 4 lists them, and they are small enough to be asked for one by one.

## 2. The alternatives

**A. Inside CRC.** Composite assets: two operations on impacts in crc-framework (an impact shifted by a
height; a weighted sum of impacts) and a component table in crc-sdk. Event loss: an event set, a
year-loss table, statistics over a joint sample of years and the allocation of a tail figure, as CRC
types.

- Gives: one place for the rules; CRC's own validation, provenance and saved results cover the new
  parts; the numerical work runs in the core.
- Costs: the interface becomes the CRC team's to design, review and keep; nothing can be used until a
  release carries it; for event loss it would stand beside an implementation the CRC team already has.

**B. Thin libraries outside CRC, using only CRC's declared calls.** Two small packages, here called
`crc-assets` and `crc-event-loss`. They hold tables and rules (components, shares, heights; events,
years, weights) and call CRC for every curve evaluation and every statistic. CRC is not changed.

- Gives: usable now; any asset taxonomy CRC has or plans is accepted as it is, with the component
  structure added beside it; the CRC team reviews an idea, not a patch. It matches the framework's own
  statement that "Application-specific workflows belong in packages built on this framework"
  (crc-framework README).
- Costs: the four gaps of section 4; the libraries must be re-checked against each CRC release; the
  loops over components and events run in Python, and their cost at city scale has not been measured.

**C. B, plus a short list of small additions to CRC that close the gaps.** The libraries stay outside.
CRC is asked only for general-purpose pieces that are useful without either library (section 4, last
column).

- Gives: the rigour of A for the parts that matter, at a fraction of the interface change; each request
  can be accepted or declined on its own.
- Costs: depends on the CRC team taking the additions; until then C is B.

**D. B or C, with the libraries kept under CRC's own release discipline.** The same code as B or C, but
with a declared interface file, contract checks against the built package, and a version ledger, as
crc-sdk has (`tools/api_contracts/check.py`, `contracts/api/public-api.json`). Where the libraries are
hosted (with CRC or apart) is a separate decision.

- Gives: the process rigour (a declared interface, removals listed, examples that run) without touching
  the core.
- Costs: the work of keeping the contract; worth it only if someone other than this study will use
  the libraries.

**E. Split by kind of work.** Tables and rules outside; numerical operations inside. Under this reading
the component table and the event and year tables are application work and stay outside, while three
numerical pieces are candidates for the core: a table with a jump, statistics over a joint sample with
an allocation of the tail, and the shift of an impact that is not a table.

- Gives: follows the line CRC already draws ("Numerical types, measurements, and fitting specifications
  belong to `crc_framework`", crc-sdk AGENTS.md).
- Costs: the same dependence on the CRC team as C, for a slightly larger list.

A, B and C are the real choice; D is about process and E is a way of drawing C's list.

## 3. Can the rigour be kept outside? Property by property

| CRC property | Kept by an outside library? | How, and what the library must do |
|---|---|---|
| A curve is never read outside its range | **Yes, inherited.** | Every damage ratio comes from `Impact.evaluate`. *Observed:* a table built in Python refuses a value below its first point or above its last with the error code `out_of_domain`, and one bad value refuses the whole array. The library's rule is never to catch that error and substitute a number: in the event-loss package a refused value becomes a recorded failure row, and nothing is clamped. |
| A dry component is not an extrapolation | **Yes, by a declared rule.** | A component whose base is above the water has loss 0. That is a statement about the asset, written in the component table, not a reading of the curve below its range. Above the curve's last point the refusal stands. |
| More than one stated way to treat a curve | **Yes, for what CRC offers today.** | CRC has five kinds of impact (`linear`, `sigmoid`, `binned`, `tabulated`, `builtin`), and `evaluate` works for all of them, so any kind can be a component's curve. For tables, two options that the Python constructor does not offer are reachable through `Impact.from_json`. *Observed:* `outside_domain: clamp` holds the end values instead of refusing, and `interpolation: step_left` or `step_right` gives steps instead of straight lines. The library exposes these as named choices recorded with the result; the default stays "refuse". |
| Any curve kind on the event route | **Yes.** | When losses are computed event by event and summed by year, each component's loss is one call of `evaluate` at "depth less height". The sum is exact for every kind of curve, with no compiled curve needed. |
| Any curve kind on the return-period route | **Tables only.** | Reading an asset against a hazard distribution (`expectation`, `pushforward`) needs the composite as one impact. For tables that is exact: the weighted sum of shifted straight-line tables is a straight-line table on the union of their points. For a sigmoid or a built-in model a shift cannot be expressed from outside. The rigorous choice is to refuse with a clear error, or to sample into a table with a stated bound on the error; the library must not do it silently. |
| A jump in a curve (a component that starts with damage at its base) | **Not exactly, in one table.** | *Observed:* a table refuses two points at the same depth ("values must strictly increase"), and a table has one interpolation mode. The prototype places two points 1 mm apart. On the event route the jump is exact, because the dry rule is applied before the curve is read. |
| Measurements and units | **Yes, reused.** | The library takes CRC's measurement objects for input and output and refuses components whose measurements differ. Heights carry the unit of the input. |
| One source for every probability figure | **Yes.** | Mean, exceedance, quantile and tail mean come from CRC's `Distribution`, with CRC's conventions. The library computes none of them itself, except the allocation of the tail (below). |
| Checks recorded with the result | **Yes.** | The parts add up to the asset (1e-12), the shares sum to 1 (1e-9), the allocated shares add up to CRC's tail figure (1e-9): each is computed on every run and written with the result. |
| Provenance | **Partly.** | Every CRC impact has a `sha256`. The library records the parents' hashes, the shares and heights, and the hash of the compiled table. What it cannot do is make CRC's own record say "derived from these parents". |
| Declared interface only | **Must be fixed.** | The event-loss package constructs three CRC result types that have no declared constructor in 1.1.0. Outside CRC it should return types of its own. |

## 4. What cannot be had from outside today, and the smallest request that would close each

| Gap | Effect if left | Smallest addition to CRC |
|---|---|---|
| A table cannot hold a jump | Compiled composite tables approximate a jump over 1 mm; the event route is unaffected | Allow a jump in a table (two values at one depth, with a stated side), or a table with mixed step and linear segments |
| An impact that is not a table cannot be shifted | Composite assets with sigmoid or built-in curves work on the event route only | A shift of an impact's input, for every kind (the first operation of alternative A, on its own) |
| CRC's records do not know a compiled table's parents | Provenance lives in the library's own file | A way to state a `derived` origin with parent hashes when building an impact; the definition contract already has the field |
| No statistics over a joint sample with allocation, and no declared constructor for the result types | The library carries the allocation code and its own result types | Either constructors for the result types, or an allocation of the tail mean over a joint sample as a CRC function |

Two things no outside library can give: CRC's evaluation checks do not cover the sum over components
or over events, and the work does not run in the core, so any speed gained in CRC 1.2 reaches only the
calls the library makes to CRC.

## 5. How this changes the two packages

- **Composite assets.** If B or C is chosen, the package's main proposal becomes the library: a
  component table, its checks, a compiled table for asset totals, component rows for per-component
  results. The two core operations move from "what is asked" to "what would make the library smaller"
  (section 4). The alternatives already described in the package as "one blended curve built outside
  the framework" and "each component as a separate asset" become the two halves of the library instead
  of rejected routes.
- **Event loss.** The package already is alternative B. What changes is small: return its own result
  types, state the named curve options of section 3, and present section 4's last row as the one
  request to CRC.
- **Both together.** Per-component tail figures need the event route, so `crc-assets` would use
  `crc-event-loss` there. Stated plainly: on the event route the two libraries together handle every
  kind of curve exactly; the return-period route handles tables exactly and refuses the rest.

## 6. A recommendation, for the owner to accept or change

**Decided, 2 December 2026 (repository owner): alternative B.** Both packages are written for it; the
additions of section 4 are offered to the CRC team, none required.

Take **B now and present C's list to the CRC team**. B needs no one's agreement and loses little: the
refusal to extrapolate, the units, the probability conventions and the curve options all come from CRC
itself. The four gaps are real but narrow, and each has a workaround that is stated rather than hidden.
Whether any of them moves into the core (C or E) is then the CRC team's choice, made on a short list
instead of on a design.

**Added on 2 December 2026, after two further research reports** (summarised, with sources, in
`background-composite-assets.md`). The reports support this split and
add one thing: publish the component table as a versioned specification document, separate from the
library code. The precedents are Oasis, which keeps its exposure standard in a repository with its own
releases apart from its engine; pelicun, which keeps its damage and loss models in a separate,
versioned library; and IN-CORE, which keeps its curves in a separate service. A specification lets CRC
adopt the table into its own asset input contract later without a redesign. This is the part of D that
is worth having from the start; the contract checks on the library code can wait until others use it.

Open points for the review: whether D's release discipline is wanted from the start; whether the
default for a non-table curve on the return-period route is "refuse" or "sample with a stated bound";
and whether the 1 mm approximation of a jump is acceptable until CRC can hold one.

## 7. The observations

Both snippets were run on crc-framework 1.1.0 on 2 December 2026.

```python
import json, copy
import crc_framework as cf

d = cf.DepthAboveGround(unit=cf.LengthUnit.METRE)
f = cf.Impact.tabulated([(0.0, 0.0), (1.0, 0.5), (2.0, 0.8)], input=d, output=cf.Ratio())
doc = json.loads(f.to_json())          # model: kind tabulated, interpolation linear, outside_domain error

def read(change):
    x = copy.deepcopy(doc); x["model"].update(change)
    g = cf.Impact.from_json(json.dumps(x)); out = []
    for v in (-0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5):
        try: out.append(round(float(g.evaluate(v)), 4))
        except cf.ImpactError as e: out.append(e.code)
    return out

read({"outside_domain": "clamp"})      # [0.0, 0.0, 0.25, 0.5, 0.65, 0.8, 0.8]
read({"interpolation": "step_left"})   # ['out_of_domain', 0.0, 0.0, 0.5, 0.5, 0.8, 'out_of_domain']
read({"interpolation": "step_right"})  # ['out_of_domain', 0.0, 0.5, 0.5, 0.8, 0.8, 'out_of_domain']
```

```python
cf.Impact.tabulated([(0.0, 0.0), (0.5, 0.0), (0.5, 0.2), (2.0, 0.8)], input=d, output=cf.Ratio())
# ImpactError invalid_value at /model/points/2/x: values must strictly increase
# Impact.from_json refuses the same points with the same message.
```

Not checked for this note: whether `expectation` and `pushforward` accept an impact loaded with
`clamp` or a step mode and give the expected figures; the run time of either library at the scale of a
city; anything about CRC 1.2, which is not released.
