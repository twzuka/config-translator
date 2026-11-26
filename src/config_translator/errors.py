"""Ошибки трансляции с координатами в исходном тексте."""

from lark import Tree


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
