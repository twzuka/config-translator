"""Проверки всех конструкций и вложенности языка варианта 13."""

import tomllib

import pytest

from config_translator import TranslationError, translate
from config_translator.evaluator import evaluate
from config_translator.parser import parse


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("0", 0),
        ("+0", 0),
        ("-0", 0),
        ("42", 42),
        ("+42", 42),
        ("-42", -42),
        ("{}", []),
        ("{1. -2. +3}", [1, -2, 3]),
        ("$[]", {}),
        ("$[a: 1, b_2: -3]", {"a": 1, "b_2": -3}),
        ("{{1.2}.{}.3}", [[1, 2], [], 3]),
        ("$[a: $[b: 2]]", {"a": {"b": 2}}),
        ("{$[a: {1.2}].$[]}", [{"a": [1, 2]}, {}]),
        ('" комментарий\n42', 42),
        ('42 " комментарий без перевода строки', 42),
        ("<!-- много\nстрок --> 42", 42),
        ('$[<!-- между --> a: 1, " ещё\nb: 2]', {"a": 1, "b": 2}),
        ("\t\r\n$[a: 1]\r\n", {"a": 1}),
    ],
)
def test_values(source, expected):
    """Разбирать числа, комментарии, пустые и вложенные коллекции."""
    assert evaluate(parse(source)) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("base: 7 |base|", 7),
        ("a: {} +1", 1),
        ("a: $[] -1", -1),
        ("a: 2 b: |a+3| |b*2|", 10),
        ("|1+2*3|", 7),
        ("|(1+2)*3|", 9),
        ("|10-3-2|", 5),
        ("|2*3*4|", 24),
        ("|1+-2|", -1),
        ("|1--2|", 3),
        ("|-(2+3)|", -5),
        ("|+2|", 2),
        ("|mod(17,5)|", 2),
        ("|mod(-7,3)|", 2),
        ("|mod(7,-3)|", -2),
        ("|mod(mod(20,7),4)|", 2),
        ("|concat({1.2},{3.4})|", [1, 2, 3, 4]),
        ("|concat({},{})|", []),
        ("a: {1.2} |concat(a,{3})|", [1, 2, 3]),
        ("|concat({{1}},{ $[a: 2] })|", [[1], {"a": 2}]),
        ("a: $[x: 1] |a|", {"x": 1}),
        ("a: 5 $[x: {|a|. |a+1|}]", {"x": [5, 6]}),
        ("mod: 5 |mod+1|", 6),
        ("|concat(concat({1},{2}),{3})|", [1, 2, 3]),
        ("|mod(3+4,2*3)|", 1),
        ("|concat({|1+2|},{|mod(8,3)|})|", [3, 2]),
    ],
)
def test_constants_and_expressions(source, expected):
    """Вычислять ссылки, вложенные вызовы и приоритеты операций."""
    assert evaluate(parse(source)) == expected


@pytest.mark.parametrize(
    "source",
    [
        "",
        " ",
        '" только комментарий',
        "<!-- только комментарий -->",
        "+ 1",
        "- 1",
        "{+ 1}",
        "01",
        "+01",
        "-01",
        "1.5",
        "1e3",
        "0x10",
        "--1",
        "1 2",
        "true",
        "name",
        "q(строка)",
        "[1,2]",
        "{1,2}",
        "{1.}",
        "{.1}",
        "{1..2}",
        "{1",
        "$[a:1,]",
        "$[A:1]",
        "$[_a:1]",
        "$[a-b:1]",
        "$[a:1 b:2]",
        "$[a=1]",
        "$[a:1",
        "$[a:1] garbage",
        "a: 1",
        "a: 1; |a|",
        "|1/2|",
        "|1+|",
        "|1",
        "|01+2|",
        "|mod(1 2)|",
        "<!-- не закрыт",
    ],
)
def test_invalid_syntax(source):
    """Отклонять весь неверный ввод, а не только его первый фрагмент."""
    with pytest.raises(TranslationError, match="Синтаксическая ошибка"):
        translate(source)


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("|unknown|", "не объявлена"),
        ("a: |a| |a|", "не объявлена"),
        ("a: |b| b: 2 |a|", "не объявлена"),
        ("a: 1 a: 2 |a|", "уже объявлена"),
        ("$[a:1, a:2]", "Повторный ключ"),
        ("$[a:$[b:1,b:2]]", "Повторный ключ"),
        ("|sqrt(4)|", "Неизвестная функция"),
        ("|mod()|", "два аргумента"),
        ("|mod(1)|", "два аргумента"),
        ("|mod(1,2,3)|", "два аргумента"),
        ("|concat({})|", "два аргумента"),
        ("|mod(1,0)|", "Деление на ноль"),
        ("|mod({},2)|", "целых чисел"),
        ("|mod(2,{})|", "целых чисел"),
        ("|concat(1,{})|", "два массива"),
        ("|concat({},1)|", "два массива"),
        ("|{}+1|", "целых чисел"),
        ("|{}-1|", "целых чисел"),
        ("|1-{}|", "целых чисел"),
        ("|{}*2|", "целых чисел"),
        ("|-$[]|", "целых чисел"),
    ],
)
def test_semantic_errors(source, message):
    """Сообщать ошибки типов, имён, арности и повторных объявлений."""
    with pytest.raises(TranslationError, match=message):
        translate(source)


def test_error_coordinates():
    """Сохранять координаты для синтаксических и смысловых ошибок."""
    with pytest.raises(TranslationError) as caught:
        translate("$[\nvalue: |missing|\n]")
    assert (caught.value.line, caught.value.column) == (2, 9)
    assert "Строка 2, столбец 9" in str(caught.value)
    with pytest.raises(TranslationError) as caught:
        translate("$[\na: ?\n]")
    assert (caught.value.line, caught.value.column) == (2, 4)
    assert "^" in str(caught.value)


def test_constants_are_isolated():
    """Не переносить константы между последовательными трансляциями."""
    translate("private: 5 |private|")
    with pytest.raises(TranslationError, match="не объявлена"):
        translate("|private|")


def test_concat_does_not_change_constant():
    """Объединение массивов не должно менять исходную константу."""
    result = tomllib.loads(
        translate("a: {1} $[joined: |concat(a,{2})|, original: |a|]")
    )
    assert result == {"joined": [1, 2], "original": [1]}
