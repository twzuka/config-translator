"""Грамматика Lark и ошибки трансляции с координатами."""

from functools import lru_cache
from pathlib import Path

from lark import Lark, Tree, UnexpectedInput


class TranslationError(ValueError):
    """Ошибка синтаксиса, вычисления или представления результата в TOML."""

    def __init__(self, message, line=None, column=None):
        """Сохранить сообщение и необязательные координаты ошибки."""
        super().__init__(message)
        self.line = line
        self.column = column

    def __str__(self):
        """Добавить строку и столбец к сообщению, если они известны."""
        message = super().__str__()
        if self.line is None:
            return message
        return f"Строка {self.line}, столбец {self.column}: {message}"


def error_at(message: str, node: Tree) -> TranslationError:
    """Создать ошибку с координатами узла дерева Lark."""
    return TranslationError(message, node.meta.line, node.meta.column)


@lru_cache(maxsize=1)
def _get_parser() -> Lark:
    """Загрузить соседний файл грамматики и создать Earley-парсер один раз."""
    grammar = Path(__file__).with_name("grammar.lark")
    return Lark(
        grammar.read_text(encoding="utf-8"),
        parser="earley",
        propagate_positions=True,
        maybe_placeholders=False,
    )


def parse(text: str) -> Tree:
    """Разобрать весь текст; при ошибке сообщить строку и столбец."""
    try:
        return _get_parser().parse(text)
    except UnexpectedInput as error:
        context = error.get_context(text).rstrip()
        message = f"Синтаксическая ошибка\n{context}"
        raise TranslationError(message, error.line, error.column) from error
