"""Чтение конфигурации, преобразование в TOML и командная строка."""

import argparse
import sys
from pathlib import Path

import tomli_w

from src.evaluator import Value, evaluate
from src.parser import TranslationError, parse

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


class InputParser(argparse.ArgumentParser):
    """Парсер CLI с сообщениями об ошибках на русском языке."""

    def error(self, message):
        """Вывести справку по синтаксису и завершиться с кодом 2."""
        self.print_usage(sys.stderr)
        self.exit(2, f"Ошибка аргументов: {message}\n")


def create_argument_parser() -> argparse.ArgumentParser:
    """Описать обязательный путь к файлу и стандартную справку."""
    parser = InputParser(
        description="Транслятор конфигурационного языка в TOML, вариант 13"
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="путь к исходному файлу UTF-8",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Выполнить CLI; вернуть 0 при успехе и 1 при ошибке трансляции."""
    arguments = create_argument_parser().parse_args(argv)
    try:
        result = translate_file(arguments.input)
    except (TranslationError, OSError, UnicodeError) as error:
        print(f"{arguments.input}: {error}", file=sys.stderr)
        return 1
    except RecursionError:
        print("Слишком большая глубина вложенности", file=sys.stderr)
        return 1
    try:
        sys.stdout.write(result)
    except (BrokenPipeError, UnicodeError, OSError) as error:
        print(f"Ошибка вывода: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
