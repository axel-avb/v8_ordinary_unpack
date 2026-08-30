"""
FormBinCompiler: compiles 1C Form.bin files from component parts.

Produces binary files compatible with 1C:Enterprise ordinary forms.
Supports Layout A (split form structure) and Layout B (single section)
with automatic selection based on form structure size.
"""
from __future__ import annotations

import os
import struct
from pathlib import Path
from typing import Optional


class FormBinCompiler:
    """Compiles 1C Form.bin files from module code and form structure text."""

    MAGIC = b'\xff\xff\xff\x7f'
    SENTINEL = 0x7FFFFFFF
    FORMAT_VERSION = 0x200       # 512
    SECTION_COUNT = 2
    HEADER_SIZE = 16
    INDEX_DATA_SIZE = 512
    SECTION_HEADER_SIZE = 31    # \r\n + 8 hex + ' ' + 8 hex + ' ' + 8 hex + ' \r\n'
    FORM_MARKER_SIZE = 32
    MODULE_MARKER_SIZE = 36
    UTF8_BOM = b'\xef\xbb\xbf'
    SPLIT_THRESHOLD = 50_000    # bytes: use Layout A if form_structure exceeds this

    def compile(
        self,
        module_code: str,
        form_structure_text: str,
        form_marker_guid: Optional[bytes] = None,
        module_marker_guid: Optional[bytes] = None,
    ) -> bytes:
        """
        Compile Form.bin from component parts.

        Args:
            module_code: 1C BSL module source code.
            form_structure_text: Curly-brace form structure text.
            form_marker_guid: 16-byte GUID for form marker (auto-generated if None).
            module_marker_guid: 16-byte GUID for module marker (auto-generated if None).

        Returns:
            Complete Form.bin file contents as bytes.
        """
        if form_marker_guid is None:
            form_marker_guid = self._generate_guid()
        if module_marker_guid is None:
            module_marker_guid = self._generate_guid()

        # Prepare BSL code
        code_bytes = self._prepare_bsl_code(module_code)

        # Prepare form structure
        struct_bytes = form_structure_text.encode('utf-8')
        if not struct_bytes.startswith(self.UTF8_BOM):
            struct_bytes = self.UTF8_BOM + struct_bytes

        # Decide layout
        use_split = len(struct_bytes) > self.SPLIT_THRESHOLD

        # Build sections and record header offsets
        buf = bytearray()
        offsets = {}  # section_name -> header_offset (start of \r\n)

        # 1. File header (16 bytes)
        buf.extend(self._build_file_header())

        # 2. Index section header + placeholder data
        idx_header_offset = len(buf)
        buf.extend(self._build_section_header(self.INDEX_DATA_SIZE))
        offsets['index'] = idx_header_offset
        idx_data_start = len(buf)
        buf.extend(b'\x00' * self.INDEX_DATA_SIZE)

        # 3. Form marker section
        fm_header_offset = len(buf)
        buf.extend(self._build_section_header(self.FORM_MARKER_SIZE))
        offsets['form_marker'] = fm_header_offset
        buf.extend(self._build_form_marker(form_marker_guid))

        if use_split:
            # Layout A: form structure is split
            # 4. Form structure (first part)
            fs_header_offset = len(buf)
            offsets['form_structure'] = fs_header_offset
            split_point = len(struct_bytes) // 2
            # Find a safe split point (don't split a UTF-8 multi-byte sequence)
            while split_point < len(struct_bytes) and (struct_bytes[split_point] & 0xC0) == 0x80:
                split_point += 1
            part1 = struct_bytes[:split_point]
            part2 = struct_bytes[split_point:]
            # hex3 will be patched later to point to trailing section
            buf.extend(self._build_section_header(len(part1), logical_size=len(struct_bytes)))
            buf.extend(part1)

            # 5. Module marker
            mm_header_offset = len(buf)
            buf.extend(self._build_section_header(self.MODULE_MARKER_SIZE))
            offsets['module_marker'] = mm_header_offset
            buf.extend(self._build_module_marker(module_marker_guid))

            # 6. BSL code
            bs_header_offset = len(buf)
            buf.extend(self._build_section_header(len(code_bytes)))
            offsets['bsl_code'] = bs_header_offset
            buf.extend(code_bytes)

            # 7. Trailing section (rest of form structure)
            tr_header_offset = len(buf)
            buf.extend(self._build_section_header(len(part2), logical_size=0))
            buf.extend(part2)

            # Patch hex3 in form structure header to point to trailing section
            self._patch_section_header(buf, fs_header_offset,
                                       logical_size=len(struct_bytes),
                                       data_size=len(part1),
                                       continuation_offset=tr_header_offset)
        else:
            # Layout B: no split
            # 4. Module marker
            mm_header_offset = len(buf)
            buf.extend(self._build_section_header(self.MODULE_MARKER_SIZE))
            offsets['module_marker'] = mm_header_offset
            buf.extend(self._build_module_marker(module_marker_guid))

            # 5. BSL code
            bs_header_offset = len(buf)
            buf.extend(self._build_section_header(len(code_bytes)))
            offsets['bsl_code'] = bs_header_offset
            buf.extend(code_bytes)

            # 6. Form structure (complete)
            fs_header_offset = len(buf)
            buf.extend(self._build_section_header(len(struct_bytes)))
            offsets['form_structure'] = fs_header_offset
            buf.extend(struct_bytes)

        # Patch index table
        self._patch_index(buf, idx_data_start, offsets)

        return bytes(buf)

    def compile_to_file(
        self,
        output_path: Path,
        module_code: str,
        form_structure_text: str,
        form_marker_guid: Optional[bytes] = None,
        module_marker_guid: Optional[bytes] = None,
    ) -> None:
        """Compile and write Form.bin to a file."""
        data = self.compile(
            module_code,
            form_structure_text,
            form_marker_guid,
            module_marker_guid,
        )
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(data)

    # ------------------------------------------------------------------
    # Section builders
    # ------------------------------------------------------------------

    def _build_file_header(self) -> bytes:
        """Build the 16-byte file header."""
        return (
            self.MAGIC
            + struct.pack('<I', self.FORMAT_VERSION)
            + struct.pack('<I', self.SECTION_COUNT)
            + struct.pack('<I', 0)
        )

    def _build_section_header(
        self,
        data_size: int,
        logical_size: Optional[int] = None,
        continuation_offset: Optional[int] = None,
    ) -> bytes:
        """Build a 31-byte section header."""
        hex1 = logical_size if logical_size is not None else data_size
        hex2 = data_size
        hex3 = continuation_offset if continuation_offset is not None else self.SENTINEL

        return (
            b'\r\n'
            + f'{hex1:08x}'.encode('ascii')
            + b' '
            + f'{hex2:08x}'.encode('ascii')
            + b' '
            + f'{hex3:08x}'.encode('ascii')
            + b' \r\n'
        )

    def _build_form_marker(self, guid: bytes) -> bytes:
        """Build the 32-byte form marker section data."""
        # guid is 16 bytes, duplicated
        return (
            guid[:16]
            + guid[:16]
            + b'\x00\x00\x00\x00'
            + 'form'.encode('utf-16-le')
            + b'\x00\x00\x00\x00'
        )

    def _build_module_marker(self, guid: bytes) -> bytes:
        """Build the 36-byte module marker section data."""
        return (
            guid[:16]
            + guid[:16]
            + b'\x00\x00\x00\x00'
            + 'module'.encode('utf-16-le')
            + b'\x00\x00'
        )

    def _prepare_bsl_code(self, code: str) -> bytes:
        """Encode BSL code to bytes with UTF-8 BOM."""
        # Strip NUL bytes
        clean = code.replace('\x00', '')
        raw = clean.encode('utf-8')
        if not raw.startswith(self.UTF8_BOM):
            raw = self.UTF8_BOM + raw
        return raw

    def _generate_guid(self) -> bytes:
        """Generate a random 16-byte GUID."""
        return os.urandom(16)

    # ------------------------------------------------------------------
    # Patching
    # ------------------------------------------------------------------

    def _patch_index(
        self,
        buf: bytearray,
        idx_data_start: int,
        offsets: dict,
    ) -> None:
        """Write section header offsets into the index table."""
        base = idx_data_start
        fmt = '<I'

        # Group A: form_marker, form_structure, SENTINEL
        struct.pack_into(fmt, buf, base + 0, offsets['form_marker'])
        struct.pack_into(fmt, buf, base + 4, offsets['form_structure'])
        struct.pack_into(fmt, buf, base + 8, self.SENTINEL)

        # Group B: module_marker, bsl_code, SENTINEL
        struct.pack_into(fmt, buf, base + 12, offsets['module_marker'])
        struct.pack_into(fmt, buf, base + 16, offsets['bsl_code'])
        struct.pack_into(fmt, buf, base + 20, self.SENTINEL)

    def _patch_section_header(
        self,
        buf: bytearray,
        offset: int,
        logical_size: int,
        data_size: int,
        continuation_offset: int,
    ) -> None:
        """Overwrite a section header at the given offset."""
        new_header = self._build_section_header(
            data_size, logical_size, continuation_offset
        )
        buf[offset:offset + self.SECTION_HEADER_SIZE] = new_header


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    import sys
    import json

    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <input.json> <output.bin>")
        print()
        print("input.json format:")
        print(json.dumps({
            "module_code": "Процедура ПриОткрытии()\nКонецПроцедуры",
            "form_structure_text": "{27,\n{18,...}\n}"
        }, ensure_ascii=False, indent=2))
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    compiler = FormBinCompiler()
    compiler.compile_to_file(
        output_path,
        module_code=data.get('module_code', ''),
        form_structure_text=data.get('form_structure_text', ''),
    )
    print(f"Compiled {output_path} ({output_path.stat().st_size} bytes)")


if __name__ == '__main__':
    main()
