# HISTORY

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
