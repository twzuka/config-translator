"""Преобразование исходного языка в стандартный TOML."""

from pathlib import Path

import tomli_w

from config_translator.errors import TranslationError
from config_translator.evaluator import Value, evaluate
from config_translator.parser import parse

TOML_INTEGER_MIN = -(2**63)
TOML_INTEGER_MAX = 2**63 - 1


def _validate_integers(value: Value) -> None:
    """Проверить диапазон целых TOML во всех вложенных значениях."""
    if isinstance(value, int):
        if not TOML_INTEGER_MIN <= value <= TOML_INTEGER_MAX:
            raise TranslationError(
                "Результат выходит за диапазон целых TOML: "
                f"{TOML_INTEGER_MIN}..{TOML_INTEGER_MAX}"
            )
    elif isinstance(value, list):
        for item in value:
            _validate_integers(item)
    else:
        for item in value.values():
            _validate_integers(item)


def translate(text: str) -> str:
    """Разобрать, вычислить и сериализовать документ в TOML.

    Корневой словарь становится таблицей TOML. Число или массив
    помещаются под ключ value, поскольку TOML требует корневую таблицу.
    """
    value = evaluate(parse(text))
    _validate_integers(value)
    document = value if isinstance(value, dict) else {"value": value}
    return tomli_w.dumps(document)


def translate_file(path: str | Path) -> str:
    """Прочитать UTF-8-файл, допустив BOM, и вернуть текст TOML."""
    return translate(Path(path).read_text(encoding="utf-8-sig"))
