
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QMessageBox,
    QHBoxLayout,
)
from PyQt6.QtCore import Qt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from PyQt6.QtWidgets import QFileDialog
from desktop.services.api_client import (get_aging_report, get_manager_report, get_expected_receipts_report)


class Reports(QWidget):
    def __init__(self):
        super().__init__()

        self.init_ui()
        self.load_aging_report()
        self.load_manager_report()
        self.load_expected_receipts_report()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        title = QLabel("Отчёты")
        title.setStyleSheet(
            "font-size: 26px; font-weight: bold; padding: 10px;"
        )
        main_layout.addWidget(title)

        report_title = QLabel("Анализ задолженности по срокам просрочки")
        report_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; padding-top: 10px;"
        )
        main_layout.addWidget(report_title)

        self.total_debt_label = QLabel("Общая задолженность: Загрузка...")
        self.total_debt_label.setStyleSheet("font-size: 16px;")
        main_layout.addWidget(self.total_debt_label)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Категория",
            "Количество счетов",
            "Сумма задолженности",
            "Доля, %"
        ])

        self.table.horizontalHeader().setStretchLastSection(True)
        main_layout.addWidget(self.table)

        manager_title = QLabel("Отчёт по менеджерам")
        manager_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; padding-top: 15px;"
        )
        main_layout.addWidget(manager_title)

        self.manager_table = QTableWidget()
        self.manager_table.setColumnCount(4)
        self.manager_table.setHorizontalHeaderLabels([
            "Менеджер",
            "Количество контрагентов",
            "Общая задолженность",
            "Просроченная задолженность"
        ])

        self.manager_table.horizontalHeader().setStretchLastSection(True)
        main_layout.addWidget(self.manager_table)
        expected_title = QLabel(
            "Прогноз ожидаемых поступлений на 30 дней"
        )
        expected_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; padding-top: 15px;"
        )
        main_layout.addWidget(expected_title)

        self.expected_total_label = QLabel(
            "Ожидаемые поступления: Загрузка..."
        )
        self.expected_total_label.setStyleSheet("font-size: 16px;")
        main_layout.addWidget(self.expected_total_label)

        self.expected_table = QTableWidget()
        self.expected_table.setColumnCount(6)
        self.expected_table.setHorizontalHeaderLabels([
            "ID",
            "Контрагент",
            "Счёт",
            "Остаток",
            "Вероятность оплаты, %",
            "Ожидаемое поступление"
        ])

        self.expected_table.horizontalHeader().setStretchLastSection(True)
        main_layout.addWidget(self.expected_table)

        main_layout.addStretch()

        buttons_layout = QHBoxLayout()

        refresh_button = QPushButton("Обновить отчёты")
        refresh_button.clicked.connect(self.refresh_reports)
        buttons_layout.addWidget(refresh_button)

        export_button = QPushButton("Экспорт в Excel")
        export_button.clicked.connect(self.export_to_excel)
        buttons_layout.addWidget(export_button)

        main_layout.addLayout(buttons_layout)

    @staticmethod
    def format_money(value):
        return (
            f"{float(value):,.2f}"
            .replace(",", " ")
            .replace(".", ",")
            + " ₽"
        )
    def refresh_reports(self):
        self.load_aging_report()
        self.load_manager_report()
        self.load_expected_receipts_report()

    def load_aging_report(self):
        try:
            data = get_aging_report()
            self.report_data = data

            self.total_debt_label.setText(
                f"Общая задолженность: "
                f"{self.format_money(data['total_debt'])}"
            )

            categories = data["categories"]

            self.table.setRowCount(len(categories))

            for row, (category, values) in enumerate(categories.items()):
                self.table.setItem(
                    row, 0, QTableWidgetItem(category)
                )

                self.table.setItem(
                    row, 1,
                    QTableWidgetItem(str(values["invoice_count"]))
                )

                self.table.setItem(
                    row, 2,
                    QTableWidgetItem(
                        self.format_money(values["amount"])
                    )
                )

                self.table.setItem(
                    row, 3,
                    QTableWidgetItem(
                        f"{values['share_percent']:.2f}"
                    )
                )

            self.table.resizeColumnsToContents()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка загрузки отчёта",
                str(error)
            )

    def load_manager_report(self):
        try:
            data = get_manager_report()
            self.manager_report_data = data
            managers = data["managers"]

            self.manager_table.setRowCount(len(managers))

            for row, manager in enumerate(managers):
                self.manager_table.setItem(
                    row, 0,
                    QTableWidgetItem(manager["manager_name"])
                )

                self.manager_table.setItem(
                    row, 1,
                    QTableWidgetItem(
                        str(manager["counterparty_count"])
                    )
                )

                self.manager_table.setItem(
                    row, 2,
                    QTableWidgetItem(
                        self.format_money(manager["total_debt"])
                    )
                )

                self.manager_table.setItem(
                    row, 3,
                    QTableWidgetItem(
                        self.format_money(manager["overdue_debt"])
                    )
                )

            self.manager_table.resizeColumnsToContents()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка загрузки отчёта по менеджерам",
                str(error)
            )

    def load_expected_receipts_report(self):
        try:
            data = get_expected_receipts_report()
            self.expected_report_data = data

            self.expected_total_label.setText(
                f"Ожидаемые поступления: "
                f"{self.format_money(data['total_expected_receipts'])}"
            )

            invoices = data["invoices"]
            self.expected_table.setRowCount(len(invoices))

            for row, invoice in enumerate(invoices):
                self.expected_table.setItem(
                    row, 0,
                    QTableWidgetItem(str(invoice["counterparty_id"]))
                )

                self.expected_table.setItem(
                    row, 1,
                    QTableWidgetItem(invoice["counterparty_name"])
                )

                self.expected_table.setItem(
                    row, 2,
                    QTableWidgetItem(invoice["invoice_number"])
                )

                self.expected_table.setItem(
                    row, 3,
                    QTableWidgetItem(
                        self.format_money(invoice["balance"])
                    )
                )

                probability = invoice["payment_probability"]

                self.expected_table.setItem(
                    row, 4,
                    QTableWidgetItem(
                        f"{probability:.2f}"
                        if probability is not None
                        else "Недостаточно данных"
                    )
                )

                expected_amount = invoice["expected_amount"]

                self.expected_table.setItem(
                    row, 5,
                    QTableWidgetItem(
                        self.format_money(expected_amount)
                        if expected_amount is not None
                        else "—"
                    )
                )

            self.expected_table.resizeColumnsToContents()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка загрузки прогноза",
                str(error)
            )

    def export_to_excel(self):
        if not all(hasattr(self, attr) for attr in (
            "report_data",
            "manager_report_data",
            "expected_report_data"
        )):
            QMessageBox.warning(
                self,
                "Нет данных",
                "Сначала загрузите все три отчёта."
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчёты",
            "Отчёты_дебиторская_задолженность.xlsx",
            "Excel Files (*.xlsx)"
        )

        if not file_path:
            return
        try:
            workbook = Workbook()

            def style_headers(sheet, row, headers):
                for column, header in enumerate(headers, start=1):
                    cell = sheet.cell(row=row, column=column)
                    cell.value = header
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="4472C4"
                    )
                    cell.alignment = Alignment(horizontal="center")

            ## 1. Лист Aging Analysis
            data = self.report_data
            sheet = workbook.active
            sheet.title = "Aging Analysis"

            sheet.merge_cells("A1:D1")
            sheet["A1"] = "Анализ дебиторской задолженности"
            sheet["A1"].font = Font(bold=True, size=14)
            sheet["A1"].alignment = Alignment(horizontal="center")

            sheet["A3"] = "Дата расчёта"
            sheet["B3"] = str(data["calculation_date"])

            sheet["A4"] = "Общая задолженность"
            sheet["B4"] = float(data["total_debt"])
            sheet["B4"].number_format = '#,##0.00'

            aging_headers = [
                "Категория",
                "Количество счетов",
                "Сумма задолженности",
                "Доля, %"
            ]

            style_headers(sheet, 6, aging_headers)

            for row, (category, values) in enumerate(
                data["categories"].items(),
                start=7
            ):
                sheet.cell(row=row, column=1, value=category)
                sheet.cell(row=row, column=2, value=values["invoice_count"])
                sheet.cell(row=row, column=3, value=float(values["amount"]))
                sheet.cell(row=row, column=4, value=values["share_percent"])

                sheet.cell(row=row, column=3).number_format = '#,##0.00'
                sheet.cell(row=row, column=4).number_format = '0.00'

            for column, width in {
                "A": 25, "B": 22, "C": 25, "D": 15
            }.items():
                sheet.column_dimensions[column].width = width

            ## 2. Лист отчёта по менеджерам
            manager_data = self.manager_report_data
            manager_sheet = workbook.create_sheet("Отчёт по менеджерам")

            manager_sheet.merge_cells("A1:D1")
            manager_sheet["A1"] = "Отчёт по менеджерам"
            manager_sheet["A1"].font = Font(bold=True, size=14)
            manager_sheet["A1"].alignment = Alignment(horizontal="center")

            manager_sheet["A3"] = "Дата расчёта"
            manager_sheet["B3"] = str(manager_data["calculation_date"])

            manager_headers = [
                "Менеджер",
                "Количество контрагентов",
                "Общая задолженность",
                "Просроченная задолженность"
            ]

            style_headers(manager_sheet, 5, manager_headers)

            for row, manager in enumerate(
                manager_data["managers"],
                start=6
            ):
                manager_sheet.cell(row=row, column=1, value=manager["manager_name"])
                manager_sheet.cell(row=row, column=2, value=manager["counterparty_count"])
                manager_sheet.cell(row=row, column=3, value=float(manager["total_debt"]))
                manager_sheet.cell(row=row, column=4, value=float(manager["overdue_debt"]))

                manager_sheet.cell(row=row, column=3).number_format = '#,##0.00'
                manager_sheet.cell(row=row, column=4).number_format = '#,##0.00'

            for column, width in {
                "A": 25, "B": 25, "C": 25, "D": 30
            }.items():
                manager_sheet.column_dimensions[column].width = width

            ## 3. Лист ожидаемых поступлений
            expected_data = self.expected_report_data
            expected_sheet = workbook.create_sheet("Ожидаемые поступления")

            expected_sheet.merge_cells("A1:F1")
            expected_sheet["A1"] = "Прогноз ожидаемых поступлений"
            expected_sheet["A1"].font = Font(bold=True, size=14)
            expected_sheet["A1"].alignment = Alignment(horizontal="center")

            expected_sheet["A3"] = "Дата расчёта"
            expected_sheet["B3"] = str(expected_data["calculation_date"])

            expected_sheet["A4"] = "Конец прогнозного периода"
            expected_sheet["B4"] = str(expected_data["period_end"])

            expected_sheet["A5"] = "Ожидаемые поступления"
            expected_sheet["B5"] = float(expected_data["total_expected_receipts"])
            expected_sheet["B5"].number_format = '#,##0.00'

            expected_headers = [
                "ID",
                "Контрагент",
                "Счёт",
                "Остаток",
                "Вероятность оплаты, %",
                "Ожидаемое поступление"
            ]

            style_headers(expected_sheet, 7, expected_headers)

            for row, invoice in enumerate(
                expected_data["invoices"],
                start=8
            ):
                expected_sheet.cell(row=row, column=1, value=invoice["counterparty_id"])
                expected_sheet.cell(row=row, column=2, value=invoice["counterparty_name"])
                expected_sheet.cell(row=row, column=3, value=invoice["invoice_number"])
                expected_sheet.cell(row=row, column=4, value=float(invoice["balance"]))

                probability = invoice["payment_probability"]
                expected_amount = invoice["expected_amount"]

                expected_sheet.cell(
                    row=row,
                    column=5,
                    value=float(probability) if probability is not None
                    else "Недостаточно данных"
                )

                expected_sheet.cell(
                    row=row,
                    column=6,
                    value=float(expected_amount) if expected_amount is not None
                    else None
                )

                expected_sheet.cell(row=row, column=4).number_format = '#,##0.00'

                if probability is not None:
                    expected_sheet.cell(row=row, column=5).number_format = '0.00'

                expected_sheet.cell(row=row, column=6).number_format = '#,##0.00'

            for column, width in {
                "A": 12,
                "B": 35,
                "C": 25,
                "D": 20,
                "E": 25,
                "F": 28
            }.items():
                expected_sheet.column_dimensions[column].width = width

            workbook.save(file_path)

            QMessageBox.information(
                self,
                "Экспорт завершён",
                "Все три отчёта успешно сохранены в Excel."
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка экспорта",
                str(error)
            )