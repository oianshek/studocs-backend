"""Shared look of every Excel export: safe cells, styled header, fitted columns, file names."""
import re
from datetime import date, datetime
from typing import Any, Iterable
from urllib.parse import quote

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

_HEADER_FILL = PatternFill("solid", fgColor="5536D6")
_HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
_STRIPE_FILL = PatternFill("solid", fgColor="F5F6F8")
_SIDE = Side(style="thin", color="D5D8E0")
_BORDER = Border(left=_SIDE, right=_SIDE, top=_SIDE, bottom=_SIDE)
_DATE_FORMAT = "DD.MM.YYYY"
_MIN_WIDTH, _MAX_WIDTH = 8, 60


def append_row(ws: Worksheet, values: Iterable[Any]) -> None:
    """Append a row keeping every string a string.

    openpyxl treats text starting with "=" as a formula; names and other imported
    values must never be executed when the file is opened.
    """
    ws.append(list(values))
    for cell in ws[ws.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"


def _text_length(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, (date, datetime)):
        return len(_DATE_FORMAT)
    return max(len(line) for line in str(value).split("\n"))


def style_table(ws: Worksheet) -> None:
    """Style a sheet whose first row is the header. Call after all rows are added."""
    for row_index, row in enumerate(ws.iter_rows(), start=1):
        for cell in row:
            cell.border = _BORDER
            if row_index == 1:
                cell.fill = _HEADER_FILL
                cell.font = _HEADER_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                continue
            cell.alignment = Alignment(vertical="center")
            if row_index % 2 == 1:
                cell.fill = _STRIPE_FILL
            if isinstance(cell.value, (date, datetime)):
                cell.number_format = _DATE_FORMAT
                cell.alignment = Alignment(horizontal="center", vertical="center")

    for column_index, column in enumerate(ws.iter_cols(), start=1):
        longest = max(_text_length(cell.value) for cell in column)
        # room for bold header text and the filter arrow
        header = _text_length(column[0].value) + 3
        width = min(max(longest + 3, header + 2, _MIN_WIDTH), _MAX_WIDTH)
        ws.column_dimensions[get_column_letter(column_index)].width = width

    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    # printing: landscape, all columns on one page width, header on every page
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = "1:1"


def export_filename(*parts: str, extension: str) -> str:
    """"StudDocs - <parts> - <today>.<extension>" without characters file systems reject."""
    cleaned = [re.sub(r'[\\/:*?"<>|\r\n]+', " ", p).strip() for p in parts if p]
    name = " - ".join(["StudDocs", *cleaned, date.today().strftime("%d.%m.%Y")])
    return f"{name[:150]}.{extension}"


def attachment_headers(filename: str) -> dict[str, str]:
    """Content-Disposition with a UTF-8 name (RFC 5987) and an ASCII fallback."""
    extension = filename.rsplit(".", 1)[-1]
    return {
        "Content-Disposition": (
            f'attachment; filename="studdocs-export.{extension}"; '
            f"filename*=UTF-8''{quote(filename)}"
        )
    }
