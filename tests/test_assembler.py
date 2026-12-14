"""Проверки полей, границ и командной строки."""

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "examples/spec.json"


def assemble(source, output, *options):
    """Запустить ассемблер с путями относительно вызывающей папки."""
    return subprocess.run(
        [ROOT / "run.sh", "-i", source, "-o", output, *options],
        cwd=output.parent, capture_output=True, text=True, check=False,
    )


class AssemblerTests(unittest.TestCase):
    """Проверить спецификацию через настоящий скрипт запуска."""

    def test_specification(self):
        """Сравнить вывод и двоичный файл со спецификацией УВМ."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "program.bin"
            result = assemble(SPEC, output, "--test")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), [
                "0xCA, 0x1C, 0x00, 0x00",
                "0x03",
                "0x8D, 0x1B, 0x00, 0x00",
                "0x78, 0x02",
                "Собрано команд: 4",
            ])
            expected = bytes.fromhex("CA 1C 00 00 03 8D 1B 00 00 78 02")
            self.assertEqual(output.read_bytes(), expected)

    def test_limits(self):
        """Допустить нулевые и максимальные значения операндов."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.json"
            source.write_text(
                '[{"op":"load","value":16777215},'
                '{"op":"write","address":4194303},'
                '{"op":"sqrt","offset":127},{"op":"load","value":0}]'
            )
            output = Path(folder) / "code.bin"
            result = assemble(source, output)
            self.assertEqual(result.stdout, "Собрано команд: 4\n")
            expected = bytes.fromhex(
                "FA FF FF 07 FD FF FF 01 F8 03 02 00 00 00"
            )
            self.assertEqual(output.read_bytes(), expected)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_input(self):
        """Отклонить ошибки структуры, типов и разрядности."""
        cases = [
            "[", "{}", "[null]", '[{"op":"bad"}]', '[{"op":"write"}]',
            '[{"op":"load","value":true}]', '[{"op":"load","value":1.0}]',
            '[{"op":"read","op":"read"}]', '[{"op":"read","address":0}]',
            '[{"op":"load","value":16777216}]',
            '[{"op":"write","address":4194304}]',
            '[{"op":"sqrt","offset":128}]', '[{"op":"sqrt","offset":-1}]',
        ]
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.json"
            output = Path(folder) / "code.bin"
            output.write_bytes(b"old")
            for case in cases:
                with self.subTest(case=case):
                    source.write_text(case)
                    result = assemble(source, output)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("Ошибка", result.stderr)
                    self.assertEqual(output.read_bytes(), b"old")

    def test_empty_program(self):
        """Перезаписать старый файл пустой программой."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "empty.json"
            source.write_text("[]")
            output = Path(folder) / "old.bin"
            output.write_bytes(b"old")
            result = assemble(source, output, "-t")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(output.read_bytes(), b"")
            self.assertEqual(result.stdout, "Собрано команд: 0\n")

    def test_file_errors(self):
        """Защитить исходник и обработать недоступные пути."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.json"
            source.write_text("[]")
            self.assertEqual(assemble(source, source).returncode, 1)
            self.assertEqual(source.read_text(), "[]")
            self.assertEqual(assemble(source, Path(folder)).returncode, 1)
            missing = Path(folder) / "missing.json"
            self.assertEqual(assemble(missing, source).returncode, 1)
