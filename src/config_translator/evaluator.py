"""Вычисление дерева языка без выполнения пользовательского Python-кода."""

from operator import add, mul, neg, pos, sub
from typing import TypeAlias

from lark import Tree

from config_translator.errors import error_at

Value: TypeAlias = int | list["Value"] | dict[str, "Value"]
BINARY_OPERATIONS = {"add": add, "subtract": sub, "multiply": mul}
UNARY_OPERATIONS = {"positive": pos, "negative": neg}
BINARY_ARITY = 2
ZERO_DIVISOR = 0


class Evaluator:
    """Вычислитель с отдельной таблицей констант для каждого документа."""

    def __init__(self):
        """Создать пустую таблицу констант."""
        self.constants: dict[str, Value] = {}

    def evaluate(self, node: Tree) -> Value:
        """Вычислить узел, выбирая только известный обработчик грамматики."""
        if node.data in BINARY_OPERATIONS:
            return self._binary(node)
        if node.data in UNARY_OPERATIONS:
            return self._unary(node)
        handler = getattr(self, f"_{node.data}")
        return handler(node)

    def _start(self, node):
        """Вычислить объявления по порядку и вернуть итоговое значение."""
        *declarations, result = node.children
        for declaration in declarations:
            self._declaration(declaration)
        return self.evaluate(result)

    def _declaration(self, node):
        """Объявить константу; повторное объявление запрещено."""
        name, value = node.children
        if name in self.constants:
            raise error_at(f"Константа '{name}' уже объявлена", node)
        self.constants[str(name)] = self.evaluate(value)

    def _integer(self, node):
        """Преобразовать десятичный литерал в целое число."""
        try:
            return int(node.children[0])
        except ValueError as error:
            raise error_at("Слишком длинный целый литерал", node) from error

    def _array(self, node):
        """Вычислить элементы массива с сохранением порядка."""
        return [self.evaluate(child) for child in node.children]

    def _dictionary(self, node):
        """Вычислить словарь, запретив повторяющиеся ключи."""
        result = {}
        for pair in node.children:
            name, value = pair.children
            if name in result:
                raise error_at(f"Повторный ключ '{name}'", pair)
            result[str(name)] = self.evaluate(value)
        return result

    def _computation(self, node):
        """Заменить выражение между вертикальными чертами значением."""
        return self.evaluate(node.children[0])

    def _reference(self, node):
        """Вернуть ранее объявленную константу."""
        name = str(node.children[0])
        if name not in self.constants:
            raise error_at(f"Константа '{name}' не объявлена", node)
        return self.constants[name]

    def _require_integer(self, value, node):
        """Проверить тип операнда арифметической операции."""
        if not isinstance(value, int):
            raise error_at("Арифметика требует целых чисел", node)
        return value

    def _binary(self, node):
        """Применить сложение, вычитание или умножение двух целых."""
        left, right = (
            self._require_integer(self.evaluate(child), node)
            for child in node.children
        )
        return BINARY_OPERATIONS[node.data](left, right)

    def _unary(self, node):
        """Применить унарный плюс или минус к целому числу."""
        value = self.evaluate(node.children[0])
        return UNARY_OPERATIONS[node.data](self._require_integer(value, node))

    def _call(self, node):
        """Проверить имя и арность функции, затем вычислить её результат."""
        name, *arguments = node.children
        functions = {"mod": self._mod, "concat": self._concat}
        if name not in functions:
            raise error_at(f"Неизвестная функция '{name}'", node)
        if len(arguments) != BINARY_ARITY:
            raise error_at(f"Функция '{name}' требует два аргумента", node)
        values = [self.evaluate(argument) for argument in arguments]
        return functions[name](*values, node)

    def _mod(self, left, right, node):
        """Найти остаток от деления с правилами знака Python."""
        left = self._require_integer(left, node)
        right = self._require_integer(right, node)
        if right == ZERO_DIVISOR:
            raise error_at("Деление на ноль в mod()", node)
        return left % right

    def _concat(self, left, right, node):
        """Объединить два массива в новый массив без изменения аргументов."""
        if not isinstance(left, list) or not isinstance(right, list):
            raise error_at("concat() требует два массива", node)
        return left + right


def evaluate(tree: Tree) -> Value:
    """Вычислить документ с новой независимой таблицей констант."""
    return Evaluator().evaluate(tree)
