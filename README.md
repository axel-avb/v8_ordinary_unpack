# 1C Form.bin Parser & Compiler

Инструментарий для разбора и сборки бинарных файлов форм 1С:Предприятие.

Проект умеет:
- парсить `Form.bin` в структуру данных;
- извлекать код модуля формы;
- разбирать curly-brace представление структуры формы;
- генерировать `Form.xml`;
- генерировать человекочитаемое текстовое описание;
- собирать `Form.bin` обратно из кода и структуры;
- восстанавливать `Form.bin` 1:1 из уже распарсенного файла.

## Структура каталога

```text
v8form-parser-v2/
├── parsers/                   # канонический пакет с реализацией
│   ├── form_bin_compiler.py   # сборка Form.bin
│   ├── form_bin_parser.py     # legacy-обёртка для извлечения кода
│   ├── form_bin_parser_v2.py  # бинарный парсер Form.bin
│   ├── form_structure_parser.py
│   ├── form_text_generator.py
│   ├── form_type_mapper.py
│   └── form_xml_generator.py
├── test-forms/                # тестовые формы 1С
└── tests/                     # исходники тестов
```

## Тестовые данные

В каталоге `test-forms/` лежат формы для проверки парсера и компилятора.

Примеры:
- `test-forms/CommonForms/2/Form.bin`
- `test-forms/DataProcessors/2/Form.bin`
- `test-forms/Documents/1/Form.bin`
- `test-forms/Documents/6/Form.bin`

## Установка

Зависимостей нет, используется только стандартная библиотека Python 3.6+.

Если вы используете файлы прямо из этой папки, запускайте примеры из каталога `v8form-parser-v2`.
Если хотите подключать их из другого проекта, добавьте этот каталог в `PYTHONPATH`.

## Краткая справка

- Обычная сборка: `module_code` + `form_structure_text`.
- Точная сборка 1:1: `source_form_data` из `V8FormBinParser.parse(...)`.
- JSON-экспорт: `--json-mode semantic|lossless`.
- `lossless` лежит внутри `semantic.lossless` и хранит raw bytes в base64.

## Режимы

- `semantic` - для чтения человеком.
- `semantic.lossless` - для exact rebuild.
- `--exact` - для прямой 1:1 перепаковки.

## CLI примеры

- `python -m parsers.form_xml_generator input.bin output/Form.xml` - сгенерировать управляемую форму из `Form.bin`.
- `python -m parsers.form_bin_compiler --json-mode semantic input.bin output.json` - экспорт для чтения человеком.
- `python -m parsers.form_bin_compiler --json-mode lossless input.bin output.json` - экспорт для exact rebuild.
- `python -m parsers.form_bin_compiler --exact input.bin output/Form.bin` - прямая 1:1 перепаковка.

## Быстрый старт

### Парсинг `Form.bin`

```python
from pathlib import Path

from parsers.form_bin_parser_v2 import V8FormBinParser
from parsers.form_structure_parser import FormStructureParser
from parsers.form_xml_generator import FormXmlGenerator

bin_parser = V8FormBinParser()
result = bin_parser.parse(Path("test-forms/DataProcessors/2/Form.bin"))

struct_parser = FormStructureParser()
parsed = struct_parser.parse_enriched(result.form_structure_text)

xml = FormXmlGenerator().generate(parsed)
print(xml)
```

### Парсинг `Form.bin` в текст

```python
from pathlib import Path

from parsers.form_bin_parser_v2 import V8FormBinParser
from parsers.form_structure_parser import FormStructureParser
from parsers.form_text_generator import FormTextGenerator

bin_parser = V8FormBinParser()
result = bin_parser.parse(Path("test-forms/Documents/6/Form.bin"))

struct_parser = FormStructureParser()
parsed = struct_parser.parse_enriched(result.form_structure_text)

text = FormTextGenerator().generate(parsed, module_code=result.module_code)
print(text)
```

### Сборка `Form.bin`

```python
from pathlib import Path

from parsers.form_bin_compiler import FormBinCompiler

compiler = FormBinCompiler()
compiler.compile_to_file(
    Path("output/Form.bin"),
    module_code='Процедура ПриОткрытии()\n  // ...\nКонецПроцедуры',
    form_structure_text='{27,\n{18,1,1,800,600,...}\n}',
)
```

### Точная сборка `Form.bin` 1:1

Если нужен байт-в-байт совпадающий бинарник, передавайте в компилятор исходный `FormData`:

```python
from pathlib import Path

from parsers.form_bin_compiler import FormBinCompiler
from parsers.form_bin_parser_v2 import V8FormBinParser

parser = V8FormBinParser()
original = parser.parse(Path("test-forms/DataProcessors/2/Form.bin"))

compiler = FormBinCompiler()
exact = compiler.compile(
    module_code=original.module_code,
    form_structure_text=original.form_structure_text,
    source_form_data=original,
)
```

В этом режиме компилятор не пересобирает layout заново, а перепаковывает исходные секции как есть.

## API Reference

### `V8FormBinParser` — бинарный парсер

Файл: `parsers/form_bin_parser_v2.py`

```python
from parsers.form_bin_parser_v2 import V8FormBinParser

parser = V8FormBinParser()
result = parser.parse(Path("Form.bin"))
```

Возвращает `FormData`:

| Поле | Тип | Описание |
|------|-----|----------|
| `file_path` | `str` | путь к файлу |
| `header` | `FormBinHeader` | заголовок файла |
| `index_values` | `List[int]` | значения таблицы индекса |
| `sections` | `List[SectionDescriptor]` | описания секций |
| `form_structure_text` | `str` | текст curly-brace структуры |
| `form_elements` | `List[FormElement]` | элементы формы |
| `module_code` | `str` | код модуля формы |
| `module_code_section_index` | `int` | индекс секции кода модуля |

### `FormStructureParser` — парсер curly-brace

Файл: `parsers/form_structure_parser.py`

```python
from parsers.form_structure_parser import FormStructureParser, ParsedForm

parser = FormStructureParser()

parsed: ParsedForm = parser.parse(form_structure_text)
parsed: ParsedForm = parser.parse_enriched(form_structure_text)
```

Возвращает `ParsedForm`:

| Поле | Тип | Описание |
|------|-----|----------|
| `form_type` | `int` | тип формы |
| `form_type_name` | `str` | строковое имя типа |
| `title` | `str` | заголовок формы |
| `width` | `int` | ширина |
| `height` | `int` | высота |
| `controls` | `List[FormControl]` | элементы управления |
| `hierarchy` | `List[Tuple[int, int]]` | иерархия (ребёнок, родитель) |
| `attributes` | `List[FormAttribute]` | атрибуты формы |
| `data_bindings` | `List[FormDataBinding]` | привязки данных |
| `events` | `List[FormEvent]` | события формы |
| `properties` | `Dict[str, Any]` | прочие свойства |

### `FormXmlGenerator` — генератор XML

Файл: `parsers/form_xml_generator.py`

```python
from parsers.form_xml_generator import FormXmlGenerator

gen = FormXmlGenerator()
xml = gen.generate(parsed_form)
```

Генерирует `Form.xml` в формате управляемой формы.

### `FormTextGenerator` — текстовое описание

Файл: `parsers/form_text_generator.py`

```python
from parsers.form_text_generator import FormTextGenerator

gen = FormTextGenerator()
text = gen.generate(parsed_form, module_code=result.module_code)
```

Генерирует текстовое описание формы.

### `FormBinCompiler` — компилятор `Form.bin`

Файл: `parsers/form_bin_compiler.py`

```python
from parsers.form_bin_compiler import FormBinCompiler

compiler = FormBinCompiler()
data = compiler.compile(
    module_code="Процедура ПриОткрытии()\nКонецПроцедуры",
    form_structure_text="{27,\n{18,...}\n}",
)
```

Чтобы получить бинарник 1:1, передайте `source_form_data` из `V8FormBinParser.parse(...)`.
Для lossless JSON используйте вложенную подсекцию `semantic.lossless`.

Также доступен вывод в файл:

```python
compiler.compile_to_file(
    Path("output/Form.bin"),
    module_code="Процедура ПриОткрытии()\nКонецПроцедуры",
    form_structure_text="{27,\n{18,...}\n}",
)
```

## Командная строка

### Парсинг `Form.bin`

```bash
python -m parsers.form_bin_parser_v2 test-forms/DataProcessors/2/Form.bin
python -m parsers.form_bin_parser_v2 test-forms/DataProcessors/2/Form.bin --json
python -m parsers.form_bin_parser_v2 test-forms/DataProcessors/2/Form.bin --code-only
python -m parsers.form_bin_parser_v2 test-forms/DataProcessors/2/Form.bin --structure-only
```

### Сборка `Form.bin`

```bash
python -m parsers.form_bin_compiler input.json output/Form.bin
```

### Ключи CLI

`parsers.form_bin_compiler`:

- `input.json output/Form.bin` - обычная сборка по JSON.
- `--json-mode semantic|lossless input.bin output.json` - экспорт JSON.
- `lossless.json output/Form.bin` - exact rebuild 1:1 из JSON-экспорта.
- `--exact input.bin output/Form.bin` - точная перепаковка 1:1.
- `--json-export` - алиас для JSON-экспорта.
- `--json-import` - явный импорт JSON.

Для выбора формата JSON используйте `--json-mode semantic|lossless`:

```bash
python -m parsers.form_bin_compiler --json-mode semantic input.bin output.json
python -m parsers.form_bin_compiler --json-mode lossless input.bin output.json
```

Чтобы собрать `Form.bin` 1:1 из `lossless.json`:

```bash
python -m parsers.form_bin_compiler lossless.json output/Form.bin
```

Чтобы выполнить точную перепаковку исходного файла 1:1:

```bash
python -m parsers.form_bin_compiler --exact test-forms/DataProcessors/2/Form.bin output/Form.bin
```

В этом режиме входной `Form.bin` читается, разбирается и собирается обратно без пересоздания layout.

Формат `lossless` является вложенной подсекцией внутри `semantic` и хранит raw bytes в base64.

Формат `input.json`:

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
  "form_elements": [],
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

## Тесты

Тесты лежат в каталоге `tests/`.

Файлы:
- `tests/test_form_bin_compiler.py`
- `tests/test_form_structure_parser.py`
- `tests/test_form_xml_generator.py`

Тестовые формы для прогона лежат в `test-forms/`.

## Поддерживаемые элементы

Сопоставление UUID и типов элементов управления находится в `parsers/form_type_mapper.py`.

Основные типы:
- `UsualGroup`
- `InputField`
- `LabelField`
- `DecorationField`
- `Button`
- `Hyperlink`
- `Picture`
- `CheckBox`
- `RadioButton`
- `ListField`
- `TreeField`
- `DateField`
- `ConditionalAppearance`

## Примечания

- Проект ориентирован на обычные формы 1С и их бинарное представление `Form.bin`.
- Для обогащённого разбора структуры используйте `FormStructureParser.parse_enriched()`.
- Генерация XML и текста строится поверх `ParsedForm`.
- Компилятор и парсер ориентированы на round-trip: `Form.bin` → структура → `Form.bin`.
