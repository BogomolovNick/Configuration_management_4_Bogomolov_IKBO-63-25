"""Командная строка ассемблера УВМ."""

import argparse
import sys
from pathlib import Path

from assembler import read_program


def parse_args() -> argparse.Namespace:
    """Получить пути и флаг тестового режима."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ, вариант 2")
    parser.add_argument("-i", "--input", type=Path, required=True,
                        help="исходная программа JSON")
    parser.add_argument("-o", "--output", type=Path, required=True,
                        help="путь к двоичному файлу (запись с этапа 2)")
    parser.add_argument("-t", "--test", action="store_true",
                        help="показать поля команд")
    return parser.parse_args()


def main() -> int:
    """Проверить программу и вывести поля в тестовом режиме."""
    args = parse_args()
    try:
        program = read_program(args.input)
    except (OSError, ValueError, RecursionError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    if args.test:
        for instruction in program:
            print(instruction.fields())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
