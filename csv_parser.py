import csv
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ParseResult:
    stocks_by_warehouse: dict[str, dict[str, int]]
    errors: list[dict[str, str]]
    is_empty: bool


def parse_stocks_csv(filepath: str | Path, default_warehouse: str = "Основной") -> ParseResult:
    path = Path(filepath)
    if not path.exists() or not path.is_file():
        return ParseResult(stocks_by_warehouse={}, errors=[], is_empty=True)

    raw_text = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    if not raw_text:
        return ParseResult(stocks_by_warehouse={}, errors=[], is_empty=True)

    stocks_by_warehouse: dict[str, dict[str, int]] = {}
    errors: list[dict[str, str]] = []
    data_rows = 0
    has_warehouse_col = False

    reader = csv.reader(raw_text.splitlines(), delimiter=";")
    for line_num, row in enumerate(reader, start=1):
        if not row or all(not cell.strip() for cell in row):
            continue

        first_cell = row[0].strip()
        if line_num == 1 and first_cell.lower() in {"баркод", "barcode"}:
            if len(row) >= 3 and row[1].strip().lower() in {"склад", "warehouse"}:
                has_warehouse_col = True
            continue

        data_rows += 1
        barcode = first_cell
        if not barcode:
            errors.append({"barcode": "", "reason": f"Строка {line_num}: пустой баркод"})
            continue

        if has_warehouse_col or len(row) >= 3:
            warehouse_name = row[1].strip() if len(row) > 1 else ""
            raw_val = row[2].strip() if len(row) > 2 else ""
            if not warehouse_name:
                warehouse_name = default_warehouse
        else:
            warehouse_name = default_warehouse
            raw_val = row[1].strip() if len(row) > 1 else ""

        if not raw_val:
            errors.append({"barcode": barcode, "reason": f"Строка {line_num} ({warehouse_name}): пустой остаток"})
            continue

        normalized = raw_val.replace(",", ".")
        try:
            num = float(normalized)
            if math.isnan(num) or math.isinf(num):
                raise ValueError("Некорректное число")
        except ValueError:
            errors.append(
                {"barcode": barcode, "reason": f"Строка {line_num} ({warehouse_name}): некорректное значение '{raw_val}'"}
            )
            continue

        amount = 0 if num < 0 else math.floor(num)
        stocks_by_warehouse.setdefault(warehouse_name, {})[barcode] = int(amount)

    return ParseResult(
        stocks_by_warehouse=stocks_by_warehouse,
        errors=errors,
        is_empty=(data_rows == 0),
    )
