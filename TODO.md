# TODO

## Next iterations (advanced form parsing)

Planned scope for bringing the legacy -> managed conversion to full coverage.
Ordered by value; each item is independently shippable.

### Iteration 2 — control properties (highest value)

- Parse per-control property blocks so generated `Form.xml` / web schema carry
  behaviour, not just geometry:
  - `Visible`, `Enabled`, `ReadOnly`, `SkipOnInput`
  - `TitleLocation`, `AutoMaxWidth`, `VerticalStretch`, `HorizontalStretch`
  - formatting / font / text color where present
- Source: the `[16,...]` layout marker block and the `[4,...]` property blocks
  inside a control's definition; values are positional, so map them once from
  the reference managed forms.
- Deliverable: `FormControl.properties` populated; renderers emit the mapped
  properties; comparison report checks them.

### Iteration 3 — special-element internal data

- Currently the control *type* is resolved (GraphicalSchema/Chart/PivotChart/
  GeographicalSchema/HTMLDocument) but its internal data is not parsed.
- Parse the payload blocks into a neutral JSON structure in the web schema
  (chart series, schema items, geo points) and, where a managed equivalent
  exists, into `Form.xml`.
- Decide per type: full parse vs. placeholder + raw passthrough.

### Iteration 4 — form-level events and command wiring

- Form events (`{70000..}`, `{2,...}` command defs at root) -> `Events` element
  and `<Command>` wiring; verify against reference managed forms.
- Standard commands (`Form.StandardCommand.*`) recognition in the command bar
  (Close, Write, etc.) so generated XML matches the reference.
- Map element-level event IDs to managed event names with a per-widget table
  (table events differ from field events).

### Iteration 5 — table column detail

- Column order, width, formatting, and cell type beyond the raw `Pattern`.
- Distinguish `ColumnGroup` nesting from flat columns.
- Render `<Columns>`/`<ColumnGroup>` in managed `Form.xml`.

### Iteration 6 — comparison depth

- Extend `compare_forms` to compare the control **hierarchy** (parent/child),
  not only the flat control list.
- Add a machine-readable diff output (JSON) alongside the text report.
- Add a CLI exit code: non-zero when structural diffs remain (for CI).

## Tooling

- `v8unpack` unpack stage is not wired into the pipeline (not installed; review
  forms arrive pre-unpacked under `DataPorcessors/code/`). Add an optional
  `--unpack-epf` step or a small wrapper once dependency packaging is agreed.

## Done later only if needed

- Consider collapsing the JSON export/import aliases once the CLI contract stabilizes.
- Consider adding a small verification command that compares `--exact` output byte-for-byte against input and exits non-zero on mismatch.
- Consider adding a dedicated example file under `examples/` if the README grows again.

## Current state

- Legacy `Form.bin` -> managed `Form.xml` + web JSON schema + comparison report.
- Clean parser: controls, types, names, titles, tooltips, attributes, commands,
  element events, data bindings, table columns, choice lists.
- Verified on `ОбработкаДляСравнения` (2 forms + 2 managed references) and
  `РасширенныеЭлементыФормы` (35 controls, 16 attributes, 21 table handlers).
- 46 tests passing.
