"""
Tests for FormStructureParser — deep curly-brace parser.

Validates parsing of all 23 Form.bin test files into ParsedForm AST.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from parsers.form_bin_parser_v2 import V8FormBinParser
from parsers.form_structure_parser import FormStructureParser, ParsedForm

TEST_FORMS = Path(__file__).resolve().parent.parent / 'test-forms'


def collect_forms():
    return sorted(TEST_FORMS.rglob('Form.bin'))


def parse_form(form_bin: Path) -> ParsedForm:
    bin_parser = V8FormBinParser()
    result = bin_parser.parse(form_bin)
    struct_parser = FormStructureParser()
    parsed = struct_parser.parse_enriched(result.form_structure_text)
    return parsed


def _build_tree(parsed: ParsedForm):
    if getattr(parsed, 'tree', None) is None:
        parsed = FormStructureParser().parse_enriched("") if False else parsed
    return parsed


class TestFormStructureParser:

    def test_all_forms_parse_without_error(self):
        """Every Form.bin should parse into a ParsedForm without exceptions."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            assert isinstance(parsed, ParsedForm)

    def test_all_forms_have_type(self):
        """Every form should have a valid form type (26 or 27)."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            assert parsed.form_type in (26, 27), (
                f"{form_bin.name}: unexpected type {parsed.form_type}"
            )

    def test_all_forms_have_title(self):
        """Every form should have a non-empty title."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            assert parsed.title, f"{form_bin.name}: missing title"

    def test_all_forms_have_dimensions(self):
        """Every form should have width and height > 0."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            assert parsed.width > 0, f"{form_bin.name}: width is 0"
            assert parsed.height > 0, f"{form_bin.name}: height is 0"

    def test_all_forms_have_controls(self):
        """Every form should have at least one control."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            assert len(parsed.controls) > 0, f"{form_bin.name}: no controls"

    def test_all_forms_have_hierarchy(self):
        """Every form should have hierarchy entries."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            assert len(parsed.hierarchy) > 0, f"{form_bin.name}: no hierarchy"

    def test_controls_have_names(self):
        """All controls should have names (assigned defaults if needed)."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            for ctrl in parsed.controls:
                assert ctrl.name, (
                    f"{form_bin.name}: control [{ctrl.index}] has no name"
                )

    def test_controls_have_xml_tags(self):
        """All controls should have resolved XML tags."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            for ctrl in parsed.controls:
                assert ctrl.xml_tag, (
                    f"{form_bin.name}: control [{ctrl.index}] has no xml_tag"
                )

    def test_controls_have_coordinates(self):
        """Controls should have non-negative coordinates."""
        for form_bin in collect_forms():
            parsed = parse_form(form_bin)
            for ctrl in parsed.controls:
                assert ctrl.x >= 0, f"{form_bin.name}: ctrl [{ctrl.index}] x < 0"
                assert ctrl.y >= 0, f"{form_bin.name}: ctrl [{ctrl.index}] y < 0"

    def test_specific_form_data_processors_2(self):
        """DataProcessors/2 should have 3 attributes and 5 controls."""
        parsed = parse_form(TEST_FORMS / 'DataProcessors/2/Form.bin')
        assert parsed.title == 'Добавление дипломов'
        assert parsed.width == 447
        assert parsed.height == 450
        assert len(parsed.attributes) == 3
        attr_names = {a.name for a in parsed.attributes}
        assert 'ОбработкаОбъект' in attr_names
        assert 'Выгрузка' in attr_names
        assert len(parsed.controls) == 5

    def test_specific_form_common_forms_2_events(self):
        """CommonForms/2 should have 2 unique form-level events."""
        parsed = parse_form(TEST_FORMS / 'CommonForms/2/Form.bin')
        assert parsed.title == 'Выбор поля'
        event_names = {e.event_name_ru for e in parsed.events}
        assert 'ПередОткрытием' in event_names
        assert 'ПередЗакрытием' in event_names

    def test_documents_6_large_form(self):
        """Documents/6 is the largest form — should have many controls."""
        parsed = parse_form(TEST_FORMS / 'Documents/6/Form.bin')
        assert len(parsed.controls) >= 50
        assert len(parsed.hierarchy) >= 100
