"""Транслятор учебного конфигурационного языка, вариант 13."""

from config_translator.errors import TranslationError
from config_translator.translator import translate, translate_file

__all__ = ["TranslationError", "translate", "translate_file"]
