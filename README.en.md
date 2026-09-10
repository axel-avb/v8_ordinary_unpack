# 1C Form.bin Parser & Compiler

Toolkit for parsing and building 1C:Enterprise form binary files, and for
converting a legacy ordinary form into a managed one.

Features:
- parse `Form.bin` into a data structure;
- extract the form module code;
- parse the curly-brace form structure representation;
- generate `Form.xml` (managed form);
- generate a web JSON schema to rebuild the form on a website;
- compare the generated managed form against a reference `Form.xml`;
- generate a human-readable text description;
- build `Form.bin` back from code and structure;
- restore `Form.bin` 1:1 from an already-parsed file.

## Directory layout

```text
v8form-parser-v2/
├── parsers/                   # canonical implementation package
│   ├── form_bin_compiler.py   # build Form.bin
│   ├── form_bin_parser.py     # legacy wrapper for code extraction
│   ├── form_bin_parser_v2.py  # binary Form.bin parser
│   ├── form_structure_parser.py  # curly-brace parser -> ParsedForm AST
│   ├── form_type_mapper.py    # control UUID/type mapping
│   ├── form_xml_generator.py  # managed Form.xml generator
│   ├── form_web_schema.py     # web JSON schema generator
│   ├── form_xml_reader.py     # lightweight managed Form.xml reader
│   ├── form_comparison.py     # structural comparison report
│   ├── form_converter.py      # CLI: legacy -> managed + JSON + comparison
│   ├── form_text_generator.py # text description
│   └── ...                    # other metadata parsers
├── test-forms/                # 1C test forms (not in git)
└── tests/                     # test sources
```

## Installation

No dependencies; uses only the Python 3.6+ standard library.

If you use the files directly from this folder, run examples from the
`v8form-parser-v2` directory. To import from another project, add this
directory to `PYTHONPATH`.

## Quick reference

- Regular build: `module_code` + `form_structure_text`.
- Exact 1:1 build: `source_form_data` from `V8FormBinParser.parse(...)`.
- JSON export: `--json-mode semantic|lossless`.
- `lossless` lives inside `semantic.lossless` and stores raw bytes as base64.

## Quick commands

```bash
# Convert a legacy Form.bin into a managed form + web JSON + comparison
python -m parsers.form_converter input.bin out_dir --reference reference/Form.xml

# Managed Form.xml only
python -m parsers.form_xml_generator input.bin output/Form.xml

# JSON export / Form.bin build
python -m parsers.form_bin_compiler --json-mode semantic input.bin output.json
python -m parsers.form_bin_compiler --json-mode lossless input.bin output.json
python -m parsers.form_bin_compiler --exact input.bin output/Form.bin
```

Reference files:
- `HISTORY.md` - change history.
- `TODO.md` - short list of next steps.

## API Reference

### `V8FormBinParser` — binary parser

File: `parsers/form_bin_parser_v2.py`

```python
from parsers.form_bin_parser_v2 import V8FormBinParser

parser = V8FormBinParser()
result = parser.parse(Path("Form.bin"))
```

Returns `FormData`:

| Field | Type | Description |
|-------|------|-------------|
| `file_path` | `str` | path to the file |
| `header` | `FormBinHeader` | file header |
| `index_values` | `List[int]` | index table values |
| `sections` | `List[SectionDescriptor]` | section descriptors |
| `form_structure_text` | `str` | curly-brace structure text |
| `module_code` | `str` | form module code |
| `module_code_section_index` | `int` | module code section index |

### `FormStructureParser` — curly-brace parser

File: `parsers/form_structure_parser.py`

```python
from parsers.form_structure_parser import FormStructureParser, ParsedForm

parser = FormStructureParser()

parsed: ParsedForm = parser.parse(form_structure_text)
parsed: ParsedForm = parser.parse_enriched(form_structure_text)
```

Returns `ParsedForm`:

| Field | Type | Description |
|-------|------|-------------|
| `form_type` | `int` | form type |
| `form_type_name` | `str` | string type name |
| `title` | `str` | form title |
| `width` | `int` | width |
| `height` | `int` | height |
| `controls` | `List[FormControl]` | controls |
| `hierarchy` | `List[Tuple[int, int]]` | hierarchy (child, parent) |
| `attributes` | `List[FormAttribute]` | form attributes |
| `data_bindings` | `List[FormDataBinding]` | data bindings |
| `commands` | `List[FormCommand]` | form commands |
| `events` | `List[FormEvent]` | form events |
| `properties` | `Dict[str, Any]` | other properties |

### `FormXmlGenerator` — XML generator

File: `parsers/form_xml_generator.py`

```python
from parsers.form_xml_generator import FormXmlGenerator

gen = FormXmlGenerator()
xml = gen.generate(parsed_form)
```

Generates `Form.xml` in the managed-form format.

### `FormWebSchemaGenerator` — web JSON schema

File: `parsers/form_web_schema.py`

```python
from parsers.form_web_schema import FormWebSchemaGenerator

gen = FormWebSchemaGenerator()
schema = gen.generate(parsed_form)
```

Generates a clean JSON schema (structure, types, bindings, events, hierarchy,
choice lists) that a website can use to rebuild the form.

### `FormXmlReader` + `compare_forms` — comparison

Files: `parsers/form_xml_reader.py`, `parsers/form_comparison.py`

```python
from parsers.form_xml_reader import FormXmlReader
from parsers.form_comparison import compare_forms, render_report

ref = FormXmlReader().read(Path("reference/Form.xml"))
report = compare_forms(parsed_form, ref, "Form")
print(render_report(report))
```

Compares structure (controls, attributes, commands, events, hierarchy).
Module code is compared only in the dimension of bound event handlers.

### `FormTextGenerator` — text description

File: `parsers/form_text_generator.py`

```python
from parsers.form_text_generator import FormTextGenerator

gen = FormTextGenerator()
text = gen.generate(parsed_form, module_code=result.module_code)
```

Generates a text description of the form.

### `FormBinCompiler` — `Form.bin` compiler

File: `parsers/form_bin_compiler.py`

```python
from parsers.form_bin_compiler import FormBinCompiler

compiler = FormBinCompiler()
data = compiler.compile(
    module_code="Процедура ПриОткрытии()\nКонецПроцедуры",
    form_structure_text="{27,\n{18,...}\n}",
)
```

To get a 1:1 binary, pass `source_form_data` from `V8FormBinParser.parse(...)`.

## Command line

### Convert a legacy form to a managed one

```bash
python -m parsers.form_converter input.bin out_dir --reference reference/Form.xml
```

Creates in `out_dir`:
- `Form.xml` — managed form;
- `form.schema.json` — web JSON schema;
- `comparison.txt` — comparison report against the reference (if `--reference` given).

### Read `Form.bin`

```bash
python -m parsers.form_bin_parser_v2 test-forms/DataProcessors/2/Form.bin --json
```

### Build `Form.bin`

```bash
python -m parsers.form_bin_compiler input.json output/Form.bin
python -m parsers.form_bin_compiler lossless.json output/Form.bin
python -m parsers.form_bin_compiler --exact test-forms/DataProcessors/2/Form.bin output/Form.bin
```

### JSON export

```bash
python -m parsers.form_bin_compiler --json-mode semantic input.bin output.json
python -m parsers.form_bin_compiler --json-mode lossless input.bin output.json
```

JSON format:

```json
{
  "kind": "semantic",
  "file": "test-forms/DataProcessors/2/Form.bin",
  "header": {
    "magic_b64": "////fw==",
    "format_version": 512,
    "section_count": 2,
    "reserved": 0
  },
  "sections": [],
  "module_code": "...",
  "form_structure_text": "...",
  "lossless": {
    "header": {
      "magic_b64": "////fw==",
      "format_version": 512,
      "section_count": 2,
      "reserved": 0
    },
    "sections": [],
    "module_code_b64": "...",
    "form_structure_text_b64": "..."
  }
}
```

## Tests

Tests live in the `tests/` directory.

Files:
- `tests/test_form_bin_compiler.py`
- `tests/test_form_structure_parser.py`
- `tests/test_form_xml_generator.py`
- `tests/test_review_forms.py` — legacy -> managed conversion pipeline on real forms

Test forms for the run live in `test-forms/` (not in git — add your own).

## Supported elements

The UUID-to-control-type mapping lives in `parsers/form_type_mapper.py`.

Main types:
- `UsualGroup`
- `InputField`
- `LabelField`
- `Button`
- `CheckBoxField`
- `RadioButtonField`
- `CalendarField`
- `ProgressBarField`
- `TrackBarField`
- `Splitter`
- `Table`
- `SpreadSheetDocumentField`
- `PictureField`
- `GraphicalSchemaField`
- `ChartField`
- `PivotChartField`
- `GeographicalSchemaField`
- `HTMLDocumentField`
- `ColumnGroup`
- `AutoCommandBar`

Additionally extracted: control tooltip/comment, table columns, data bindings
(DataPath), and element-level event handlers.

## Notes

- The project targets 1C ordinary forms and their binary `Form.bin` representation.
- For enriched structure parsing use `FormStructureParser.parse_enriched()`.
- XML, web JSON, and text generation are built on top of `ParsedForm`.
- The compiler and parser target round-trip: `Form.bin` → structure → `Form.bin`.
