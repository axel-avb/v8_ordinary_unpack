# TODO

## Next iterations (advanced form parsing)

Planned scope for bringing the legacy -> managed conversion to full coverage.
Ordered by value; each item is independently shippable.

### Iteration 2 — control properties (highest value)

Status: **BLOCKED** — waiting for a reference form with explicitly set
(non-default) control properties.

Findings from the existing forms (all defaults, slots not yet identifiable):

- `[16, N, ...]` layout block = 18 positional slots.
  - slot 12 = tooltip/comment (already parsed)
  - slot 4 = group geometry only (`UsualGroup`)
  - slot 16 = `2` for `Button`, type-specific
  - slots 5, 13, 14, 17 identical across all controls → default, unmappable
- Type block `[9, Pattern, [[ [16, flag, ...], type_id, <flag tail> ]]]`
  differs between two default `InputField`s → property flags live here.
- Requested reference: one `.epf` with controls of the same type, each with
  exactly ONE non-default property, and the property + value described in the
  Comment/Tooltip:
  - `InputField` × N: Видимость=Ложь, Доступность=Ложь, ТолькоЧтение=Истина,
    Шрифт, Формат, ЦветТекста/Фона, РастягиватьПоВертикали, Заголовок
  - `UsualGroup` × 2: ОтображатьЗаголовок=Ложь, рамка/поведение
  - `Table` × 1: ширина колонки, ТолькоЧтение колонки

On receipt: diff each control's `[16,...]` and type block against a default
peer → build a «property → slot» table → populate `FormControl.properties` →
render in web schema + `Form.xml` → add to the comparison report + tests.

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
