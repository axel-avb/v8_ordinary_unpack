"""
Round-trip tests for FormBinCompiler.

Tests that parse -> compile -> parse produces identical results.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from parsers.form_bin_parser_v2 import V8FormBinParser
from parsers.form_bin_compiler import FormBinCompiler

TEST_FORMS = Path(__file__).resolve().parent.parent / 'test-forms'


def collect_test_forms():
    """Collect all Form.bin test files."""
    forms = []
    for form_bin in sorted(TEST_FORMS.rglob('Form.bin')):
        rel = form_bin.relative_to(TEST_FORMS)
        forms.append((str(rel), form_bin))
    return forms


def round_trip_single(form_path: Path, label: str):
    """Parse original -> compile -> parse again -> compare."""
    parser = V8FormBinParser()
    compiler = FormBinCompiler()

    # 1. Parse original
    original = parser.parse(form_path)

    # 1a. Exact rebuild from parsed data
    exact = compiler.compile(
        module_code=original.module_code,
        form_structure_text=original.form_structure_text,
        source_form_data=original,
    )

    assert exact == form_path.read_bytes(), f"[{label}] exact rebuild mismatch"

    # 2. Compile
    compiled_bytes = compiler.compile(
        module_code=original.module_code,
        form_structure_text=original.form_structure_text,
    )

    # 3. Parse compiled
    recompiled = parser.parse_bytes(compiled_bytes)

    # 4. Compare module code
    orig_code = original.module_code.replace('\r\n', '\n').strip()
    recomp_code = recompiled.module_code.replace('\r\n', '\n').strip()

    if orig_code and recomp_code:
        assert orig_code == recomp_code, (
            f"[{label}] Module code mismatch:\n"
            f"  Original ({len(orig_code)} chars): {orig_code[:100]}...\n"
            f"  Recompiled ({len(recomp_code)} chars): {recomp_code[:100]}..."
        )
    elif not orig_code and not recomp_code:
        pass  # both empty, OK
    else:
        assert False, (
            f"[{label}] One module code is empty:\n"
            f"  Original: {len(orig_code)} chars\n"
            f"  Recompiled: {len(recomp_code)} chars"
        )

    # 5. Compare form structure (main + trailing concatenated)
    orig_struct = original.form_structure_text
    recomp_struct = recompiled.form_structure_text

    if orig_struct and recomp_struct:
        assert orig_struct == recomp_struct, (
            f"[{label}] Form structure mismatch:\n"
            f"  Original ({len(orig_struct)} chars)\n"
            f"  Recompiled ({len(recomp_struct)} chars)"
        )
    elif not orig_struct and not recomp_struct:
        pass  # both empty, OK
    else:
        assert False, (
            f"[{label}] One form structure is empty:\n"
            f"  Original: {len(orig_struct)} chars\n"
            f"  Recompiled: {len(recomp_struct)} chars"
        )

    # 6. Compare form elements
    orig_names = [(e.name, e.element_type) for e in original.form_elements]
    recomp_names = [(e.name, e.element_type) for e in recompiled.form_elements]

    assert orig_names == recomp_names, (
        f"[{label}] Form elements mismatch:\n"
        f"  Original ({len(orig_names)}): {orig_names[:5]}...\n"
        f"  Recompiled ({len(recomp_names)}): {recomp_names[:5]}..."
    )

    return True


def header_structure_ok(compiled_bytes: bytes, label: str):
    """Verify binary header structure of compiled output."""
    compiler = FormBinCompiler()

    # Magic
    assert compiled_bytes[:4] == compiler.MAGIC, f"[{label}] Bad magic"

    # Version
    import struct
    version = struct.unpack_from('<I', compiled_bytes, 4)[0]
    assert version == compiler.FORMAT_VERSION, f"[{label}] Bad version: {version}"

    # Section count
    section_count = struct.unpack_from('<I', compiled_bytes, 8)[0]
    assert section_count == compiler.SECTION_COUNT, f"[{label}] Bad section_count: {section_count}"

    return True


def index_table_ok(compiled_bytes: bytes, label: str):
    """Verify index table has valid offsets."""
    import struct

    # Index data starts after header (16) + section header (31) = 47
    idx_start = 47
    idx_data = compiled_bytes[idx_start:idx_start + 512]

    # Group A
    fm_off = struct.unpack_from('<I', idx_data, 0)[0]
    fs_off = struct.unpack_from('<I', idx_data, 4)[0]
    s1 = struct.unpack_from('<I', idx_data, 8)[0]

    # Group B
    mm_off = struct.unpack_from('<I', idx_data, 12)[0]
    bs_off = struct.unpack_from('<I', idx_data, 16)[0]
    s2 = struct.unpack_from('<I', idx_data, 20)[0]

    assert s1 == 0x7FFFFFFF, f"[{label}] Bad sentinel1: {s1}"
    assert s2 == 0x7FFFFFFF, f"[{label}] Bad sentinel2: {s2}"

    # All offsets should be > 0 and < file size
    file_size = len(compiled_bytes)
    for name, off in [('form_marker', fm_off), ('form_structure', fs_off),
                       ('module_marker', mm_off), ('bsl_code', bs_off)]:
        assert 0 < off < file_size, f"[{label}] Bad {name} offset: {off}"

    return True


def section_headers_ok(compiled_bytes: bytes, label: str):
    """Verify section headers are well-formed."""
    import re

    header_pattern = re.compile(
        rb'\r\n([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8}) \r\n'
    )

    matches = list(header_pattern.finditer(compiled_bytes))
    assert len(matches) >= 5, f"[{label}] Expected >= 5 section headers, got {len(matches)}"

    for m in matches:
        hex1 = int(m.group(1), 16)
        hex2 = int(m.group(2), 16)
        hex3 = int(m.group(3), 16)

        # hex2 (data size) should be > 0
        assert hex2 > 0, f"[{label}] Section at {m.start()}: hex2=0"

        # hex3 should be either SENTINEL or a valid offset
        if hex3 != 0x7FFFFFFF:
            assert 0 < hex3 < len(compiled_bytes), (
                f"[{label}] Section at {m.start()}: bad hex3={hex3}"
            )

    return True


def main():
    forms = collect_test_forms()
    print(f"Found {len(forms)} test forms\n")

    passed = 0
    failed = 0
    errors = []

    for label, form_path in forms:
        try:
            round_trip_single(form_path, label)
            # Also test binary structure of compiled output
            parser = V8FormBinParser()
            compiler = FormBinCompiler()
            original = parser.parse(form_path)
            compiled = compiler.compile(
                module_code=original.module_code,
                form_structure_text=original.form_structure_text,
            )
            header_structure_ok(compiled, label)
            index_table_ok(compiled, label)
            section_headers_ok(compiled, label)
            passed += 1
            print(f"  PASS  {label}")
        except Exception as e:
            failed += 1
            errors.append((label, str(e)))
            print(f"  FAIL  {label}: {e}")

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed, {len(forms)} total")

    if errors:
        print("\nFailures:")
        for label, err in errors:
            print(f"  {label}: {err}")

    return 0 if failed == 0 else 1


def test_exact_rebuild_all_forms():
    parser = V8FormBinParser()
    compiler = FormBinCompiler()
    for label, form_path in collect_test_forms():
        original = parser.parse(form_path)
        rebuilt = compiler.compile(
            module_code=original.module_code,
            form_structure_text=original.form_structure_text,
            source_form_data=original,
        )
        assert rebuilt == form_path.read_bytes(), f"[{label}] exact rebuild mismatch"


def test_json_export_import_semantic():
    parser = V8FormBinParser()
    compiler = FormBinCompiler()
    form_path = TEST_FORMS / 'Documents/1/Form.bin'
    original = parser.parse(form_path)

    payload = parser.export_json_dict(original, mode='semantic')
    assert payload['kind'] == 'semantic'
    assert 'module_code' in payload
    assert 'form_structure_text' in payload
    assert 'lossless' in payload
    assert payload['lossless']['sections']
    assert payload['lossless']['header']

    json_text = json.dumps(payload, ensure_ascii=False, indent=2)
    rebuilt = compiler.compile_from_json_dict(json.loads(json_text))
    reparsed = parser.parse_bytes(rebuilt)

    assert reparsed.module_code == original.module_code
    assert reparsed.form_structure_text == original.form_structure_text


def test_json_export_import_lossless():
    parser = V8FormBinParser()
    compiler = FormBinCompiler()
    form_path = TEST_FORMS / 'Documents/3/Form.bin'
    original = parser.parse(form_path)

    payload = parser.export_json_dict(original, mode='lossless')
    assert payload['kind'] == 'semantic'
    assert 'lossless' in payload
    assert 'sections' in payload['lossless']
    assert 'module_code_b64' in payload['lossless']
    assert 'form_structure_text_b64' in payload['lossless']
    assert payload['lossless']['sections'][0]['data_b64']

    json_text = json.dumps(payload, ensure_ascii=False, indent=2)
    rebuilt = compiler.compile_from_json_dict(json.loads(json_text))

    assert rebuilt == form_path.read_bytes()


def test_json_import_legacy_lossless_root():
    parser = V8FormBinParser()
    compiler = FormBinCompiler()
    form_path = TEST_FORMS / 'Documents/3/Form.bin'
    original = parser.parse(form_path)

    semantic_payload = parser.export_json_dict(original, mode='semantic')
    legacy_payload = {
        'kind': 'lossless',
        'file': original.file_path,
        'header': semantic_payload['header'],
        'sections': semantic_payload['lossless']['sections'],
        'module_code_b64': semantic_payload['lossless']['module_code_b64'],
        'form_structure_text_b64': semantic_payload['lossless']['form_structure_text_b64'],
    }

    rebuilt = compiler.compile_from_json_dict(legacy_payload)
    assert rebuilt == form_path.read_bytes()


if __name__ == '__main__':
    sys.exit(main())
