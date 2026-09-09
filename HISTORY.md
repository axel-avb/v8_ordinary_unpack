# HISTORY

## 2026-09-09

- Fixed control UUID mapping: `90db814a` = UsualGroup, `35af3d93` = CheckBoxField, `64483e7f` = InputField (ChoiceList).
- Control names now come from `{14,"Name",...}`; titles from the control's own block (no command-title noise).
- Extracted form attributes (type-4 wrapper) and form commands (`{7,...}` and `{3,"Name",...}` shapes).
- Added `FormCommand` dataclass and `commands` field to `ParsedForm`.
- Added `FormWebSchemaGenerator` (`form_web_schema.py`) — clean web JSON schema.
- Added `FormXmlReader` (`form_xml_reader.py`) — lightweight managed Form.xml reader.
- Added `compare_forms` / `render_report` (`form_comparison.py`) — structural comparison report.
- Added `form_converter.py` CLI — legacy Form.bin → managed Form.xml + web JSON + comparison.
- Added `tests/test_review_forms.py` — conversion pipeline on real review forms.
- Renamed `FORM_TYPE_NAMES` 27 from `dynamic_list_form` to `ordinary_form_v27` (both 26/27 are ordinary forms).
- Updated `form_text_generator.py` to the clean AST (commands from `form.commands`, no fake managed-form branch).
- Removed dead `_find_commands_in_root` method.
- Removed legacy regex `_parse_form_elements` extractor and `FormElement`/`form_elements` (noise source).
- Added `logger.warning` on unknown control type fallback in `form_xml_generator`.
- Added `choice_list` extraction (InputField drop-down values) and `choiceList` in the web JSON schema.
- Ignored `test-forms/` in git and removed it from tracking; cleaned caches.
- Updated `README.md` and added `README.en.md`.

## 2026-08-30

- Added exact `Form.bin` rebuild support with `source_form_data`.
- Added `--exact` CLI mode for 1:1 repack from original `Form.bin`.
- Added JSON export/import with nested `semantic.lossless` payload.
- Stored raw bytes in lossless JSON as `base64`.
- Added CLI mode `--json-mode semantic|lossless` and kept `--json-export` / `--json-import` aliases.
- Added `python -m parsers.form_xml_generator input.bin output/Form.xml` CLI for managed form generation.
- Renamed the main project README to `README.md`.

## Notes

- `semantic` is for human-readable inspection.
- `semantic.lossless` is for exact rebuild.
- `--exact` is for direct 1:1 repacking from binary input.
