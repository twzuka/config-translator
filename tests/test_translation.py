"""Проверки корректности TOML и файлового API."""

import tomllib

import pytest

from config_translator import TranslationError, translate, translate_file
from config_translator.translator import TOML_INTEGER_MAX, TOML_INTEGER_MIN


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("42", {"value": 42}),
        ("{1.2}", {"value": [1, 2]}),
        ("$[]", {}),
        ("$[a: 1]", {"a": 1}),
        ("$[a: $[], b: {}]", {"a": {}, "b": []}),
        ("$[a: {1. $[b: 2]. {3}}]", {"a": [1, {"b": 2}, [3]]}),
        ("hidden: 5 $[a: |hidden|]", {"a": 5}),
    ],
)
def test_toml_round_trip(source, expected):
    """Независимый TOML-парсер должен восстановить исходные значения."""
    assert tomllib.loads(translate(source)) == expected


@pytest.mark.parametrize("number", [TOML_INTEGER_MIN, TOML_INTEGER_MAX])
def test_toml_integer_boundaries(number):
    """Разрешать обе границы диапазона 64-битных целых TOML."""
    assert tomllib.loads(translate(str(number))) == {"value": number}
    assert tomllib.loads(translate(f"|{number}|")) == {"value": number}


@pytest.mark.parametrize(
    "source",
    [
        str(TOML_INTEGER_MAX + 1),
        str(TOML_INTEGER_MIN - 1),
        f"$[a: {{{TOML_INTEGER_MAX + 1}}}]",
        f"|{TOML_INTEGER_MAX}+1|",
    ],
)
def test_toml_integer_overflow(source):
    """Отклонять результат, который не представим целым TOML."""
    with pytest.raises(TranslationError, match="диапазон"):
        translate(source)


def test_long_integer():
    """Слишком длинный литерал должен давать понятную ошибку."""
    with pytest.raises(TranslationError, match="Слишком длинный"):
        translate("9" * 5000)


def test_file_api(tmp_path):
    """Читать файлы UTF-8, включая BOM и путь с пробелами и кириллицей."""
    path = tmp_path / "моя конфигурация.conf"
    path.write_text('$[port: 8080] " комментарий', encoding="utf-8-sig")
    assert tomllib.loads(translate_file(path)) == {"port": 8080}
    assert translate_file(str(path)) == translate_file(path)


def test_file_api_propagates_io_errors(tmp_path):
    """Файловый API должен сохранять стандартные ошибки чтения."""
    with pytest.raises(FileNotFoundError):
        translate_file(tmp_path / "missing.conf")
