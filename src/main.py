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
                        help="путь к двоичному файлу")
    parser.add_argument("-t", "--test", action="store_true",
                        help="показать байты каждой команды")
    return parser.parse_args()


def main() -> int:
    """Записать машинный код и показать число команд."""
    args = parse_args()
    try:
        program = read_program(args.input)
        if args.output.exists() and args.input.samefile(args.output):
            raise ValueError("Исходный и выходной файлы должны различаться")
        chunks = [instruction.encode() for instruction in program]
        args.output.write_bytes(b"".join(chunks))
    except (OSError, ValueError, RecursionError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    if args.test:
        for chunk in chunks:
            print(", ".join(f"0x{byte:02X}" for byte in chunk))
    print(f"Собрано команд: {len(chunks)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
