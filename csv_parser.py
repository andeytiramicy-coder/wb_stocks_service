import csv
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ParseResult:
    stocks: dict[str, int]
    errors: list[dict[str, str]]
    is_empty: bool


def parse_stocks_csv(filepath: str | Path) -> ParseResult:
    path = Path(filepath)
    if not path.exists() or not path.is_file():
        return ParseResult(stocks={}, errors=[], is_empty=True)

    raw_text = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    if not raw_text:
        return ParseResult(stocks={}, errors=[], is_empty=True)

    stocks: dict[str, int] = {}
    errors: list[dict[str, str]] = []
    data_rows = 0

    reader = csv.reader(raw_text.splitlines(), delimiter=";")
    for line_num, row in enumerate(reader, start=1):
        if not row or all(not cell.strip() for cell in row):
            continue

        barcode = row[0].strip()
        if line_num == 1 and barcode.lower() in {"баркод", "barcode"}:
            continue

        data_rows += 1
        if not barcode:
            errors.append({"barcode": "", "reason": f"Строка {line_num}: пустой баркод"})
            continue

        raw_val = row[1].strip() if len(row) > 1 else ""
        if not raw_val:
            errors.append({"barcode": barcode, "reason": f"Строка {line_num}: пустой остаток"})
            continue

        normalized = raw_val.replace(",", ".")
        try:
            num = float(normalized)
            if math.isnan(num) or math.isinf(num):
                raise ValueError("Некорректное число")
        except ValueError:
            errors.append({"barcode": barcode, "reason": f"Строка {line_num}: некорректное значение '{raw_val}'"})
            continue

        amount = 0 if num < 0 else math.floor(num)
        stocks[barcode] = int(amount)

    return ParseResult(stocks=stocks, errors=errors, is_empty=(data_rows == 0))
