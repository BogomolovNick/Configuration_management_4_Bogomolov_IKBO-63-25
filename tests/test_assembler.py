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
        """Сравнить поля всех четырёх команд и их порядок."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "program.bin"
            result = assemble(SPEC, output, "--test")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), [
                "A=2, B=921", "A=3", "A=5, B=881", "A=0, B=79",
            ])
            self.assertFalse(output.exists())

    def test_limits(self):
        """Допустить нулевые и максимальные значения операндов."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input.json"
            source.write_text(
                '[{"op":"load","value":16777215},'
                '{"op":"write","address":4194303},'
                '{"op":"sqrt","offset":127},{"op":"load","value":0}]'
            )
            result = assemble(source, Path(folder) / "code.bin")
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
