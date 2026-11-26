"""Синтаксический разбор по грамматике Lark варианта 13."""

from functools import lru_cache
from importlib.resources import files

from lark import Lark, Tree, UnexpectedInput

from config_translator.errors import TranslationError


@lru_cache(maxsize=1)
def _get_parser() -> Lark:
    """Загрузить грамматику из пакета и создать Earley-парсер один раз."""
    grammar = files("config_translator").joinpath("grammar.lark")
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
