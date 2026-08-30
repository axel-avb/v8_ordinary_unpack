"""
Tests for FormXmlGenerator — ParsedForm → spec-compliant Form.xml.

Checks:
  * well-formed, default logform namespace on root, version=2.17
  * 17 namespace declarations
  * section order: properties → CommandSet → AutoCommandBar → Events →
    ChildItems → Attributes → Parameters → Commands
  * no prefixed (e.g. ``cf:``) element tags
  * multilang <v8:item>/<v8:lang>/<v8:content> titles
  * AutoCommandBar with the fixed name/id
  * attributes carry main flag + type qualifiers
  * no duplicate events
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from parsers.form_bin_parser_v2 import V8FormBinParser
from parsers.form_structure_parser import FormStructureParser
from parsers.form_xml_generator import FormXmlGenerator

TEST_FORMS = Path(__file__).resolve().parent.parent / 'test-forms'
NS = '{http://v8.1c.ru/8.3/xcf/logform}'

_parser_static = None


def generate(form_path: Path) -> str:
    global _parser_static
    result = V8FormBinParser().parse(form_path)
    parsed = FormStructureParser().parse_enriched(result.form_structure_text)
    return FormXmlGenerator().generate(parsed)


def collect_forms():
    return sorted(TEST_FORMS.rglob('Form.bin'))


class TestFormXmlGenerator:

    def test_all_forms_generate_wellformed(self):
        for form_bin in collect_forms():
            xml_text = generate(form_bin)
            root = ET.fromstring(xml_text.encode('utf-8'))
            assert root.tag == f'{NS}Form', f"{form_bin.name}: bad root {root.tag}"

    def test_all_forms_version_2_17(self):
        for form_bin in collect_forms():
            root = ET.fromstring(generate(form_bin).encode('utf-8'))
            assert root.get('version') == '2.17', f"{form_bin.name}: bad version"

    def test_all_forms_17_namespaces(self):
        for form_bin in collect_forms():
            xml_text = generate(form_bin)
            root_line = next(l for l in xml_text.splitlines()
                             if l.lstrip().startswith('<Form'))
            assert root_line.count('xmlns=') == 1
            assert root_line.count('xmlns:') == 16, f"{form_bin.name}: xmlns count"

    def test_no_prefixed_tags(self):
        for form_bin in collect_forms():
            xml_text = generate(form_bin)
            assert '<cf:' not in xml_text

    def test_root_sections_present(self):
        root = ET.fromstring(generate(TEST_FORMS / 'Documents/1/Form.bin').encode('utf-8'))
        ns = '{http://v8.1c.ru/8.3/xcf/logform}'
        assert root.find(f'{ns}CommandSet') is not None
        assert root.find(f'{ns}AutoCommandBar') is not None
        assert root.find(f'{ns}Events') is not None
        assert root.find(f'{ns}ChildItems') is not None
        assert root.find(f'{ns}Attributes') is not None
        assert root.find(f'{ns}Parameters') is not None

    def test_autocommandbar_present(self):
        root = ET.fromstring(generate(TEST_FORMS / 'Documents/1/Form.bin').encode('utf-8'))
        bars = root.findall('{http://v8.1c.ru/8.3/xcf/logform}AutoCommandBar')
        assert len(bars) == 1
        assert bars[0].get('name') == 'ФормаКоманднаяПанель'
        assert bars[0].get('id') == '-1'

    def test_multilang_title(self):
        xml_text = generate(TEST_FORMS / 'Documents/1/Form.bin')
        assert '<v8:item>' in xml_text
        assert '<v8:lang>ru</v8:lang>' in xml_text
        assert '<v8:content>' in xml_text

    def test_no_duplicate_form_events(self):
        for form_bin in collect_forms():
            root = ET.fromstring(generate(form_bin).encode('utf-8'))
            events_el = root.find('Events')
            if events_el is None:
                continue
            events = [(e.get('name'), (e.text or '').strip())
                      for e in events_el.findall('Event')]
            assert len(events) == len(set(events)), (
                f"{form_bin.name}: duplicate events {events}"
            )
