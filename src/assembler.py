"""Разбор программы УВМ варианта 2."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Operation:
    """Код A, имя операнда и ширина поля B в битах."""

    opcode: int
    field: str | None
    bits: int


OPERATIONS = {
    "load": Operation(2, "value", 24),
    "read": Operation(3, None, 0),
    "write": Operation(5, "address", 22),
    "sqrt": Operation(0, "offset", 7),
}
MIN_OPERAND = 0
OPCODE_BITS = 3
BITS_PER_BYTE = 8
WIDTHS = {
    op.opcode: (OPCODE_BITS + op.bits + BITS_PER_BYTE - 1) // BITS_PER_BYTE
    for op in OPERATIONS.values()
}


@dataclass(frozen=True)
class Instruction:
    """Промежуточное представление одной команды."""

    opcode: int
    operand: int | None = None

    def encode(self) -> bytes:
        """Упаковать A и B от младших битов к старшим."""
        word = self.opcode | ((self.operand or 0) << OPCODE_BITS)
        return word.to_bytes(WIDTHS[self.opcode], byteorder="little")


def unique_object(pairs: list) -> dict:
    """Отклонить повторяющиеся ключи JSON до создания словаря."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Повтор поля {key!r}")
        result[key] = value
    return result


def translate(item: object) -> Instruction:
    """Проверить поля и перевести одну команду в числовую форму."""
    if not isinstance(item, dict):
        raise ValueError("Ожидался объект JSON")
    name = item.get("op")
    if not isinstance(name, str) or name not in OPERATIONS:
        raise ValueError(f"Неизвестная операция {name!r}")
    operation = OPERATIONS[name]
    fields = {"op"}
    if operation.field:
        fields.add(operation.field)
    if set(item) != fields:
        raise ValueError("Требуются только поля " + ", ".join(sorted(fields)))
    if operation.field is None:
        return Instruction(operation.opcode)
    value = item[operation.field]
    maximum = (1 << operation.bits) - 1
    if type(value) is not int or not MIN_OPERAND <= value <= maximum:
        raise ValueError(
            f"{operation.field} должно быть целым от 0 до {maximum}"
        )
    return Instruction(operation.opcode, value)


def read_program(path: Path) -> list[Instruction]:
    """Прочитать файл UTF-8 и указать номер ошибочной команды."""
    data = json.loads(path.read_text(encoding="utf-8"),
                      object_pairs_hook=unique_object)
    if not isinstance(data, list):
        raise ValueError("Программа должна быть массивом JSON")
    program = []
    for index, item in enumerate(data, start=1):
        try:
            program.append(translate(item))
        except ValueError as error:
            raise ValueError(f"Команда {index}: {error}") from error
    return program
