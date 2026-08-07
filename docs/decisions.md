# Decisions

One entry per choice `SPEC.md` left open, or per place where following the spec
literally would have produced something wrong. Newest at the bottom of each
section.

---

## Corrections to the spec

### 1. `archiType` is `oct`, not `octa`

`SPEC.md` section 11 says *"`archiType` is `square` for structure elements,
`rounded` for behaviour elements, `octa` for motivation elements."*

The draw.io ArchiMate 3 shape (`shapes/mxArchiMate3.js` in `jgraph/drawio`)
compares the style value against the literal `'oct'` and falls through to a
plain rectangle for anything else. Emitting `octa` would have silently produced
rectangles for every motivation element — no error, no warning, just a wrong
diagram. We emit `oct`.

Verified by rendering a page through diagrams.net's own export and confirming
the octagons appear.

### 2. `appType` for interfaces is `interface`, not `iface`

Same source. The spec's example list also uses `req`, `princ`, `workPkg` and
`deliv`; the real palette uses `requirement`, `principle`, `workPackage` and
`deliverable`. The full table was read out of
`js/diagramly/sidebar/Sidebar-ArchiMate3.js` and cross-checked against the
`appType` enum in `shapes/mxArchiMate3.js`, rather than guessed. It lives in
`app/model/element_types.py`.

### 3. Four element types carry no `archiType` at all

Device, Deliverable, Plateau and Gap are drawn by their `appType` alone in the
draw.io palette. Their catalogue rows have `archi_type = None` and the writer
omits the key, matching the palette exactly.

### 4. Layer keys: section 7 wins, section 9 is display only

Section 7 lists `layers_in_scope` as `technology` and `implementation`; section
9's colour table calls the same layers *"technology and physical"* and
*"implementation and migration"*. The short slugs are the identity used
everywhere in code and in the stored session; the long names are display labels
in `LAYER_LABELS`.

### 5. The generation timestamp is injected, not read from the clock

Section 11 requires a generation timestamp on every page. Section 15 requires a
byte-stable golden file. Those are only compatible if the clock is injectable,
so `AppConfig.clock` is a callable and the tests freeze it. Nothing else in the
codebase calls `datetime.now()`.

### 6. `required` is a list of clauses, not a `{type: count}` mapping

Section 10 shows `"required": {"ApplicationComponent": 1, "BusinessProcess": 1}`.
Several viewpoints in the same section's table cannot be expressed that way:
*"one stakeholder and one driver **or** goal"*, *"elements in at least three
layers"*, *"one relationship between two application components"*. `required` is
therefore a list of clauses of kind `elements`, `layers` or `relationships`. A
viewpoint is generated when every clause is satisfied. Clauses also carry the
noun used to build the skip reason.

### 7. Access relationships may start at active structure

`rule_accesses_passive` allows `active` and `interface` sources, not only
behaviour. ArchiMate 3.2: *"the access relationship models the ability of
behavior **and active structure** elements to observe or act upon passive
structure elements."* Without this, the questionnaire's own "which application
reads or writes which data" grid would have produced a flagged fallback for
every answer, because users name the application, not one of its functions.

---

## Choices the spec left open

### Legality table

- **Built from rules, stored as a table.** `LEGALITY` is a real
  `Dict[(source, target), List[str]]`, built once at import time by applying
  thirteen named rules. Typing ~3400 pairs by hand would be unreadable and
  unmaintainable; a rule set that produces an inspectable table is both.
- **`association` is appended to every in-table pair.** Association is legal
  between any two ArchiMate elements, so offering it never invents anything, and
  a user who deliberately picks it still gets `legality: "exact"`.
- **A pair no rule matches is absent from the table.** `resolve()` then returns
  `association` with `legality: "fallback-association"` and the summary flags it.
  This is the spec's fallback concept: the flag does not mean "illegal", it means
  "ArchiMate has no structural relationship for this pairing in this direction —
  check you did not mean the other way round".
- **Access direction is encoded in the arrows.** `read` points back at the
  behaviour, `write` points at the object, `read/write` points both ways. The
  spec's tabulated `access` style is the `write` form and is used as the default.

### The grid default

A grid names one `default_relationship` but covers several type pairings. Where
that default is not legal for a particular pair, `engine.grid_default()` uses the
strongest legal relationship for that pair instead — a Resource pointing at a
Capability is an assignment, not a realization. The front end and the engine call
the same function, so what the user sees is what gets written.

### Interview and model

- **Elements are a pure function of the answers.** Applying an answer rebuilds
  the elements sourced from that question rather than patching them, so the model
  cannot drift from what the user typed. Ids are reused by name so relationships
  survive a rename or a reorder.
- **Review edits are written back into the stored answer.** Otherwise
  re-answering the originating question would quietly undo a correction.
- **Element ids retry on collision.** The spec asks for an 8-hex-character
  suffix, which is 32 bits. Retrying until the id is free costs nothing.
- **Step completeness is derived, not tracked.** A step is complete when every
  visible required question is answered. Adding a `visited` flag would have meant
  changing the session schema for something the rail can show as "N of M
  answered".
- **Assumptions are collected with an `item_list`,** not a new question type, so
  the engine gains no mechanics for one question (`maps_to.collection`).

### Relationship step

The spec says "guided grids, each constrained to a legal pairing" and forbids a
free-form graph editor. Implemented as a real matrix: sources are rows, targets
are columns, and each cell is a `<select>` containing only the relationships
legal for that pair. Row and column filters keep large grids usable; anything
past 25 rows or columns is hidden behind the filter with a visible note saying
so.

### Viewpoints and layout

- **`focus_types`.** Some viewpoints would otherwise drag in every element of a
  whole layer. Where a viewpoint declares focus types, elements outside them
  appear only when actually connected to a focus element.
- **The split rule.** Over 25 elements, the page becomes a summary page (the 25
  most connected elements, ranked by degree, ties broken by model order) plus
  detail pages built from the connected components of the dominant relationship,
  packed greedily. Both the ranking and the packing are deterministic. The page
  note says which it is and why.
- **Canvas height.** `pageWidth`/`pageHeight` stay at the specified 1600 by 1200,
  which is draw.io's *printed page* size. A full six-layer page legitimately
  needs more vertical room than one printed page, and draw.io handles that
  natively. Validator check 5 therefore reads as: nothing may have a negative
  coordinate, nothing may extend past `pageWidth`, and nothing may pass
  `MAX_CANVAS_HEIGHT` (4800, four printed pages) — which is what catches a
  runaway layout.

### draw.io output

- **Elements and edges are `<object>` wrappers around their `<mxCell>`.**
  draw.io supports this natively (it is how "Edit Data" round-trips). It means
  the ArchiMate type, the model id and the legality marker survive into the file
  as real attributes, so the validator reads them back instead of guessing from
  label text. It also gives the tooltip attribute the spec asks for.
- **Status overlay colours:** new `#00994d`, changed `#d79b00`, removed
  `#cc0000` plus `dashed=1`. The spec named the colours, not the hexes.
- **The element style template is the spec's, verbatim**, minus the two
  corrected values above. `outlineConnect=0` from the real palette was *not*
  added, to keep the template exactly as specified.

### Storage and concurrency

- **Local writes are atomic** (temp file plus `os.replace`), so a crash mid-save
  cannot truncate a session.
- **Saves are serialised per session.** Answers save as they are typed, so two
  fields edited within a second of each other produce two overlapping requests.
  Without a lock the second one loads the session before the first has written
  it and the first answer is silently lost — this was a real bug, found by
  driving the UI, and `test_concurrent_autosaves_do_not_lose_answers` fails
  without the fix. There is a `threading.Lock` per session on the server and a
  promise queue on the client.

### Front end

- **`local_layout.html` is the only file that knows the other three exist.** The
  body placeholder appears exactly once in it, and `run_local.py` refuses to
  render if it appears more or fewer times — a second copy inside a comment used
  to be substituted too, which broke out of the comment and leaked its tail onto
  the page.
- **All CSS is scoped under `#am-app`,** since the Dataiku CSS tab is injected
  into the surrounding DSS page.

### A third storage backend for locked-down DSS instances

`dataiku_variables` keeps sessions in the project's *local variables* instead of
a managed folder. It exists because creating a managed folder needs a
connection-level permission that a trial or a locked-down instance may withhold
— and without it the folder store cannot start at all, which makes the whole
webapp unusable for a reason that has nothing to do with this application.

- `SPEC.md` section 5 says only `app/storage/dataiku_store.py` may import
  `dataiku`. This adds a second adapter that does, under the same rule: the
  import is lazy, inside the functions, so the module is importable and
  testable without DSS. The test that enforces the rule now lists both files
  explicitly rather than widening to a wildcard.
- **It locks across all sessions, not one.** Unlike the folder store, every save
  is a read-modify-write of one shared blob, so the store holds its own lock in
  addition to the per-session lock in `Services`.
- **It caps itself** at 2 MB and raises a message naming the managed folder as
  the fix, rather than letting a write silently vanish. A test asserts nothing
  is half-written when the cap is hit.
- **It preserves variables it did not write**, so it cannot clobber a project's
  own configuration.
- It is documented as a workaround in three places (the Python tab, the README
  and the install guide), each saying to switch back to `dataiku_folder` once
  the folder exists. The session documents are identical either way, so
  switching is a config change and nothing else.

### Optional model assist (Azure AI Foundry)

Added after the initial build, on request. The scope was chosen deliberately:
the model proposes candidate items for one `item_list` question from a project
brief, and does nothing else.

- **It cannot write to a session.** `/api/session/<id>/suggest` is read-only and
  a test asserts the session is byte-identical after two suggestion calls.
  Accepted items enter through the ordinary `/answer` route. This is what keeps
  the exported files a deterministic function of the answers, and the golden
  `.drawio` unchanged by the whole feature.
- **It never touches relationships, viewpoint selection, layout or the summary
  prose.** Relationships are the one place a wrong answer is expensive and the
  legality table already constrains them properly; viewpoint selection already
  explains itself better than a model would.
- **`confidence` gained a third value, `"suggested"`,** rather than a new field.
  Adding an enum value keeps old sessions loadable — an older build reports an
  unknown confidence as a warning, not an error, so no schema bump was needed.
  The summary lists suggested elements in their own section and the footer says
  how many there were: a reviewer of a UWV artefact has to be able to tell which
  names came from a model.
- **The API key is not a config field.** `resolve_llm_api_key()` looks it up per
  call from `ARCHIMATE_LLM_API_KEY` or a DSS user secret, so it cannot be logged
  with the settings or serialised into `/api/health`. Tests assert it appears in
  neither.
- **`urllib` is imported only when the assist is on.** `build_assist()` imports
  `app/llm/foundry.py` lazily, so with the default configuration nothing in the
  process can open a socket. Two tests enforce this: one greps the tree, one
  runs a subprocess and asserts `urllib.request` is absent from `sys.modules`.
- **Every failure degrades to 503 with a readable message,** never a stack
  trace and never a broken interview. Missing key, timeout, HTTP error, refusal,
  non-JSON reply and wrong-shaped JSON all have tests.
- **Foundry's OpenAI-compatible `/responses` surface is the default,** with
  `Authorization: Bearer` and strict `json_schema` structured output. The exact
  request and response shapes were probed against a live endpoint rather than
  guessed. `llm_api_style=chat_completions` covers instances that only publish
  the classic Azure OpenAI surface.
- **The brief is capped at 6000 characters** before it leaves, so a stray paste
  of an entire intranet cannot be shipped to a third party by accident.

### Two languages, one code path

Asked for after the build. Implemented as a locale layer rather than a fork.

- **`app/i18n/{en,nl}.json`** hold every user-facing string; `AppConfig.locale`
  picks one and everything reads `config.messages`. A test asserts the two
  catalogues have exactly the same key set, so a new string cannot be added in
  one language only.
- **One question bank per locale** (`questions.en.json`, `questions.nl.json`)
  rather than one file with embedded translations: an editor wants to read a
  question with its prompt, not with three prompts. Safety comes from a test
  that asserts the banks are structurally identical - same ids, types,
  element_types, depends_on, source/target types, options - so only prose can
  differ.
- **`registry.py` lost its prose.** Viewpoint names, purposes, descriptions and
  audiences moved to the catalogue, leaving the registry purely structural.
  Adding a viewpoint now means a record plus four catalogue keys per language,
  and a missing key fails loudly at first use rather than rendering blank.
- **Clauses name a `noun` key, not an English label.** The selector builds the
  skip reason from `noun.<key>.one` / `.many` plus sentence templates, so the
  Dutch reason is a Dutch sentence rather than an English frame with Dutch words
  dropped into it. Dutch needs a verb where English needs none, so the template
  carries a `{verb}` placeholder that is empty in English.
- **ArchiMate identifiers stay English.** Element type keys and relationship
  type names are identifiers: they are written into the session document and
  into the `.drawio` attributes that validator check 6 and 7 read back. The
  guillemet type tag on each box stays canonical in both locales - which is also
  what Dutch architecture practice expects, since the standard is not
  officially translated. The Dutch label appears in the tooltip and everywhere
  in the interface.
- **Developer-facing diagnostics stay English:** validator failures naming a
  page and a cell, configuration errors at startup, question-bank load errors.
  Those are read by whoever operates the thing; translating them would make a
  support conversation harder, not easier.
- **A session document is locale-independent.** It contains question ids and
  ArchiMate type keys, no prose. A test drives the same sample project through
  both banks with a frozen id generator and asserts the documents are identical,
  and separately asserts that no catalogue string longer than 30 characters
  appears anywhere in the document.
- **Golden files per locale.** `golden.drawio`/`golden.md` and
  `golden.nl.drawio`/`golden.nl.md`, plus a test that both locales produce the
  same number of pages, elements and edges. Any difference between the two files
  is therefore purely language, which is exactly what is being pinned.
- **The split-page note names the ArchiMate relationship type, not the localized
  verb.** "grouped by realization relationships" is a technical grouping label;
  "grouped by realizes relationships" reads like a mistake in either language.

### The relationship step is per-element, not a matrix

The first design was a matrix per grid: sources as rows, targets as columns, a
`<select>` at each intersection. Measured on the 62-element sample it produced
**705 tab stops, 620 selects and 11.7 screens of scrolling on a single page**,
and it asked the user to consider 753 possibilities in order to record about 40
facts. Almost every cell was answered "no".

It is now one source element at a time: a jump list, the element's name, and a
`<fieldset>` per applicable question with a checkbox per legal target. Same
screen, measured again: **38 tab stops, 8 checkboxes, one screen of scroll**.

- **The stored answers did not change at all.** They are still keyed by grid
  question id with the same `{source, target, type, access_mode}` shape, so the
  engine, the legality table, the export and every golden file are untouched.
  `engine.connect_subjects()` pivots the same data; `/api/session/<id>/connect`
  serves it. The redesign is presentation only, which is why it was safe.
- **A jump list, not just Previous/Next.** 57 subjects is too many to march
  through, and somebody who knows their model wants to go straight to the one
  they care about. The list doubles as progress ("30 of 57 elements have at
  least one connection").
- **The grids needed a second phrasing.** A matrix prompt ("which application
  supports which piece of business work?") does not work when the subject is
  already on screen, so each grid gained a `subject_prompt` in both languages
  ("which business work does this support?").

### Accessibility: WCAG 2.2 AA

Treated as a requirement rather than a nicety - UWV is a public body, and the
Dutch implementation of the EU Web Accessibility Directive covers new public
sector applications. What was wrong and what was done:

| Was | Now | Criterion |
|---|---|---|
| Focus ring 1.86:1 | 9.69:1, 3px, offset, with a white inner ring so it also clears the dark primary button | 1.4.11, 2.4.11 |
| Input and card borders 1.35:1 | 4.06:1 | 1.4.11 |
| `min-width: 1024px`, no reflow | reflows to 320px, rail stacks to chips, no horizontal page scroll | 1.4.10 |
| Errors global, not linked to a field | inline, with focus moved to what failed | 3.3.1 |
| Step change silent, focus stranded | focus moves to the step heading, which is announced, and the page scrolls to top | 4.1.3, 2.4.3 |
| No skip link | skip link to `#am-main` | 2.4.1 |
| Save chip announced on every keystroke | chip is `aria-hidden`; a separate polite region speaks only when saving settles | 4.1.3 |

Two further fixes that are usability rather than compliance: **Remove now offers
an undo** rather than silently dropping an element and its connections (an undo
beats a confirmation dialog, because it does not interrupt the removals that
were meant), and the app sets `lang` on its own root instead of on
`document.documentElement`, which inside DSS was relabelling the whole Dataiku
console as Dutch.

**Deliberately not changed:** the questions are still grouped by layer rather
than one-per-page. GOV.UK's "one thing per page" comes from research with
citizens doing unfamiliar transactions; this is an expert tool for architects
doing familiar work, where grouping by layer matches how they already think and
one-per-page would turn 62 questions into 62 screens.

### UWV house style

The palette is UWV's own, read out of their Beagle design system
(`https://www.uwv.nl/assets-uwv/beagle/<version>/beagle.css`) rather than sampled
off a screenshot, and each variable in `app.css` carries the token name it came
from so it can be traced back. `--color-brand-primary` `#0078d2` is the blue;
the header is a solid brand band, which is what UWV themselves use above a form
flow (`--forms-flow-header-background-color`).

**Two UWV tokens were deliberately not adopted**, because they fail the standard
a Dutch public body is held to and the legal obligation outranks brand
consistency:

| Token | Value | Measured | Used instead |
|---|---|---|---|
| `--color-base-focus-outline` | `#8ab3fb` | 2.12:1 on white, needs 3:1 | `--color-brand-primary-dark` `#154579`, 9.73:1 |
| `--color-status-warning` | `#e65100` | 3.17:1 on its own background, needs 4.5:1 | `#a83c00`, same hue, 5.31:1 |

Worth raising with whoever owns the design system: those two tokens will fail an
audit wherever else they are used. Everything else is UWV's, unchanged, and the
whole palette was re-measured afterwards - 23 pairs, no failures.

**The fonts are named but not fetched.** UWVWerk and UWVWerkKop are licensed
webfonts; SPEC.md section 3 forbids external requests, so the stack is
`UWVWerk, Verdana, Geneva, sans-serif` - it uses the real font where it happens
to be installed and otherwise falls back to Verdana, which is UWV's own declared
fallback.

**The diagram colours are untouched.** The ArchiMate layer fills and strokes are
the ArchiMate 3.2 standard's, not a brand choice, and a reviewer opening the
`.drawio` expects the standard colours. Only the application chrome is UWV-styled.
The golden files being byte-identical after this change is the proof.

**The logo is UWV's own file.** The first pass used a reconstruction drawn from
a screenshot; that has been replaced with the official mark (title
"uwvLogo2RGB") from
[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:UWV-logo.svg),
where it is published as public domain and credited to UWV. The four path
definitions are byte-for-byte from that file - the artwork is untouched.

Only the packaging changed, and each change had a reason:

- the `<style>` block was removed. Its selector was a bare `.st0`, which inside
  a Dataiku webapp would have leaked into the surrounding DSS page and could
  collide with anything. The fill moved onto the paths.
- `fill="currentColor"`, so one CSS rule decides whether the mark is white on
  the blue band or blue on white. The file's own colour was `#0078D2` - the
  same `--color-brand-primary` token the rest of the palette already used,
  which is a useful confirmation that the palette was read correctly.
- `xmlns` was dropped. Inline SVG in HTML needs no namespace declaration, and
  removing it leaves the tab file with no URL in it at all, which is what the
  "no external requests" test checks for.
- the inner `<title>` was replaced by `role="img" aria-label="UWV"`. Two
  accessible names would compete, and the aria-label can be localised.

Inline rather than linked, because SPEC.md section 3 forbids external requests
and the Dataiku HTML tab cannot reference a bundled image. **The Wikimedia copy
is convenient, not canonical** - if the house style moves on, take the paths
from UWV's own brand portal.

### Repository layout

Built at the repository root rather than inside a nested `archimate-interviewer/`
directory as section 4's tree shows, because the repository *is* the project.
