"""Интерфейс командной строки: файл на входе, TOML в stdout."""

import argparse
import sys
from pathlib import Path

from config_translator.errors import TranslationError
from config_translator.translator import translate_file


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
