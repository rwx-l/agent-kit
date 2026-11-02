# Data Visualization Spec

Consolidated reference for chart selection — the family, variant and
interaction rules that produce the chart for any app. Organized by decision
order; each section is self-contained once the method (§2) is understood.

**Source:** agent-kit · 17 October 2026 · @r.

---

## 1. Purpose and scope

Every chart in every app is built from one of eleven family templates. A fixed sequence of questions picks the family, and the data actually available picks the variant inside it: the same contract, data and screen always give the same chart.

The spec is app-agnostic. Apps named here (betting odds, nutrition, fitness, personal finance, BaZi, harness management, fashion) illustrate the method; nothing in it is built around them. A new app adds contracts, never rules.

MUST, SHOULD and MAY carry their RFC 2119 meanings. An agent building a chart MUST write its contract first and use a family and variant from this spec. A question no family answers is raised as an open question, not improvised.

## 2. How selection works

Selection is a pure function: the same contract, data and display context always give the same chart. Judgement happens once, when the contract is written from closed lists; every step after that is mechanical, logged and tested.

```text
select(contract, rows, context) → { family, variant, rule, interactions, inputs }
```

1. **Write the question** in one sentence, the way the user would ask it. One chart, one question.
2. **Pick the family** by asking the family questions in order. The first yes wins; its number is stored as `firstYes`.
3. **Pick the focus** by asking that family's focus questions in order. The first yes wins; no yes means the default.
4. **Declare the fields**: type, plus any attributes from Data profile.
5. **Measure the profile** with the formulas in Data profile.
6. **Run the family's rules** top to bottom. The first match is the variant; every family ends in an unconditional fallback. Then apply the multiples wrapper (§4).
7. **Draw it**: modifiers and measure conventions change how the variant is drawn, never which variant it is.

| Order | Family question | Family |
| --- | --- | --- |
| 1 | Is the answer a list or record to read off, rather than a shape? Or is the data images or real colours? | Images and lookup |
| 2 | Is where things are the point? | Geography |
| 3 | Is it about the states of several entities, or how entities connect? | Links and state |
| 4 | Is it about when things start and end, or quantities moving between nodes or through stages? | Schedule and flow |
| 5 | Is it about one current value or state per measure? | Status |
| 6 | Is it about each part's share of a whole, or what moved a total? | Composition |
| 7 | Is it about how many observations of one measure spread out? | Distribution |
| 8 | Is it about whether two or more measures move together? | Relationship |
| 9 | Is it about where values run high or low across two dimensions, or a calendar rhythm? | Pattern |
| 10 | Is it about how a measure moved over time? | Change |
| 11 | Otherwise: comparing items | Compare |

| Family | Focus questions, in order | Default |
| --- | --- | --- |
| Images and lookup | Is the share of each colour the point? → `share` | `look` |
| Composition | What moved a total from one value to another? → `contribution`. Do absolute amounts matter more than shares? → `amount` | `share` |
| Distribution | Is it about a percentile, or the share above or below a threshold? → `percentile` | `shape` |
| Relationship | Are predictions being checked against outcomes? → `calibration`. Does the path through time matter? → `path` | `association` |
| Compare | Is the change in rank or order the point? → `order`. Is each item's low-to-high range the point? → `range` | `value` |

Questions near a boundary are settled by precedent, not taste:

| Question | First yes | Why not the neighbour |
| --- | --- | --- |
| Where did my money go? | 11 Compare | Amounts by category, not shares of a whole (6) |
| What share of my spending is food? | 6 Composition | Asks for a share of the whole |
| How has my spending mix changed? | 6 Composition | Shares of a whole; time is handled inside the family |
| How has my weight moved? | 10 Change | One measure over time, no second dimension (9) |
| When do I usually train? | 9 Pattern | A calendar rhythm, not a trend (10) |
| Is my pace related to my sleep? | 8 Relationship | Two measures per item, not one measure's spread (7) |
| What's my bankroll right now? | 5 Status | One value, not a record to read off (1) |
| Is the build passing? | 5 Status | One entity's state, not several (3) |
| Show last month's transactions | 1 Images and lookup | A record to read, not a shape |
| Am I under budget on each category? | 5 Status | Budget is a `target` role, not a second series |

### Order of decisions

1. **Tier**, declared in the contract, caps how much a chart may show and how much may sit behind interaction.
2. **Variant**, chosen as if the chart were printed on paper: family, focus, profile, rules.
3. **Interactions**, added by the interaction rules from that variant, its data and the tier.
4. **Re-run**: `filter`, `drill` and `link` change the rows, so steps 2 and 3 run again on the subset.

Interactivity is never a reason to choose a variant. A variant that answers the question at a glance wins over one that needs interaction to be read. Interaction only recovers detail the static view cannot hold, or serves a declared input (`parameters`, `editable`). The variants allowed only at tier `explore` (`violin`, `parallel`) are gated by the tier for density, not chosen for their interactivity.

### Determinism rules

- No step reads free text. Selection uses only `firstYes`, `focus`, declared fields, measured properties and the display context.
- The display context is closed: `tier` (`glance`, `read`, `explore`) and `viewport` (`narrow` below 768 px, `wide` from 768 px).
- Properties are measured on raw values after filters settle, never on formatted ones. Thresholds are exact: with `n` < 30, 29 observations give a `strip` and 30 a `histogram`. There is no hysteresis.
- Sorting ties break by label, then by row order. Layouts that need randomness use a fixed seed.
- Data that fails the family's "Needs" is a contract error; selection never falls through to another family.
- A pinned variant needs a `reason`, must be reachable by the family's rules, and is traced as `rule: 'pinned'`.
- Interactions come from their own additive rules (Interaction, density and screens). The contract can remove interactions, never add them, and interaction state lives in the URL, so the same URL gives the same charts.
- Rule ids are the family plus the row number, such as `change.4`. Every chart stores its trace, and CI compares traces against a golden table.

```js
/** @type {import('@/viz/contract').ChartContract} */
export const contract = {
  id: 'odds.line-movement',          // <app>.<slug>, stable forever
  question: 'How did the price for my selection move before kickoff?',
  firstYes: 10,                      // must match the family below
  family: 'change',
  focus: null,                       // family default
  variant: 'auto',                   // or pinned: { id: 'line.step', reason: '…' }
  fields: {
    x: { field: 'capturedAt', type: 'time' },
    y: { field: 'impliedProb', type: 'prob', interpolation: 'step' },
    series: { field: 'book', type: 'category' },
  },
  emphasis: { subject: 'selectedBook' },
  exact: false,
  modifiers: ['reference:open', 'reference:close', 'event:betPlaced'],
  tier: 'read',                      // glance | read | explore
  interactions: 'auto',              // or a subset, to remove some; never additions
  filters: [],                       // fields offered as filters at tier explore
  parameters: [],                    // what-if inputs: { id, label, min, max, step, value, unit }
  editable: [],                      // fields the user may change in place
  detail: null,                      // what opens on tap, e.g. 'examples'
  freshness: '60s',                  // older than this = stale state
  empty: 'No prices captured for this market yet',
};

// select(contract, rows, { tier: 'read', viewport: 'narrow' }) returns:
// { family: 'change', variant: 'line.step', rule: 'change.4',
//   interactions: ['inspect', 'table', 'range', 'scrub', 'highlight', 'toggle', 'live'],
//   inputs: { n: 412, series: 6, subject: true, interpolation: 'step' } }
```

The only judgement left is answering the family questions, and it is recorded. Two agents who disagree show it as different `firstYes` values in review, settled by adding a precedent row, never by pinning a variant.

## 3. Data profile

The selector reads two things: field types the contract declares, and properties it measures from the rows. Thresholds are defaults kept as named constants in `viz/select.js`.

| Field type | Meaning | Examples |
| --- | --- | --- |
| `time` | An instant or a date | Log date, price capture time |
| `category` | Unordered labels | Spend category, bookmaker, model |
| `ordinal` | Ordered labels | RPE, favourability level, month |
| `quantity` | An additive amount; names a `format` | Energy, money spent, sets, tokens |
| `balance` | A level carried forward; names a `format` | Bankroll, net worth |
| `signed` | A quantity whose sign is direction; names a `format` | Cash flow, P&L |
| `share`, `prob` | Values from 0 to 1 | Macro share, implied probability |
| `rate` | A non-additive ratio; names a `format` | ROI, success rate, pace |
| `media` | An image or a true colour | Garment photo, swatch |
| `region` | A named region of a fixed drawing | Muscle group on a body map |
| `point` | A latitude and longitude | GPS sample, shop location |
| `place` | A named area with a boundary | Country, planning area, postal district |
| `parent`, `source`, `target` | Structure: nesting or links | Subcategory, money flow, relation |

Field attributes are declared once, from closed lists. They carry meaning the rows cannot show.

| Attribute | Values (default first) | Effect |
| --- | --- | --- |
| `interpolation` | `linear`, `step` | Lines draw step-after; reported as `line.step` |
| `aggregation` | `snapshot`, `total`, `cumulative` | `total`: each row totals its period, drawn as bars; `cumulative`: a running total from zero, drawn as an area |
| `better` | `up`, `down` | The axis states the good direction; pace axes invert |
| `readings` | `exact`, `noisy` | Noisy daily readings draw as dots plus a 7-day average |
| `role` | `open`, `high`, `low`, `close`, `lower`, `upper`, `target`, `start`, `end`, `stage`, `state`, `side`, `size`, `weight`, `trip`, `direction` | Names the part a field plays; rules test for roles, never for field names |

Measured properties use these exact formulas, on raw values after filters settle.

| Property | Formula | Used by |
| --- | --- | --- |
| `n` | Rows after filters with a non-null measure | Every family |
| `series` | Distinct non-null series values; 1 when there is no series field | Change, Compare |
| `categories` | Distinct non-null category values; in Distribution these are the groups | Compare, Distribution |
| `regular` | Largest minus smallest time step ≤ 10% of the median step | Composition |
| `wholeSum` | Parts within 0.5% of a declared total, or shares summing to 1 ± 0.005 | Composition |
| `parts`, `depth` | Most parts in any one whole; longest `parent` chain | Composition |
| `mixedSign` | Smallest value < 0 < largest value | Diverging colour |
| `farFromZero` | All values share a sign, and the smallest magnitude exceeds half the largest | Compare |
| `target`, `interval` | A `target` field, or `lower` and `upper` fields, declared and non-null | Status, Compare |
| `measures`, `dims` | Numeric fields declared as measures; other fields except series | Relationship, Images and lookup |
| `nodes`, `density` | Distinct ids across source and target; links ÷ (nodes × (nodes − 1)) | Links and state |
| `track` | `point` rows with a `trip` field, at least 2 per trip, ordered by time | Geography |

Two flags are declared in the contract, never inferred: `exact` (the reader needs exact values) and `subject` (the one series or item the title is about).

Modifiers overlay any family. Each has one fixed drawing so readers learn it once.

| Modifier | Drawn as | Example |
| --- | --- | --- |
| Target or limit | Dashed reference line or band, labelled at its right end | kcal target, budget, SLO, context window |
| Comparison period | Same series in `--viz-muted` behind the current one | This month vs last month |
| Uncertainty | Band in the series colour at 15 to 20% opacity; whiskers (error bars) on discrete items | Forecast interval, ROI confidence interval |
| Forecast or estimate | Dashed continuation after a vertical "now" rule | Projected month-end spend |
| Events | Hairline with a small marker on the x-axis, short label | Bet placed, deploy, payday, injury |
| Partial period | Last bar at 40% opacity with "so far" | Current week's training volume |

## 4. Family templates

Eleven families cover every question; How selection works says which one a question gets. Each family is a template: one component that owns its anatomy and picks a variant from the data profile. Rules are numbered, and the number is the rule id in every trace.

&#91;embedded content: family templates · every family and its variants\]

The glyphs show each family's typical form in the house style: grey first, one accent. The family rules below are the binding definition.

Rules are ordered structure first: time, ordinal measures, small samples and groups are tested before shape rules, so a specialist chart never captures data a structural rule should handle. Each family has a shadowing test (Implementation) proving every row is reachable.

**Multiples wrapper.** After a family's rules pick a variant, one wrapper applies: when groups must be told apart and hue cannot do it (colour is the data, or a domain palette owns the hues), or the variant has no room for groups (`swatch`, `calendar`, `histogram`, `bar.v` counts, `choropleth`, `illustration`), the chart repeats as `multiples`. That means one panel per group, shared scales, the same item order, and up to 12 panels, then the top 11 by `n` plus "Other". The trace reports it as `multiples(<variant>)`.

### Status

Needs one current value per measure; more than one value per measure is a contract error.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `target` with `target.period: 'day'`, tier `glance`, up to 3 measures | `ring` | From 12 o'clock, clockwise; past 100% continues as a darker second lap; number in the centre |
| 2 | `target` | `bullet` | One row per measure; bar from zero; target is a 2 px tick in `--viz-ink`; bands in greys, not traffic lights |
| 3 | `state` role | `kpi` | The state as icon, colour and label, with the time since it changed |
| 4 | otherwise | `kpi` | Value, plus a delta vs a named period with sign and arrow; optional `sparkline` of 7 to 90 points with no axes, never compared across tiles; 4 tiles per row |

Never: gauges, dials, 3D, or rings for open-ended measures such as net worth.

### Change

Needs a `time` field and at least one measure. Every `line` takes the y field's `interpolation`; a step-interpolated `line` is reported as `line.step`.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `n` < 3 | `line`, points only | No connecting line until the third point |
| 2 | `open`, `high`, `low` and `close` roles declared | `candlestick` | Rising periods hollow, falling filled, both muted; accent only on the `subject`; 1 px wicks; past 60 periods, the next coarser period |
| 3 | `series` ≥ 5, no `subject` | `multiples` | Shared scales; equal panels; up to 12, then the top 11 by latest value plus "Other" |
| 4 | `series` ≥ 5 with a `subject` | `line` | Subject in accent and labelled; the rest muted and unlabelled |
| 5 | `aggregation: 'total'` | `bar.v` | Zero baseline; past 31 bars, the next coarser period |
| 6 | `aggregation: 'cumulative'`, `series` = 1 | `area` | Zero baseline |
| 7 | otherwise | `line` | Up to 4 series; direct labels at line ends; points on hover, or always when `n` ≤ 30; gaps for missing data |

Never: dual y-axes, smoothing that invents peaks, or x positioned by sample index.

### Compare

Needs a `category` or `ordinal` field and one measure. "Two values per item" means `series` = 2 with both values present for every item. A budget or goal is a `target` role, not a series: it draws as ticks on the bars. `focus`: `value` (default), `order`, `range`.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | Two values per item, `focus: order`, up to 8 items | `slope` | Labels at both ends; accent only on the `subject` |
| 2 | Two values per item, up to 20 items | `dumbbell` | First value muted, second (or the `subject`) in accent; sorted by the accented value. When the series field has `role: 'direction'`, each row is labelled net giver, net taker or balanced, and no mean is drawn |
| 3 | `series` 2 to 4, up to 12 items | `bar.grouped` | Horizontal groups, series in a fixed order with entity colours; items sorted by the first series |
| 4 | `series` > 1 | `multiples` | One `bar.h` panel per series, shared scale and item order |
| 5 | `interval`, `focus: range` | `span` | One bar from `lower` to `upper` per item, ends marked; sorted by width; past 20 items, the top 19 by width plus "Other" |
| 6 | `categories` > 20 | `bar.h` | Top 19 by value plus "Other"; the full list in the table view |
| 7 | `farFromZero` | `dot` | Axis may start above zero (dots only); faint rule from label to dot |
| 8 | `ordinal` field, up to 8 categories, `viewport: wide` | `bar.v` | In category order |
| 9 | otherwise | `bar.h` | Sorted by value, except `ordinal` fields, which keep their order; zero baseline; target ticks when a `target` is declared; values on bars or an axis, not both |

Never: pies or radar for ranking, or grouped bars beyond 3 items.

### Composition

Needs parts with `wholeSum`, or, for `focus: contribution`, a start total, an end total and signed steps between them. `focus`: `share` (default), `amount`, `contribution`.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `focus: contribution` | `waterfall` | Up to 12 steps; totals muted; increases `--viz-good`, decreases `--viz-bad`, both at reduced opacity; connectors between steps |
| 2 | `time` field, `focus: share` | `bar.stacked100` | One bar per period; past 5 parts, the top 4 by total plus "Other" |
| 3 | `time` field, `focus: amount`, `regular`, not `aggregation: 'total'`, up to 5 parts | `area.stacked` | Largest part at the bottom; no translucent overlaps |
| 4 | `time` field | `bar.stacked` | Total labelled on each bar; past 5 parts, the top 4 by total plus "Other" |
| 5 | `depth` ≥ 2, or `parts` > 20 | `treemap` | Area is value; 2 levels on screen, drill for more; colour by top-level group |
| 6 | `parts` > 5 | `bar.h` | Sorted by value, labelled as % of the whole; the total in the headline |
| 7 | tier `glance` | `donut` | Sorted clockwise from 12 o'clock; total in the centre |
| 8 | otherwise | `bar.stacked100` | One bar; largest part on the baseline; same order everywhere; 1 px gaps |

Never: pies past 5 slices, exploded or 3D slices, stacked bars for signed steps, or streamgraphs.

### Distribution

Needs one row per observation of one measure. Groups are the values of the category field. `focus`: `shape` (default), `percentile`.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | Measure is `ordinal` | `bar.v` | Count per level, levels in order; groups through the multiples wrapper |
| 2 | `focus: percentile` | `ecdf` | Up to 5 groups, then the top 4 by `n` plus "Other" |
| 3 | 2 or more groups, any with `n` < 20 | `strip` | One row per group; beeswarm with a fixed seed; median tick |
| 4 | 2 or 3 groups, `n` ≥ 200 in each | `density` | Overlaid outlines, fills at 15% opacity; Silverman bandwidth, stated; median ticks on the axis |
| 5 | 2 to 12 groups, `n` ≥ 100 in each, tier `explore` | `violin` | Same scale for every group; median and quartiles inside; Silverman bandwidth, stated |
| 6 | 2 or more groups | `box` | Up to 12 groups by `n`, the rest as "Other"; strip overlay when `n` < 100; whiskers at 1.5 × IQR, stated |
| 7 | `n` < 30 | `strip` | Beeswarm with a fixed seed; median tick |
| 8 | otherwise | `histogram` | Freedman–Diaconis bin width, stated; touching bars; median as a reference line |

Never: a mean without its spread.

### Relationship

Needs two or more measures per item; measures are used in declared order. `focus`: `association` (default), `calibration`, `path`.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `focus: calibration`, with a `prob` prediction and a binary outcome | `calibration` | 10 equal-width bins; y = x reference diagonal; n per bin beneath; bins with n < 20 flagged |
| 2 | `focus: path`, with a `time` field ordering the items | `scatter.connected` | Start and end labelled |
| 3 | `measures` ≥ 4, tier `explore` | `parallel` | One vertical axis per measure, labelled with its unit; lines muted, the `subject` in accent; brushing an axis filters |
| 4 | `n` > 2,000 | `scatter` with a density layer | First two measures; hexbin beneath the points; further measures in the tooltip |
| 5 | A measure with `role: 'size'` | `bubble` | Area, not radius, is the size measure |
| 6 | otherwise | `scatter` | First two measures; further measures in the tooltip; units on both axes; a trend line only with its method named |

Never: dual-axis lines used to imply correlation.

### Pattern

Needs one measure over two dimensions, or over dates.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | A `time` field at day grain, one value per date | `calendar` | Weeks as columns, locale week start; 53 weeks `wide`, 16 `narrow`; 5 ordinal steps; unlogged days outlined; `media` per day shows thumbnails instead of colour |
| 2 | The dimensions are hour of day and day of week | `heatmap` | 24 × 7 grid |
| 3 | otherwise | `heatmap` | Rows and columns in category order, else sorted by row total; up to 50 × 50 `wide`, scroll `narrow`; sequential scale, diverging only around a declared midpoint; cells under the sample threshold hatched |

Never: rainbow scales, or radial and polar clocks.

### Schedule and flow

Needs spans (`start` and `end` roles) or links (`source` and `target`).

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | Spans with a `parent` | `trace` | Indented by parent; duration bars; errors marked by icon and colour; collapse past 200 spans |
| 2 | Spans | `timeline` | Linear time; "now" rule in accent; milestones as diamonds; up to 30 rows, sorted by start |
| 3 | Links whose nodes have `role: 'stage'` and form one chain | `funnel` | Width proportional to count; conversion between stages labelled; up to 7 stages |
| 4 | otherwise | `sankey` | Sources left, sinks right, nodes sorted by total; up to 25 nodes, the smallest grouped as "Other"; equal widths when links carry no quantity |

Never: chord diagrams, or span bars without a true time scale.

### Links and state

Needs several entities with a `state` role, or links between entities. One entity's state belongs to Status.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `state` with a `time` field | `status-strip` | One row per entity, time across, worst first |
| 2 | `state` | `status-grid` | Worst first, then by label; state by icon, colour and label; a legend names each state; up to 200 cells |
| 3 | `nodes` > 50, or `nodes` > 20 with `density` > 0.3 | `adjacency` | Rows and columns in the same order; link type by cell symbol as well as colour |
| 4 | otherwise | `network` | Layout, first that applies: bipartite when nodes carry `side` (two fixed grids, links across); tree for `parent` links; arcs for `ordinal` nodes; otherwise a ring sorted by label. Past 8 links, the 8 with the highest `weight` show and the rest sit behind a toggle. Link type by line style plus label |

Never: force layouts for fixed symbolic sets, or state and link type shown by colour alone.

### Images and lookup

Needs `exact`, or `media` or `region` fields. `focus`: `look` (default), `share`.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `exact`, one value | `kpi` | As in Status |
| 2 | `exact`, `dims` = 2 | `table.heat` | Numbers inside coloured cells |
| 3 | `exact` | `table` | Numbers right-aligned in tabular figures; units in headers; sortable; one inline `sparkline` or bar column allowed |
| 4 | `region` field | `illustration` | The drawing in neutral outline; regions filled on the sequential scale with a legend; region names on hover |
| 5 | `media` colours, `focus: share` | `swatch` | Width proportional to share; true colours, name on hover; up to 8 plus "Other"; one row per group |
| 6 | `media` | `board` | Neutral background; consistent crop and aspect; metadata chips below; up to 12 per view |
| 7 | otherwise | `table` | As rule 3 |

Never: token colours standing in for real colours, or a chart with every point labelled.

### Geography

Needs `point` or `place` fields. Places that are not the point of the question never reach this family: they are categories, and question 2 sends them on.

| # | When | Variant | Variant rules |
| --- | --- | --- | --- |
| 1 | `track` | `route` | Path coloured by one measure on the sequential scale (e.g. pace); start and end marked; privacy zones trim the path near home and work |
| 2 | `source` and `target` locations | `flow.map` | Curved arcs; width proportional to quantity, equal widths when there is none; up to 30 flows, the smallest grouped |
| 3 | `place` rows with a `share`, `prob` or `rate` | `choropleth` | 5 quantile classes on the sequential scale, or diverging around a declared midpoint; areas without data hatched; legend shows class breaks |
| 4 | A `quantity` measure | `bubble.map` | Circle area proportional to value at the place's centre; muted with an outline, the `subject` in accent; up to 200 bubbles |
| 5 | `point` rows, `n` > 1,000 | `dot.map` | Hexbin density at low zoom, dots at high zoom |
| 6 | otherwise | `dot.map` | One muted dot per row, `place` rows at their centres; overlapping dots cluster with a count |

The basemap is a neutral greyscale vector style with labels only for orientation. Use Web Mercator at city scale and an equal-area projection for world choropleths.

Never: raw counts on a choropleth (they map population, not the measure), 3D extrusions, rainbow scales, satellite basemaps, or precise home and work locations shown unblurred.

## 5. Data Viz Catalogue coverage

All 60 methods in [The Data Visualisation Catalogue](https://datavizcatalogue.com/) map to a family here: as a variant, as a case another variant covers, or as excluded with a reason. Six are adopted as new variants. The five map methods form the Geography family. Each method links to its catalogue page for the illustration and anatomy; those illustrations belong to the catalogue and are not copied here.

&#91;embedded content: new variants · drawn in the house style from their rules\]

Each glyph is drawn from the variant's rule in the family tables, grey first with one accent. The linked catalogue page shows the method's own illustration.

### By catalogue function

| Catalogue function | Family here |
| --- | --- |
| [Comparisons](https://datavizcatalogue.com/search/comparisons.html) | Compare, Change |
| [Proportions](https://datavizcatalogue.com/search/proportions.html) | Composition, Compare |
| [Relationships](https://datavizcatalogue.com/search/relationships.html) | Relationship, Links and state |
| [Hierarchy](https://datavizcatalogue.com/search/hierarchy.html) | Composition (`depth`), Links and state (tree layout) |
| [Part-to-a-whole](https://datavizcatalogue.com/search/part_to_a_whole.html) | Composition |
| [Distribution](https://datavizcatalogue.com/search/distribution.html) | Distribution |
| [Patterns](https://datavizcatalogue.com/search/patterns.html) | Pattern |
| [Range](https://datavizcatalogue.com/search/range.html) | Compare (`span`), the uncertainty modifier |
| [Data over time](https://datavizcatalogue.com/search/time.html) | Change, Schedule and flow |
| [Movement or flow](https://datavizcatalogue.com/search/movement.html) | Schedule and flow |
| [Processes & methods](https://datavizcatalogue.com/search/methods.html) | Schedule and flow; process diagrams are out of scope |
| [Reference tool](https://datavizcatalogue.com/search/reference.html) | Images and lookup |
| [Analysing text](https://datavizcatalogue.com/search/text.html) | Compare, as term counts |
| [Location](https://datavizcatalogue.com/search/location.html) | Geography |
| [Concepts](https://datavizcatalogue.com/search/concepts.html), [How things work](https://datavizcatalogue.com/search/how_things_work.html) | Out of scope: explanatory diagrams, not data |

### By method

| Method | Family | In this spec |
| --- | --- | --- |
| [Arc Diagram](https://datavizcatalogue.com/methods/arc_diagram.html) | Links and state | Covered: `network` with an arc layout when nodes have a natural order |
| [Area Graph](https://datavizcatalogue.com/methods/area_graph.html) | Change | Variant `area` |
| [Bar Chart](https://datavizcatalogue.com/methods/bar_chart.html) | Compare | Variants `bar.h`, `bar.v` |
| [Box & Whisker Plot](https://datavizcatalogue.com/methods/box_plot.html) | Distribution | Variant `box` |
| [Brainstorm](https://datavizcatalogue.com/methods/brainstorm.html) | — | Out of scope: concept diagram |
| [Bubble Chart](https://datavizcatalogue.com/methods/bubble_chart.html) | Relationship | Variant `bubble` |
| [Bubble Map](https://datavizcatalogue.com/methods/bubble_map.html) | Geography | Variant `bubble.map` |
| [Bullet Graph](https://datavizcatalogue.com/methods/bullet_graph.html) | Status | Variant `bullet` |
| [Calendar](https://datavizcatalogue.com/methods/calendar.html) | Pattern | Variant `calendar` |
| [Candlestick Chart](https://datavizcatalogue.com/methods/candlestick_chart.html) | Change | New variant `candlestick` |
| [Chord Diagram](https://datavizcatalogue.com/methods/chord_diagram.html) | Schedule and flow | Excluded: ribbons hide magnitudes; use `sankey` or `adjacency` |
| [Choropleth Map](https://datavizcatalogue.com/methods/choropleth.html) | Geography | Variant `choropleth` |
| [Circle Packing](https://datavizcatalogue.com/methods/circle_packing.html) | Composition | Excluded: circle areas compare poorly; use `treemap` |
| [Connection Map](https://datavizcatalogue.com/methods/connection_map.html) | Geography | Covered by `flow.map` with equal widths |
| [Density Plot](https://datavizcatalogue.com/methods/density_plot.html) | Distribution | New variant `density` |
| [Donut Chart](https://datavizcatalogue.com/methods/donut_chart.html) | Composition | Variant `donut`, glance tier only |
| [Dot Map](https://datavizcatalogue.com/methods/dot_map.html) | Geography | Variant `dot.map` |
| [Dot Matrix Chart](https://datavizcatalogue.com/methods/dot_matrix_chart.html) | Composition | Excluded: counting dots is slower than reading a bar; use `bar.stacked100` |
| [Error Bars](https://datavizcatalogue.com/methods/error_bars.html) | Modifier | Covered: the uncertainty modifier on discrete items |
| [Flow Chart](https://datavizcatalogue.com/methods/flow_chart.html) | — | Out of scope: process diagram |
| [Flow Map](https://datavizcatalogue.com/methods/flow_map.html) | Geography | Variant `flow.map` |
| [Gantt Chart](https://datavizcatalogue.com/methods/gantt_chart.html) | Schedule and flow | Covered by `timeline` |
| [Heatmap](https://datavizcatalogue.com/methods/heatmap.html) | Pattern | Variant `heatmap` |
| [Histogram](https://datavizcatalogue.com/methods/histogram.html) | Distribution | Variant `histogram` |
| [Illustration Diagram](https://datavizcatalogue.com/methods/illustration_diagram.html) | Images and lookup | New variant `illustration` |
| [Kagi Chart](https://datavizcatalogue.com/methods/kagi_chart.html) | Change | Excluded: drops the time axis; use `line.step` or `candlestick` |
| [Line Graph](https://datavizcatalogue.com/methods/line_graph.html) | Change | Variant `line` |
| [Marimekko Chart](https://datavizcatalogue.com/methods/marimekko_chart.html) | Composition | Excluded: width and height both carry values; use `bar.stacked100` per group |
| [Multi-set Bar Chart](https://datavizcatalogue.com/methods/multiset_barchart.html) | Compare | Variant `bar.grouped` up to 4 series; `multiples` beyond |
| [Network Diagram](https://datavizcatalogue.com/methods/network_diagram.html) | Links and state | Variant `network` |
| [Nightingale Rose Chart](https://datavizcatalogue.com/methods/nightingale_rose_chart.html) | Composition | Excluded: polar areas distort; use `bar.v` |
| [Non-ribbon Chord Diagram](https://datavizcatalogue.com/methods/non_ribbon_chord_diagram.html) | Links and state | Excluded: use `network` or `adjacency` |
| [Open-high-low-close Chart](https://datavizcatalogue.com/methods/OHLC_chart.html) | Change | Covered by `candlestick`, same data |
| [Parallel Coordinates Plot](https://datavizcatalogue.com/methods/parallel_coordinates.html) | Relationship | New variant `parallel` |
| [Parallel Sets](https://datavizcatalogue.com/methods/parallel_sets.html) | Schedule and flow | Covered by `sankey` with one column per stage |
| [Pictogram Chart](https://datavizcatalogue.com/methods/pictogram.html) | Compare | Excluded: decoration over precision; use `bar.h` |
| [Pie Chart](https://datavizcatalogue.com/methods/pie_chart.html) | Composition | Covered by `donut`; pies otherwise excluded |
| [Point & Figure Chart](https://datavizcatalogue.com/methods/point_and_figure_chart.html) | Change | Excluded: drops the time axis; use `candlestick` |
| [Population Pyramid](https://datavizcatalogue.com/methods/population_pyramid.html) | Compare | Covered: mirrored `bar.h` about zero |
| [Proportional Area Chart](https://datavizcatalogue.com/methods/area_chart.html) | Compare | Excluded: areas compare poorly; use `bar.h` |
| [Radar Chart](https://datavizcatalogue.com/methods/radar_chart.html) | Compare | Excluded: the shape depends on axis order; use `bar.h` or `multiples` |
| [Radial Bar Chart](https://datavizcatalogue.com/methods/radial_bar_chart.html) | Compare | Excluded: outer bars look longer; use `bar.h` |
| [Radial Column Chart](https://datavizcatalogue.com/methods/radial_column_chart.html) | Change | Excluded: polar distortion; use `bar.v` |
| [Sankey Diagram](https://datavizcatalogue.com/methods/sankey_diagram.html) | Schedule and flow | Variant `sankey` |
| [Scatterplot](https://datavizcatalogue.com/methods/scatterplot.html) | Relationship | Variant `scatter` |
| [Span Chart](https://datavizcatalogue.com/methods/span_chart.html) | Compare | New variant `span` |
| [Spiral Plot](https://datavizcatalogue.com/methods/spiral_plot.html) | Pattern | Excluded: values are hard to read; use `calendar` or an hour × weekday `heatmap` |
| [Stacked Area Graph](https://datavizcatalogue.com/methods/stacked_area_graph.html) | Composition | Variant `area.stacked` |
| [Stacked Bar Graph](https://datavizcatalogue.com/methods/stacked_bar_graph.html) | Composition | Variants `bar.stacked`, `bar.stacked100` |
| [Stem & Leaf Plot](https://datavizcatalogue.com/methods/stem_and_leaf_plot.html) | Distribution | Excluded: use `strip` or `histogram` |
| [Stream Graph](https://datavizcatalogue.com/methods/stream_graph.html) | Composition | Excluded: no stable baseline |
| [Sunburst Diagram](https://datavizcatalogue.com/methods/sunburst_diagram.html) | Composition | Excluded: outer rings exaggerate; use `treemap` |
| [Tally Chart](https://datavizcatalogue.com/methods/tally_chart.html) | Compare | Excluded: use `bar.h` with counts |
| [Timeline](https://datavizcatalogue.com/methods/timeline.html) | Schedule and flow | Variant `timeline` |
| [Timetable](https://datavizcatalogue.com/methods/timetable.html) | Images and lookup | Covered by `table` |
| [Tree Diagram](https://datavizcatalogue.com/methods/tree_diagram.html) | Links and state | Covered by `network` with a tree layout |
| [Treemap](https://datavizcatalogue.com/methods/treemap.html) | Composition | Variant `treemap` |
| [Venn Diagram](https://datavizcatalogue.com/methods/venn_diagram.html) | Links and state | Excluded: misleads beyond 3 sets; show intersections as `bar.h` or `table` |
| [Violin Plot](https://datavizcatalogue.com/methods/violin_plot.html) | Distribution | New variant `violin` |
| [Word Cloud](https://datavizcatalogue.com/methods/wordcloud.html) | Compare | Excluded: word size cannot be read as a value; use `bar.h` of term counts |

## 6. Visual tokens

Grey first: data starts in `--viz-muted` and each chart gets one accent, on what its title is about. Colour beyond that must earn its place by meaning (good vs bad) or by entity (a category that keeps its colour everywhere).

### Colour roles

| Token | Role | Light | Dark |
| --- | --- | --- | --- |
| `--viz-surface` | Chart background | white | neutral-950 |
| `--viz-ink` | Titles, values, target ticks | neutral-900 | neutral-100 |
| `--viz-ink-quiet` | Subtitles, axis labels, annotations | neutral-500 | neutral-400 |
| `--viz-muted` | Default data, context series, comparison period | neutral-400 | neutral-500 |
| `--viz-accent` | The one series or item the title is about | blue-600 | blue-400 |
| `--viz-reference` | Targets, limits, baselines (always dashed) | neutral-500 | neutral-400 |
| `--viz-grid` | Gridlines | neutral-200 | neutral-800 |
| `--viz-good` | Surplus, profit, healthy, PR | green-700 | green-400 |
| `--viz-bad` | Deficit, loss, failing | red-700 | red-400 |
| `--viz-warn` | Degraded, near a limit, stale | amber-600 | amber-400 |

Names are Tailwind 4 palette steps. `--viz-good` and `--viz-bad` always travel with a sign, arrow or word, so meaning survives colour-blindness and greyscale.

### Palettes

- **Categorical** (`--viz-cat-1` to `--viz-cat-8`): Okabe–Ito, in this order: blue `#0072B2`, orange `#E69F00`, bluish green `#009E73`, vermillion `#D55E00`, sky blue `#56B4E9`, reddish purple `#CC79A7`, yellow `#F0E442`, and neutral-700 (neutral-300 in dark). Yellow is for fills with an outline only. Categorical charts use these and no accent.
- **Sequential**: one hue, blue-100 to blue-800. Ordinal data (calendar steps, favourability levels) uses exactly 5 steps; continuous heatmaps with a wide range use viridis.
- **Diverging**: vermillion, neutral-200, blue, around a midpoint that means something (0, the target, 50%). Use `--viz-bad` and `--viz-good` as the ends only when the sign itself is good or bad.

### Entity colours

An entity's colour is assigned once, stored with the entity, and reused in every chart. It is never derived from array position.

| Entity set | Colours |
| --- | --- |
| Domain sets with traditional colours, e.g. the five elements | The tradition wins: Wood green-600, Fire red-600, Earth amber-700, Metal slate-400, Water blue-800 (blue-400 in dark) |
| Fixed domain sets, e.g. macros | Assigned once in the registry: protein cat-1, carbs cat-2, fat cat-3, fibre cat-5, alcohol cat-6 |
| User-created sets, e.g. spend categories, bookmakers, models, projects | Next free cat colour at creation, persisted; past 8, the top 7 by value keep colours and the rest share `--viz-muted` as "Other" |
| `media` fields, e.g. garments | True colour sampled from the item; never a token |

When a set's traditional colours use red or green as names rather than verdicts, screens showing that set express good and bad with words and icons, never red and green. On those screens the set owns the hues, so emphasis moves to weight (2.5 px ink lines, bold labels) and ordinal scales use a grey ramp.

### Type

| Element | Size / weight | Colour |
| --- | --- | --- |
| Chart title | 15 / 600 | `--viz-ink` |
| Headline (computed finding) | 13 / 500 | `--viz-ink` |
| Axis tick labels | 12 (11 minimum on mobile) | `--viz-ink-quiet` |
| Direct labels | 12 / 500 | Series colour or `--viz-ink` |
| Annotations, footer | 11 | `--viz-ink-quiet` |
| KPI value | 28 / 600 (24 on mobile) | `--viz-ink` |
| KPI delta | 13 / 500 | `--viz-good` or `--viz-bad`, with sign |

All numbers use tabular lining figures (`font-variant-numeric: tabular-nums`) in the UI font. No condensed or italic numerals.

### Marks and spacing

- Lines: 2 px for accent, 1.5 px for context. Dots: radius 3, radius 4 when highlighted.
- Bars: band padding 0.25; 2 px radius on the value end only.
- Gridlines: 1 px `--viz-grid` on the value axis only. No chart borders, shadows, gradients or 3D.
- Reference lines: 1 px, dash `4 3`, `--viz-reference`, label at the right end.
- Touch hit areas: at least 44 × 44 px, larger than the visible mark when needed.
- Card padding: 16 px on mobile, 24 px on desktop; all chart spacing on an 8 px grid.

## 7. Chart anatomy

Every chart card has the same five parts in the same places, so a reader who learns one card can read them all.

1. **Title**: the measure and its scope, "Net worth · 12 months". A static report chart may state its finding instead.
2. **Headline**: the finding with its number, computed from the data at render time: "+S$4,120 (+3.2%) since January". Never hard-coded.
3. **Controls**: range chips and toggles at the top right, in the same order on every screen.
4. **Plot**: marks, direct labels, references, events.
5. **Footer**: source, as-of time and any unit note: "6 books · as of 14:05 SGT".

&#91;embedded content: chart card anatomy · 5 parts, illustrative\]

The numbered parts match the list above. The accent goes to the one series the title names; the target is dashed and the event is a hairline, as the modifier table defines.

### Axes

- Bars, areas and anything stacked start at zero. Lines and dots may fit the data range, and then show no zero line.
- 3 to 6 ticks at round steps. The unit appears once, in the subtitle or on the top tick ("S$k").
- No y-axis line; gridlines carry the scale. The x baseline is 1 px `--viz-ink-quiet`.
- Time is linear: equal durations take equal space, and irregular samples sit at their true timestamps.
- Log scales only for multiplicative data, always labelled "log scale".
- Lower-is-better measures say which way is good on the axis, for example an inverted pace axis marked "faster ↑".

### Labels, legends, events

- Label line ends and bar ends directly. A legend appears only past 4 series or when direct labels collide; it sits above the plot, in drawing order.
- Label only the points the finding rests on: the last value, the peak, a PR, the bet, the deploy.
- Values go on the marks or on an axis, never both.
- No label overlaps a mark or another label; move it to open space with a leader line, or leave it to the tooltip.
- Events are a hairline with a small marker at the x-axis and a label of 2 words at most. More than 5 in view collapse into a count marker.

### Numbers and dates

| Quantity | `format` key | Axis (compact) | Label and tooltip | Rule |
| --- | --- | --- | --- | --- |
| Money | `money` | S$12k | S$12,345.60 (KPI: S$12,346) | Base currency SGD; others by ISO code with the SGD value in the tooltip; negatives use a true minus, −S$120 |
| Share of a whole | `share` | 40% | 40.2% | 0 dp on axes, 1 dp in labels |
| Probability | `prob` | 45% | 45.3% | Never more precision than the model supports |
| Decimal odds | `odds` | Not plotted | 2.10 (implied 47.6%) | Display format is a user setting; charts always plot implied probability |
| Energy | `kcal` | 2k | 1,840 kcal | Integers |
| Body mass | `mass` | 72 | 72.4 kg | 1 dp |
| Duration, pace | `duration`, `pace` | 45m | 1h 05m · 5:12 /km | Pace as mm:ss |
| Tokens | `tokens` | 120k | 124,500 tokens | Compact above 10,000 on axes |
| Latency | `latency` | 200 ms | 212 ms · 1.24 s | Seconds from 1,000 ms |
| Counts | `count` | 1.2k | 1,240 | Thousands separators always |
| Dates and times | `datetime` | 17 Oct · Oct · 2026 | Sat 17 Oct 2026, 14:05 SGT | Day-month order, 24-hour time, device time zone; events in another zone add its abbreviation |

## 8. Interaction, density and screens

Every chart declares one of three density tiers in its contract; the tier, not the app, decides how much the chart shows and how it responds.

| Tier | Where | Shows | Interactions |
| --- | --- | --- | --- |
| `glance` | Home cards, widgets, list rows | `kpi`, `sparkline`, `ring`, `donut`, one mini chart; no axes | None; a tap opens the read view |
| `read` | App pages | Full anatomy, one question per chart | Rules 1 to 11, 16 and 17 below; at most 3 visible controls |
| `explore` | Analysis views, wide first | Multiples, filters, comparisons | Every rule below |

### Selecting interactions

Interactions are selected like variants: fixed rules over the contract, profile and context, with no judgement at render time. A chart must answer its question with no interaction at all; each interaction serves one named follow-up question. Rules are additive: every rule that matches adds its interaction, and the set is returned in the trace.

| # | When | Adds | Follow-up it answers |
| --- | --- | --- | --- |
| 1 | tier `read` or `explore` | `inspect`, `table` | What exactly is this value? |
| 2 | A `time` field | `range` | What about another period? |
| 3 | A `time` x-axis on `line`, `line.step`, `area`, `area.stacked`, `bar.v`, `bar.stacked` or `candlestick` | `scrub` | What were all the values at this moment? |
| 4 | Another chart on the screen shares the x field | `sync` | What happened elsewhere at the same moment? |
| 5 | `series` ≥ 3, or `multiples` | `highlight` | Which one is this? |
| 6 | `series` 2 to 12 | `toggle` | What does it look like without that one? |
| 7 | `bar.h`, `dot` or `table` with more than 8 rows | `sort` | What leads on another measure? |
| 8 | `depth` ≥ 2 | `drill` | What is inside this part? |
| 9 | A comparison period declared | `compare` | How does it differ from last period? |
| 10 | `detail` declared | `detail` | What does this mean in practice? |
| 11 | `freshness` ≤ 60 s | `live` | What is it right now? |
| 12 | tier `explore`, `filters` declared | `filter` | What about only part of the data? |
| 13 | tier `explore`, a continuous x-axis with `n` > 500 | `zoom` | What happens in this stretch? |
| 14 | tier `explore`, another chart on the screen shares a field | `link` | How does this subset look in the other charts? |
| 15 | tier `explore`, a `time` field that is not on an axis | `playback` | How did it evolve? |
| 16 | `parameters` declared | `whatif` | What if I change this input? |
| 17 | `editable` fields declared | `edit` | Can I set it here? |

At tier `read`, at most 3 controls are visible (range chips, toggles, compare, sliders); the rest move to the chart's overflow menu in rule order. The contract's `interactions` may remove items from the set, never add them, and removals are traced.

### Interaction catalogue

| Interaction | Wide viewport (pointer) | Narrow viewport (touch) | Rules |
| --- | --- | --- | --- |
| `inspect` | Hover tooltip | Tap to pin, tap elsewhere to clear | Exact value with unit, date and series; one shared tooltip per x on time charts |
| `table` | "View as table" | Same | Same rows and formats as the chart; the screen-reader path |
| `range` | Chips at top right | Same | Presets by cadence: 1h · 24h · 7d · 30d for data arriving in seconds or minutes; 1W · 1M · 3M · 1Y · All for daily data; the event's own window when the data belongs to one event |
| `scrub` | Crosshair follows the pointer | Drag along the chart | Reads every series at one x |
| `sync` | Crosshair moves in every chart sharing x | Same | Only within one screen |
| `highlight` | Hover a series or item | Tap | The rest drop to `--viz-muted`; title and headline stay |
| `toggle` | Click a legend entry | Tap a legend entry | At least one series stays on; hidden entries struck through |
| `sort` | Column header or sort menu | Sort menu | Starts from the variant's sort; the active sort is labelled |
| `drill` | Click a part | Tap a part | A breadcrumb shows the path; back goes up one level |
| `compare` | "vs last period" toggle | Same | Previous period in `--viz-muted` behind the current one |
| `detail` | Click opens a side drawer | Tap opens a bottom sheet | Content named by `detail`, such as worked examples |
| `live` | Updates in place | Same | No entry animation; a changed value flashes for 1 s; live dot with the last update time; pauses while the user interacts |
| `filter` | Chips above the chart | Filter sheet | Active filters as removable chips |
| `zoom` | Brush on the x-axis, with an overview strip | Range chips plus the overview strip | Reset restores the full extent; charts never capture pinch-zoom |
| `link` | Brush or click selects | Tap selects | Selection in accent in the source chart; other charts redraw on the subset |
| `playback` | Play button and time slider | Same | Never autoplays; under `prefers-reduced-motion`, the slider only |
| `whatif` | Sliders beside the chart | Sliders below the chart | Base case marked; the headline states the result vs base; steps snap to the declared `step` |
| `edit` | Drag handles, such as a target line | Same, with 44 px handles | Writes through the app with undo; validated inline |

`filter`, `drill` and `link` change the rows, so selection re-runs on the subset: a filtered chart can change variant, such as `histogram` to `strip`, and the trace records why.

### State and motion

- Each screen keeps one serialisable interaction state (range, filters, drill path, toggles, sort, parameters), mirrored to the URL. The same URL gives the same screen and the same charts.
- Charts read the state and never own it; linked charts share it.
- A Reset control appears whenever the state differs from the default.
- `whatif` changes only the view. `edit` is the only interaction that writes data, and it always offers undo.
- Response budgets: 100 ms for `inspect`, `scrub` and `highlight`; 300 ms for `filter`, `drill` and `whatif`. Slower updates show the chart's loading skeleton, never a spinner over stale marks.
- Transitions last 250 ms at most, ease-out, and are skipped under `prefers-reduced-motion`.

### Worked interaction sets

| Chart | Contract and context | Interaction set | Why |
| --- | --- | --- | --- |
| Price movement (`change.4`) | tier `read`, `freshness: '60s'` | `inspect`, `table`, `range`, `scrub`, `highlight`, `toggle`, `live` | 6 series on a time axis, refreshed within a minute |
| Budget by category (`status.2`) | tier `read`, `editable: ['target']` | `inspect`, `table`, `edit` | Drag each target tick to set that budget |
| Spending by category, nested (`composition.5`) | tier `read`, `depth` = 2 | `inspect`, `table`, `drill` | Tap a category to see its subcategories |
| Bankroll projection (`change.7`) | tier `read`, `parameters`: stake %, edge | `inspect`, `table`, `range`, `scrub`, `whatif` | Sliders show how staking changes the projected drawdown |
| Harness health: success rate, latency, cost | tier `explore`, 3 charts sharing time, `n` > 500, `filters`: project, model | `inspect`, `table`, `range`, `scrub`, `sync`, `filter`, `zoom`, `link` | One screen to trace a regression across charts |
| Favourability by direction and month (`pattern.3`) | tier `read`, `detail: 'examples'` | `inspect`, `table`, `range`, `detail` | Each cell opens its worked examples |

### Wide and narrow viewports

| Concern | Wide (≥ 768 px) | Narrow (< 768 px) |
| --- | --- | --- |
| Chart height | 240 to 360 px | 180 to 240 px |
| Categories | `bar.v` allowed up to 8 bars | `bar.h` always |
| X-axis ticks | Up to 8 | Up to 4 |
| Legend | Above the plot | Above the plot, or direct labels only |
| `multiples` | 3 or 4 per row | 1 or 2 per row |
| `heatmap`, `calendar` | Full extent | Horizontal scroll with sticky row labels; `calendar` shows the last 16 weeks |
| Dashboards | 12-column grid, 2 to 4 cards per row | One column; `kpi` tiles 2 per row |
| `sankey`, `network` | Full | Top flows plus "Other", or swap to `bar.h` |

### Accessibility

- Text contrast at least 4.5:1; marks at least 3:1 against `--viz-surface` (WCAG 2.2, 1.4.3 and 1.4.11).
- Meaning is never carried by colour alone: add a sign, icon, label, dash pattern or position.
- The SVG root has `role="img"` and an `aria-label` made of the title and the computed headline.
- Every interaction is reachable by keyboard, in rule order; arrow keys move point to point, with the tooltip as the focus readout.
- Filters, drills, live updates and what-if results are announced through a polite `aria-live` region.
- Every drag (`edit`, `zoom`, `whatif`) has a keyboard and tap alternative: steppers, inputs or range chips.

## 9. Data states

A chart is specified for every state below, not just the happy path. Missing data is never drawn as zero.

| State | Trigger | Render |
| --- | --- | --- |
| Loading | Fetch in flight | Skeleton in the chart's own shape at its final size; no spinner, no layout shift |
| Empty, new | No data has ever existed | One line saying what will appear, plus the action: "Log a meal to see today's macros" |
| Empty, filtered | Filters exclude everything | "No bets match these filters" plus a reset control |
| Sparse | Below the chart's minimum n | The family's rules pick a smaller variant: under 3 points, dots without a line; under 30 observations, `strip` instead of `histogram`; thin heatmap cells hatched with n shown |
| Gap | A period with no record | A break in the line or an outlined cell. Unlogged meals are not 0 kcal; a missed check-in is not 0 kg |
| Partial period | The current day, week or month is incomplete | Last bar at 40% opacity with "so far"; deltas compare like with like (month to date vs the same days last month) |
| Stale | Older than the contract's `freshness` | As-of time turns `--viz-warn` with a "stale" chip; a suspended odds market says "suspended" |
| Error | Fetch failed | Last good data stays, muted, with an inline message and retry inside the chart frame |
| Estimated | Forecast, model output or inferred value | Dashed line or uncertainty band, labelled "est." |
| Interpretive | Readings with no measured ground truth (BaZi) | Ordinal levels only: no decimals, no smoothing, no trend lines |

## 10. Measure conventions

Conventions change how the chosen variant is drawn (scale, transform, marks, labels), never which variant is chosen. When a convention and a rule seem to disagree, the rule picks the variant and the convention styles it.

| Measure | Convention | Why | Example |
| --- | --- | --- | --- |
| Odds | Plot implied probability (1 / decimal odds); odds only in labels, in the user's format | Probability is linear and comparable; odds are not | Bookmaker prices |
| `prob` forecasts | Intervals as bands; precision capped at what the model supports | A single number hides how wrong it can be | Month-end spend |
| `signed` money | Signed and currency-prefixed; in and out as mirrored bars about zero; `--viz-good` and `--viz-bad` only with a sign | Direction is read first | Cash flow, P&L |
| `readings: 'noisy'` | Raw readings as dots plus a 7-day moving-average line | Daily noise exceeds weekly change | Body weight |
| `better: 'down'` | Good direction stated on the axis; pace on an inverted axis marked "faster ↑" | Readers assume up is good | Pace, latency, cost |
| `balance` | Line, with drawdown shaded from the running peak | Shows the level and the worst dip | Bankroll, net worth |
| Targets and limits | Reference line or band, labelled with its value | The reader checks the series against it | Budget, SLO, context window |
| Percentile fields | p50, p95 and p99 together; never a mean alone | Averages hide tails | Latency |
| `ordinal` and interpretive scores | 5 levels, shown as their words on every axis and legend; no decimals, smoothing or trend lines | A number or a line implies measurement that does not exist | Favourability, RPE |
| Wins and losses | Equal visual weight; no celebration animation | Analysis stays honest about variance | Bet results |
| Small samples | n beside every rate; cells and bins with n < 20 hatched or muted | ROI on 12 bets is noise | ROI by league |
| `media` colour | True colour in a neutral frame; groups follow the multiples wrapper, never a hue | The colour is the data | Garments |
| Colour measures | OKLCH lightness and chroma; chroma below 0.04 goes in a grey lane | HSL misjudges yellows and blues, and greys have no stable hue | Palette analysis |
| Circular measures | A linear axis cut at the largest gap in the data, with the cut labelled | Polar charts are excluded, and a fixed cut can split a cluster | Hue, hour of day, bearing |

## 11. Worked examples

The same method in unrelated apps; the rule id shows exactly which row fired. Family ids are `images`, `geography`, `links`, `schedule`, `status`, `composition`, `distribution`, `relationship`, `pattern`, `change` and `compare`.

| Question | Contract and profile | Rule → variant | Why |
| --- | --- | --- | --- |
| How did the price move before kickoff? (betting) | `firstYes: 10`; `interpolation: 'step'`; 6 series, `subject` set | `change.4` → `line.step` | 5 or more series with a subject; step interpolation |
| The same question for a quiet market | `n` = 2 | `change.1` → `line`, points only | Fewer than 3 points |
| Am I beating the closing line? (betting) | `firstYes: 7`; 18 bets | `distribution.7` → `strip` | `n` < 30; the 30th bet gives `distribution.8` → `histogram` |
| Am I on track today? (nutrition) | `firstYes: 5`; 3 measures, `target.period: 'day'`, tier `glance` | `status.1` → `ring` | At tier `read` the same contract gives `status.2` → `bullet` |
| What did this week's training consist of? (fitness) | `firstYes: 6`; `focus: amount`; daily totals by muscle group | `composition.4` → `bar.stacked` | `aggregation: 'total'` rules out `area.stacked` |
| Where did I run this week? (fitness) | `firstYes: 2`; `point` rows with a `trip` | `geography.1` → `route` | A track is present |
| Where did my money go? (finance) | `firstYes: 11`; 14 categories | `compare.9` → `bar.h` | Amounts by category, sorted |
| Which areas do I spend most in? (finance) | `firstYes: 2`; `place` × `quantity` | `geography.4` → `bubble.map` | Quantities, not rates, so no choropleth |
| What moved net worth this month? (finance) | `firstYes: 6`; `focus: contribution` | `composition.1` → `waterfall` | Contribution focus |
| How balanced are the five elements? (BaZi) | `firstYes: 11`; 5 `ordinal` categories | `compare.8` → `bar.v` when `wide`, `compare.9` → `bar.h` when `narrow` | Generating order kept on both |
| Which days are favourable? (BaZi) | `firstYes: 9`; one `ordinal` value per day | `pattern.1` → `calendar` | Day grain |
| Who supports me, and whom do I support? (BaZi) | `firstYes: 11`; series with `role: 'direction'` | `compare.2` → `dumbbell` | Net giver or taker labelled; no mean |
| Which project runs which harness version? (harness) | `firstYes: 1`; `exact`; 2 dimensions | `images.2` → `table.heat` | A record to read across two dimensions |
| What happened in this run? (harness) | `firstYes: 4`; spans with a `parent` | `schedule.1` → `trace` | Nested spans |
| What colours do I own? (fashion) | `firstYes: 1`; `media`, `focus: share` | `images.5` → `swatch` | Colour share |
| How do three outfit schemes compare? (fashion) | `firstYes: 1`; `media`, `focus: share`, 3 groups | `multiples(images.5)` → one `swatch` per scheme | Colour is the data, so groups get panels |
| Which pieces earn their price? (fashion) | `firstYes: 8`; 2 measures per item | `relationship.6` → `scatter` | Price vs wears |

Two full trial runs with drawn charts: Trial runs

## 12. Implementation with React, Tailwind and shadcn

The contract is the API and chart libraries are adapters behind it. App code imports only family templates from `@/viz/families/<family>`; each template measures the rows, picks its variant and hands the rows to that variant's renderer.

| Renderer | Current release | Variants | Why this one |
| --- | --- | --- | --- |
| [shadcn/ui chart](https://ui.shadcn.com/docs/components/chart) on Recharts | Recharts 3 | `line`, `line.step`, `area`, `area.stacked`, `bar.*`, `scatter`, `bubble`, `scatter.connected`, `donut` | Tailwind-native tokens through `ChartConfig`; `accessibilityLayer` adds keyboard and screen-reader support |
| [visx](https://github.com/airbnb/visx) | 4.x, React 18 or 19 | `bullet`, `ring`, `sparkline`, `dot`, `dumbbell`, `slope`, `span`, `waterfall`, `histogram`, `density`, `strip`, `box`, `violin`, `ecdf`, `calibration`, `multiples`, `timeline`, `trace`, `network` | d3 scales and shapes as React components, for the bespoke charts without hand-written d3 in effects |
| [Apache ECharts](https://echarts.apache.org/handbook/en/basics/release-note/v6-feature) | 6.1.0 (19 May 2026) | `heatmap`, `calendar`, `sankey`, `treemap`, `funnel`, `adjacency`, `candlestick`, `parallel`, any series past 2,000 points | Canvas rendering for dense data; built-in calendar, sankey, candlestick, parallel coordinates and treemap drill-down; v6 switches themes at runtime |
| [MapLibre GL JS](https://maplibre.org/) | 6.x (v6 shipped July 2026) | `dot.map`, `bubble.map`, `choropleth`, `flow.map`, `route` | Open-source WebGL vector maps with data layers styled from the same tokens; basemap from self-hosted [Protomaps PMTiles](https://docs.protomaps.com/pmtiles/maplibre), so no tile API key or third-party tile requests |
| Plain HTML, CSS and SVG | — | `kpi`, `table`, `table.heat`, `status-grid`, `status-strip`, `board`, `swatch`, `illustration` | No chart library needed |

### Module layout

```text
viz/
  contract.js     ChartContract typedef + validate()
  profile.js      measures the data profile from rows and field types
  select.js       every family's rules as data, thresholds as named constants
  families/       one template per family: status.jsx, change.jsx …
                  (anatomy, data states, select, hand-off to a variant)
  variants/       one renderer per variant ID: line.jsx, bullet.jsx, sankey.jsx …
  tokens.css      --viz-* variables, light and dark
  format.js       formatters keyed by field type and format
  entities.js     persisted entity-colour registry
  card.jsx        ChartCard: title, headline, controls, plot slot, footer
```

### Tokens in Tailwind 4

```css
:root {
  --viz-accent: var(--color-blue-600);
  --viz-muted: var(--color-neutral-400);
  --viz-reference: var(--color-neutral-500);
  --viz-grid: var(--color-neutral-200);
  /* …every role in Visual tokens */
}
.dark {
  --viz-accent: var(--color-blue-400);
  --viz-muted: var(--color-neutral-500);
  --viz-reference: var(--color-neutral-400);
  --viz-grid: var(--color-neutral-800);
}
@theme inline {
  --color-viz-accent: var(--viz-accent);   /* enables text-viz-accent, fill-viz-accent */
  --color-viz-muted: var(--viz-muted);
}
```

- Recharts reads tokens through `ChartConfig` as `color: 'var(--viz-accent)'`; with Recharts 3, reference the variable directly rather than wrapping it in `hsl()`.
- ECharts gets a theme built from `getComputedStyle` of the same variables, re-registered and applied with `setTheme` when the colour scheme changes.
- visx and HTML components use the Tailwind utilities or the variables directly.

### Rules for agents

- Chart files are client components; server components fetch and pass plain rows.
- ECharts and MapLibre load with a dynamic import inside the variants that need them, never in the shared bundle.
- Give every `ChartContainer` a height, `min-h-*` or `aspect-*` so it measures on first render.
- Imports of `recharts`, `@visx/*`, `echarts` or `maplibre-gl` outside `viz/variants/` fail lint (`no-restricted-imports` in ESLint, or Biome's equivalent).
- Pin exact renderer versions and let an update bot propose upgrades. MapLibre GL JS v6 was a breaking release, and its maintainers advise against auto-updating to latest.
- Interaction state is one object per screen, mirrored to the URL with `useSearchParams` and passed to charts through context. Renderers supply the mechanics: Recharts `Tooltip` and `Brush`, visx tooltip and brush, ECharts `dataZoom`, `brush` and `echarts.connect` for linked charts, MapLibre feature-state for highlight.
- `select()` is pure: no clock, randomness, network or DOM reads. A `node:test` suite checks it four ways: a golden table of (contract, profile, context) → trace, including the interaction set, with fixtures on both sides of every threshold; every contract's `firstYes` matches its family; every pinned variant has a reason and is reachable; and the shadowing test below.
- Shadowing test: every family row has a fixture written to reach it. The suite fails if that fixture is captured by an earlier row, or if any row is never reached by any fixture. A new row ships with its fixture.
- Share `viz/` across repos as a [shadcn registry](https://ui.shadcn.com/docs/registry), so every app installs the same templates. Apps using another stack keep the contracts, rules and tokens and swap only the renderers.

## 13. Pre-ship checklist

A chart ships when every line is true. Agents run it before opening a PR; reviewers run it again.

1. The contract exists; `firstYes` matches the family, `focus` comes from the family's list, and the variant is `auto` or pinned with a reason.
2. The stored trace, including the interaction set, matches the golden table for this contract's fixtures.
3. The question fits in one sentence, and the chart answers only that question.
4. The chart answers its question with no interaction; each interaction in its set answers a named follow-up.
5. The chart renders correctly across every profile it can receive: empty, 2 points, both sides of each threshold, and the largest expected data.
6. If the reader needs exact values, there is a table view, or the chart is a table.
7. Grey first: one accent, on the `subject`. Every other colour comes from an entity or from good vs bad.
8. Entity colours come from the registry, never from array position.
9. Bars, areas and stacks start at zero; time is linear; the unit appears once.
10. The headline is computed from the data and carries its number.
11. Targets, comparison periods and events are drawn on the chart, not left to the prose.
12. No label collides with a mark or another label; a legend appears only when direct labels cannot work.
13. Numbers follow the formatting table: tabular figures, true minus, the right precision.
14. Every data state renders: loading, empty, sparse, gap, partial, stale, error.
15. Missing data is a gap, never zero.
16. Interaction state lives in the URL, a Reset appears whenever it differs from the default, and every drag has a keyboard and tap alternative.
17. At 375 px wide: no horizontal page scroll, at most 4 x-axis ticks, horizontal bars, tap tooltips.
18. Contrast passes (4.5:1 text, 3:1 marks) and no meaning relies on colour alone.
19. Dark mode checked: no raw hex outside tokens, entity colours and `media` colours, no series that disappears.
20. Every rate built on a small sample shows its n.
21. A map appears only when location is the question, and personal locations are trimmed or blurred.

## Sources

- [The Data Visualisation Catalogue](https://datavizcatalogue.com/) and its [search by function](https://datavizcatalogue.com/search.html): the 60 methods and 16 functions mapped above
- [shadcn/ui Chart docs](https://ui.shadcn.com/docs/components/chart): Recharts 3 update, `ChartConfig` theming, `accessibilityLayer`
- [visx README](https://github.com/airbnb/visx): v4 stable, requires React 18 or 19
- [Apache ECharts 6 features](https://echarts.apache.org/handbook/en/basics/release-note/v6-feature): dynamic themes, dark mode, matrix coordinates, beeswarm
- [Apache ECharts 6.1.0 release](https://release-catalog.apache.org/echarts/6.1.0/index.html): released 19 May 2026
- [MapLibre newsletter, July 2026](https://maplibre.org/news/2026-08-02-maplibre-newsletter-jul-2026/): GL JS v6 released as a breaking release; pin versions
- [PMTiles for MapLibre GL](https://docs.protomaps.com/pmtiles/maplibre): the `pmtiles://` protocol for tiles served from plain storage
