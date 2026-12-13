
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


def export_counterparty_report(data: dict, file_path: str):

    ## Формирование индивидуального Excel-отчёта по контрагенту.

    wb = Workbook()

    ## Общие стили
    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )
    header_font = Font(
        bold=True,
        color="FFFFFF",
        size=11
    )
    title_font = Font(
        bold=True,
        size=16,
        color="1F1F1F"
    )
    bold_font = Font(bold=True)
    thin_border = Border(
        bottom=Side(style="thin", color="D9E2F3")
    )

    ## Вспомогательные функции
    def prepare_sheet(ws, title, headers):
        ws.append([title])
        ws["A1"].font = title_font
        ws.append(headers)

        for cell in ws[2]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True
            )

        ws.freeze_panes = "A3"

    def finish_sheet(ws):
        for column_cells in ws.columns:
            max_length = 0
            column_letter = get_column_letter(
                column_cells[0].column
            )

            for cell in column_cells:
                if cell.value is not None:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )

            ws.column_dimensions[column_letter].width = min(
                max_length + 3,
                35
            )

        for row in ws.iter_rows(min_row=3):
            for cell in row:
                cell.border = thin_border
                cell.alignment = Alignment(
                    vertical="center"
                )

    def add_table(ws, table_name, last_column):
        if ws.max_row < 3:
            return

        table = Table(
            displayName=table_name,
            ref=f"A2:{get_column_letter(last_column)}{ws.max_row}"
        )

        style = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )

        table.tableStyleInfo = style
        ws.add_table(table)

    def format_money(ws, columns):
        for column in columns:
            for row in range(3, ws.max_row + 1):
                ws.cell(row, column).number_format = '#,##0.00 "руб."'

    ## 1. Сводка
    ws = wb.active
    ws.title = "Сводка"

    ws["A1"] = "ИНДИВИДУАЛЬНЫЙ ОТЧЁТ ПО КОНТРАГЕНТУ"
    ws["A1"].font = title_font

    counterparty_fields = [
        ("Наименование", data.get("name")),
        ("ИНН", data.get("inn")),
        ("КПП", data.get("kpp")),
        ("Отрасль", data.get("industry")),
        ("Адрес", data.get("address")),
        ("Контактное лицо", data.get("contact_person")),
        ("Телефон", data.get("phone")),
        ("Email", data.get("email")),
        ("Дата формирования", date.today().isoformat()),
        ("Общая задолженность", data.get("total_debt", 0)),
        ("Просроченная задолженность", data.get("overdue_debt", 0)),
        ("Количество договоров", len(data.get("contracts", []))),
        ("Количество счетов", len(data.get("invoices", []))),
        ("Количество платежей", len(data.get("payments", [])))
    ]

    for row_index, (label, value) in enumerate(
        counterparty_fields,
        start=3
    ):
        ws.cell(row_index, 1, label).font = bold_font
        ws.cell(row_index, 2, value)

    for row_index in (12, 13):
        ws.cell(row_index, 2).number_format = '#,##0.00 "руб."'

    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 45

    ## 2. Договоры
    ws = wb.create_sheet("Договоры")
    prepare_sheet(
        ws,
        "ДОГОВОРЫ КОНТРАГЕНТА",
        ["Номер договора", "Дата", "Сумма", "Менеджер"]
    )

    for contract in data.get("contracts", []):
        ws.append([
            contract.get("number"),
            str(contract.get("date")),
            contract.get("amount", 0),
            contract.get("manager_name") or "—"
        ])

    format_money(ws, [3])
    finish_sheet(ws)
    add_table(ws, "ContractsTable", 4)

    ## 3. Счета
    ws = wb.create_sheet("Счета")
    prepare_sheet(
        ws,
        "СЧЕТА КОНТРАГЕНТА",
        [
            "Номер счёта",
            "Договор",
            "Дата выставления",
            "Срок оплаты",
            "Сумма",
            "Оплачено",
            "Остаток",
            "Статус",
            "Дней просрочки",
            "Вероятность неоплаты, %",
            "Уровень риска"
        ]
    )

    for invoice in data.get("invoices", []):
        ws.append([
            invoice.get("number"),
            invoice.get("contract_number"),
            str(invoice.get("issue_date")),
            str(invoice.get("due_date")),
            invoice.get("amount", 0),
            invoice.get("paid_amount", 0),
            invoice.get("balance", 0),
            invoice.get("status"),
            invoice.get("overdue_days", 0),
            invoice.get("forecast_probability"),
            invoice.get("forecast_risk_level", "Недостаточно данных")
        ])

    format_money(ws, [5, 6, 7])
    finish_sheet(ws)
    add_table(ws, "InvoicesTable", 11)

    ## 4. Платежи
    ws = wb.create_sheet("Платежи")
    prepare_sheet(
        ws,
        "ИСТОРИЯ ПЛАТЕЖЕЙ",
        ["Номер счёта", "Дата платежа", "Сумма"]
    )

    for payment in data.get("payments", []):
        ws.append([
            payment.get("invoice_number"),
            str(payment.get("payment_date")),
            payment.get("amount", 0)
        ])

    format_money(ws, [3])
    for row in range(3, ws.max_row + 1):
        ws.cell(row, 10).number_format = '0.00"%"'
    finish_sheet(ws)
    add_table(ws, "PaymentsTable", 3)

    ## 5. Просрочка
    ws = wb.create_sheet("Просрочка")
    prepare_sheet(
        ws,
        "ПРОСРОЧЕННАЯ ЗАДОЛЖЕННОСТЬ",
        [
            "Номер счёта",
            "Срок оплаты",
            "Сумма счёта",
            "Остаток",
            "Сумма просрочки",
            "Дней просрочки"
        ]
    )

    for invoice in data.get("invoices", []):
        overdue_amount = invoice.get("overdue_amount", 0)

        if overdue_amount > 0:
            ws.append([
                invoice.get("number"),
                str(invoice.get("due_date")),
                invoice.get("amount", 0),
                invoice.get("balance", 0),
                overdue_amount,
                invoice.get("overdue_days", 0)
            ])

    format_money(ws, [3, 4, 5])
    finish_sheet(ws)
    add_table(ws, "OverdueTable", 6)

    ## 6. История задолженности
    ws = wb.create_sheet("История задолженности")
    prepare_sheet(
        ws,
        "ДИНАМИКА ЗАДОЛЖЕННОСТИ",
        [
            "Дата",
            "Общая задолженность",
            "Просроченная задолженность"
        ]
    )

    for snapshot in data.get("debt_history", []):
        ws.append([
            str(snapshot.get("date")),
            snapshot.get("total_debt", 0),
            snapshot.get("overdue_debt", 0)
        ])

    format_money(ws, [2, 3])
    finish_sheet(ws)
    add_table(ws, "DebtHistoryTable", 3)

    ## Сохранение файла
    output_path = Path(file_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    wb.save(output_path)

    return str(output_path)
