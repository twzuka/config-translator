"""Проверки CLI через реальный процесс и разделение stdout/stderr."""

import os
import subprocess
import sys
import tomllib
from io import StringIO

import pytest

from config_translator.cli import main

SUCCESS = 0
TRANSLATION_FAILURE = 1
ARGUMENT_FAILURE = 2


def run_cli(*arguments):
    """Запустить пакет отдельным процессом с предсказуемой кодировкой."""
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, "-m", "config_translator", *map(str, arguments)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
        check=False,
    )


@pytest.mark.parametrize("option", ["-i", "--input"])
def test_cli_success(tmp_path, option):
    """Читать путь через ключ, выводить только TOML и код 0."""
    source = tmp_path / "конфигурация сервера.conf"
    source.write_text("base: 8000 $[port: |base+80|]", encoding="utf-8")
    result = run_cli(option, source)
    assert result.returncode == SUCCESS
    assert tomllib.loads(result.stdout) == {"port": 8080}
    assert result.stderr == ""


@pytest.mark.parametrize("source", ["$[a: ?]", "|missing|", "|mod(1,0)|"])
def test_cli_translation_failure(tmp_path, source):
    """При ошибке исходного текста stdout должен оставаться пустым."""
    path = tmp_path / "bad.conf"
    path.write_text(source, encoding="utf-8")
    result = run_cli("-i", path)
    assert result.returncode == TRANSLATION_FAILURE
    assert result.stdout == ""
    assert "Строка" in result.stderr
    assert str(path) in result.stderr
    assert "Traceback" not in result.stderr


def test_cli_missing_file(tmp_path):
    """Сообщать о недоступном файле без Python traceback."""
    result = run_cli("-i", tmp_path / "missing.conf")
    assert result.returncode == TRANSLATION_FAILURE
    assert result.stdout == ""
    assert result.stderr
    assert "Traceback" not in result.stderr


def test_cli_bad_encoding(tmp_path):
    """Некорректная кодировка не должна приводить к traceback."""
    path = tmp_path / "bad.conf"
    path.write_bytes(b"\xff\xfe")
    result = run_cli("-i", path)
    assert result.returncode == TRANSLATION_FAILURE
    assert result.stdout == ""
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("arguments", [[], ["file.conf"], ["--unknown"]])
def test_cli_missing_arguments(arguments):
    """Без обязательного ключа CLI должен завершаться с кодом 2."""
    result = run_cli(*arguments)
    assert result.returncode == ARGUMENT_FAILURE
    assert result.stdout == ""
    assert "Ошибка аргументов" in result.stderr


def test_cli_help():
    """Справка должна описывать путь к исходному файлу."""
    result = run_cli("--help")
    assert result.returncode == SUCCESS
    assert "--input" in result.stdout
    assert result.stderr == ""


def test_cli_deep_nesting(tmp_path, monkeypatch, capsys):
    """Ограничение глубины должно давать управляемую ошибку CLI."""
    path = tmp_path / "deep.conf"
    path.write_text("{" * 1500 + "1" + "}" * 1500, encoding="utf-8")
    assert main(["-i", str(path)]) == TRANSLATION_FAILURE
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "глубина" in captured.err


def test_cli_output_failure(tmp_path, monkeypatch, capsys):
    """Сообщать об ошибке записи выходного потока."""
    path = tmp_path / "source.conf"
    path.write_text("1", encoding="utf-8")

    class BrokenOutput(StringIO):
        """Поток с искусственной ошибкой записи."""

        def write(self, text):
            """Имитировать закрытый канал вывода."""
            raise BrokenPipeError("closed")

    monkeypatch.setattr(sys, "stdout", BrokenOutput())
    assert main(["-i", str(path)]) == TRANSLATION_FAILURE
    assert "Ошибка вывода" in capsys.readouterr().err
