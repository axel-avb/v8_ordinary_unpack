"""
Tests for the legacy -> managed conversion pipeline on the review forms.

Covers: clean control names/titles, attribute extraction, command extraction,
web JSON schema generation, and the comparison report against the reference
managed form.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from parsers.form_bin_parser_v2 import V8FormBinParser
from parsers.form_structure_parser import FormStructureParser
from parsers.form_web_schema import FormWebSchemaGenerator
from parsers.form_xml_reader import FormXmlReader
from parsers.form_comparison import compare_forms

REVIEW_FORMS = Path(__file__).resolve().parent.parent.parent / 'DataPorcessors' / 'code' / 'ОбработкаДляСравнения' / 'Forms'


def _parse_legacy(name: str):
    bin_parser = V8FormBinParser()
    result = bin_parser.parse(REVIEW_FORMS / name / 'Ext' / 'Form.bin')
    return FormStructureParser().parse_enriched(result.form_structure_text)


class TestCleanParsing:

    def test_control_names_are_clean(self):
        """Control names come from {14,"Name",...}, not command titles."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        names = {c.name for c in parsed.controls}
        assert 'КоманднаяПанель1' in names
        assert 'ОсновныеДействияФормы' in names
        assert 'Группа1' in names
        assert 'Кнопка1' in names
        assert 'ПолеВвода1' in names
        assert 'Флажок1' in names
        assert 'ПолеВыбора1' in names
        # No command-title noise as a control name.
        assert 'Кнопка выполнить нажатие' not in names

    def test_control_titles_are_clean(self):
        """Control titles are the element's own title, not a command's."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        by_name = {c.name: c for c in parsed.controls}
        # The command bar group must NOT pick up its command's title.
        assert by_name['ОсновныеДействияФормы'].title == ''
        assert by_name['Группа1'].title == 'Группа1'
        assert by_name['Кнопка1'].title == 'Кнопка1'
        assert by_name['Надпись1'].title == 'Надпись1'

    def test_control_types_resolved(self):
        """Control UUIDs resolve to the correct managed XML tags."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        by_name = {c.name: c for c in parsed.controls}
        assert by_name['Группа1'].xml_tag == 'UsualGroup'
        assert by_name['Кнопка1'].xml_tag == 'Button'
        assert by_name['Надпись1'].xml_tag == 'LabelField'
        assert by_name['ПолеВвода1'].xml_tag == 'InputField'
        assert by_name['Флажок1'].xml_tag == 'CheckBoxField'
        assert by_name['ПолеВыбора1'].xml_tag == 'InputField'

    def test_attributes_extracted(self):
        """Form attributes are extracted from the type-4 wrapper."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        names = {a.name for a in parsed.attributes}
        assert 'ОбработкаОбъект' in names
        assert 'ПолеВвода1' in names
        assert 'Флажок1' in names
        assert 'ПолеВыбора1' in names
        assert parsed.main_attribute == 'ОбработкаОбъект'

    def test_commands_extracted(self):
        """Form commands are extracted with action and title."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        cmds = {c.name: c for c in parsed.commands}
        assert 'КнопкаВыполнитьНажатие' in cmds
        assert 'Кнопка1Нажатие' in cmds
        assert cmds['КнопкаВыполнитьНажатие'].action == 'КнопкаВыполнитьНажатие'
        assert cmds['КнопкаВыполнитьНажатие'].title == 'Кнопка выполнить нажатие'

    def test_button_command_bound(self):
        """A Button's command_name is its action, not the element name."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        btn = next(c for c in parsed.controls if c.name == 'Кнопка1')
        assert btn.command_name == 'Кнопка1Нажатие'

    def test_choice_list_extracted(self):
        """An InputField with a drop-down list carries its choice values."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        field = next(c for c in parsed.controls if c.name == 'ПолеВыбора1')
        assert field.choice_list == [
            {'value': '1', 'title': 'Знач 1'},
            {'value': '2', 'title': 'Знач 2'},
        ]


class TestWebSchema:

    def test_schema_generates(self):
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        schema = FormWebSchemaGenerator().generate(parsed)
        assert schema['schemaVersion'] == 1
        assert schema['form']['title']
        assert schema['attributes']
        assert schema['commands']
        assert schema['items']

    def test_schema_has_main_attribute(self):
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        schema = FormWebSchemaGenerator().generate(parsed)
        mains = [a for a in schema['attributes'] if a['main']]
        assert len(mains) == 1
        assert mains[0]['name'] == 'ОбработкаОбъект'

    def test_schema_serializable(self):
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        schema = FormWebSchemaGenerator().generate(parsed)
        json.dumps(schema, ensure_ascii=False)  # must not raise

    def test_schema_has_choice_list(self):
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        schema = FormWebSchemaGenerator().generate(parsed)

        def find(nodes):
            for n in nodes:
                if n.get('name') == 'ПолеВыбора1':
                    return n
                r = find(n.get('children', []))
                if r:
                    return r
            return None

        item = find(schema['items'])
        assert item is not None
        assert item['choiceList'] == [
            {'value': '1', 'title': 'Знач 1'},
            {'value': '2', 'title': 'Знач 2'},
        ]


class TestComparison:

    def test_comparison_no_parsing_noise(self):
        """The comparison surfaces only conversion diffs, not parsing noise."""
        parsed = _parse_legacy('ФормаБазовыеЭлементы')
        ref = FormXmlReader().read(REVIEW_FORMS / 'ФормаБазовыеЭлементыУпр' / 'Ext' / 'Form.xml')
        report = compare_forms(parsed, ref, 'ФормаБазовыеЭлементы')
        # The 5 real fields must match exactly (no type/dataPath diffs),
        # except the known LabelField -> LabelDecoration conversion mapping.
        field_diffs = [d for d in report.diffs
                       if d.name in ('ПолеВвода1', 'Флажок1', 'ПолеВыбора1', 'Кнопка1', 'Надпись1')
                       and d.field in ('type', 'dataPath')]
        known = [d for d in field_diffs
                 if d.name == 'Надпись1' and d.field == 'type'
                 and d.generated == 'LabelField' and d.reference == 'LabelDecoration']
        assert len(known) == 1
        assert len(field_diffs) == 1, f"parsing noise in fields: {field_diffs}"

    def test_empty_form_parses(self):
        parsed = _parse_legacy('ПустаяФорма')
        assert parsed.controls
        assert parsed.main_attribute == 'ОбработкаОбъект'
        assert any(c.name == 'КнопкаВыполнитьНажатие' for c in parsed.commands)
