"""Проверка двух предметных примеров и их эталонных результатов."""

import tomllib
from pathlib import Path

import pytest

from config_translator import translate_file

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.mark.parametrize("name", ["server", "greenhouse"])
def test_example(name):
    """Сравнивать результат трансляции с отдельным эталоном TOML."""
    expected = (EXAMPLES / f"{name}.toml").read_text(encoding="utf-8")
    actual = translate_file(EXAMPLES / f"{name}.conf")
    assert tomllib.loads(actual) == tomllib.loads(expected)
