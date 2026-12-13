from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QScrollArea,
    QVBoxLayout,
    QLabel,
    QFormLayout,
    QGroupBox,
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QDoubleSpinBox,
    QDateEdit,
    QPushButton,
    QMessageBox,
    QDialog,
    QTextEdit,
    QFileDialog,
    QLineEdit,
    QVBoxLayout
)
from desktop.services.excel_report import export_counterparty_report
from PyQt6.QtCore import QDate, pyqtSignal
from desktop.views.add_invoice import AddInvoiceDialog
from desktop.services.api_client import (
    get_counterparty_details,
    create_payment,
    get_counterparty_scoring,
    update_counterparty
)
from desktop.views.add_contract import AddContractDialog
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

class EditContactsDialog(QDialog):
    def __init__(self, counterparty_data, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Редактирование контактов")
        self.setMinimumWidth(350)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.contact_person_input = QLineEdit(
            counterparty_data.get("contact_person") or ""
        )
        self.phone_input = QLineEdit(
            counterparty_data.get("phone") or ""
        )
        self.email_input = QLineEdit(
            counterparty_data.get("email") or ""
        )

        form.addRow("Контактное лицо:", self.contact_person_input)
        form.addRow("Телефон:", self.phone_input)
        form.addRow("Email:", self.email_input)

        layout.addLayout(form)

        buttons_layout = QVBoxLayout()

        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Отмена")

        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.cancel_button)

        layout.addLayout(buttons_layout)

    def get_data(self):
        return {
            "contact_person": self.contact_person_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "email": self.email_input.text().strip()
        }

class CounterpartyDetailWindow(QMainWindow):
    payment_registered = pyqtSignal()
    invoice_registered = pyqtSignal()
    def __init__(self, counterparty_id: int):
        super().__init__()
        self.counterparty_id = counterparty_id

        self.setWindowTitle("Карточка контрагента")
        self.setMinimumSize(1000, 700)

        ## Получение данных контрагента
        try:
            self.data = get_counterparty_details(counterparty_id)
        except RuntimeError as error:
            self.data = None
            print(error)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        self.setCentralWidget(scroll_area)

        central_widget = QWidget()
        scroll_area.setWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        if self.data is None:
            layout.addWidget(
                QLabel("Не удалось загрузить данные контрагента")
            )
            return

        # Наименование контрагента
        title = QLabel(self.data["name"])
        title.setStyleSheet(
            "font-size: 24px; font-weight: bold;"
        )

        layout.addWidget(title)
        ## Кнопка экспорта отчёта
        self.export_button = QPushButton("Экспорт отчёта в Excel")
        self.export_button.clicked.connect(self.export_to_excel)

        layout.addWidget(self.export_button)

        ## Реквизиты контрагента
        info_group = QGroupBox("Общая информация")
        info_layout = QFormLayout(info_group)

        info_layout.addRow("ИНН:", QLabel(self.data["inn"]))
        info_layout.addRow("КПП:", QLabel(self.data["kpp"] or "—"))
        info_layout.addRow("Отрасль:", QLabel(self.data["industry"] or "—"))
        info_layout.addRow("Адрес:", QLabel(self.data["address"] or "—"))

        self.contact_person_label = QLabel(
            self.data["contact_person"] or "—"
        )
        self.phone_label = QLabel(
            self.data["phone"] or "—"
        )
        self.email_label = QLabel(
            self.data["email"] or "—"
        )

        info_layout.addRow("Контактное лицо:", self.contact_person_label)
        info_layout.addRow("Телефон:", self.phone_label)
        info_layout.addRow("Email:", self.email_label)

        self.edit_contacts_button = QPushButton("Редактировать контакты")
        self.edit_contacts_button.clicked.connect(self.edit_contacts)

        info_layout.addRow(self.edit_contacts_button)

        layout.addWidget(info_group)    
        ## Финансовые показатели
        finance_group = QGroupBox("Финансовые показатели")
        finance_layout = QFormLayout(finance_group)

        self.total_debt_label = QLabel(
            f'{self.data["total_debt"]:,.2f} руб.'
        )

        self.overdue_debt_label = QLabel(
            f'{self.data["overdue_debt"]:,.2f} руб.'
        )

        self.contracts_count_label = QLabel(
            str(len(self.data["contracts"]))
        )

        self.invoices_count_label = QLabel(
            str(len(self.data["invoices"]))
        )

        finance_layout.addRow(
            "Общая задолженность:",
            self.total_debt_label
        )

        finance_layout.addRow(
            "Просроченная задолженность:",
            self.overdue_debt_label
        )

        finance_layout.addRow(
            "Количество договоров:",
            self.contracts_count_label
        )

        finance_layout.addRow(
            "Количество счетов:",
            self.invoices_count_label
        )

        layout.addWidget(finance_group)

        ## Оценка риска контрагента
        scoring_group = QGroupBox("Оценка риска")
        scoring_layout = QFormLayout(scoring_group)

        self.risk_score_label = QLabel("Загрузка...")
        self.risk_level_label = QLabel("Загрузка...")
        self.paid_invoice_count_label = QLabel("—")
        self.overdue_invoice_count_label = QLabel("—")
        self.overdue_share_label = QLabel("—")
        self.max_overdue_days_label = QLabel("—")
        self.history_score_label = QLabel("—")
        self.industry_score_label = QLabel("—")
        self.debt_score_label = QLabel("—")
        self.overdue_score_label = QLabel("—")
        self.scoring_debt_label = QLabel("—")

        scoring_layout.addRow("Итоговый балл:", self.risk_score_label)
        scoring_layout.addRow("Уровень риска:", self.risk_level_label)
        scoring_layout.addRow("Полностью оплачено счетов:", self.paid_invoice_count_label)
        scoring_layout.addRow("Оплачено с просрочкой:", self.overdue_invoice_count_label)
        scoring_layout.addRow("Доля просрочек:", self.overdue_share_label)
        scoring_layout.addRow("Максимальная просрочка:", self.max_overdue_days_label)
        scoring_layout.addRow("Оценка истории оплат (35%):", self.history_score_label)
        scoring_layout.addRow("Оценка отрасли (15%):", self.industry_score_label)
        scoring_layout.addRow("Оценка задолженности (20%):", self.debt_score_label)
        scoring_layout.addRow("Оценка дней просрочки (30%):", self.overdue_score_label)
        scoring_layout.addRow("Текущая задолженность:", self.scoring_debt_label)

        layout.addWidget(scoring_group)

        self.refresh_scoring()

        ## Таблица договоров
        contracts_group = QGroupBox("Договоры")

        contracts_layout = QVBoxLayout(contracts_group)

        self.contracts_table = QTableWidget()
        self.contracts_table.setMinimumHeight(100)
        self.contracts_table.setColumnCount(4)

        self.contracts_table.setHorizontalHeaderLabels([
            "Номер договора",
            "Дата",
            "Сумма",
            "Менеджер"
        ])

        contracts = self.data["contracts"]

        self.contracts_table.setRowCount(len(contracts))

        for row, contract in enumerate(contracts):
            values = [
                contract["number"],
                contract["date"],
                f'{contract["amount"]:,.2f}',
                contract["manager_name"] or "—"
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                self.contracts_table.setItem(row, column, item)

        self.contracts_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.contracts_table.resizeColumnsToContents()

        contracts_layout.addWidget(self.contracts_table)
        layout.addWidget(contracts_group)
        self.add_contract_button = QPushButton("Добавить договор")
        self.add_contract_button.clicked.connect(self.add_contract)

        contracts_layout.addWidget(self.add_contract_button)

        ## Таблица счетов
        invoices_group = QGroupBox("Счета")

        invoices_layout = QVBoxLayout(invoices_group)

        self.invoices_table = QTableWidget()
        self.invoices_table.setMinimumHeight(100)
        self.invoices_table.setColumnCount(10)

        self.invoices_table.setHorizontalHeaderLabels([
            "Номер счёта",
            "Договор",
            "Дата выставления",
            "Срок оплаты",
            "Сумма",
            "Оплачено",
            "Остаток",
            "Статус",
            "Дни просрочки",
            "Прогноз неоплаты"
        ])

        invoices = self.data["invoices"]

        self.invoices_table.setRowCount(len(invoices))

        for row, invoice in enumerate(invoices):
            values = [
                invoice["number"],
                invoice["contract_number"],
                invoice["issue_date"],
                invoice["due_date"],
                f'{invoice["amount"]:,.2f}',
                f'{invoice["paid_amount"]:,.2f}',
                f'{invoice["balance"]:,.2f}',
                invoice["status"],
                invoice["overdue_days"],
                (
                    ""
                    if float(invoice["balance"]) <= 0
                    else (
                        f'{invoice["forecast_probability"]:.1f}% '
                        f'({invoice["forecast_risk_level"]})'
                        if invoice["forecast_probability"] is not None
                        else "Недостаточно данных"
                    )
                )
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                self.invoices_table.setItem(row, column, item)

        self.invoices_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.invoices_table.resizeColumnsToContents()

        invoices_layout.addWidget(self.invoices_table)

        self.add_invoice_button = QPushButton("Добавить счёт")
        self.add_invoice_button.clicked.connect(self.add_invoice)

        invoices_layout.addWidget(self.add_invoice_button)

        layout.addWidget(invoices_group)
        ## Таблица платежей
        payments_group = QGroupBox("История платежей")

        payments_layout = QVBoxLayout(payments_group)

        self.payments_table = QTableWidget()
        self.payments_table.setMinimumHeight(100)
        self.payments_table.setColumnCount(3)

        self.payments_table.setHorizontalHeaderLabels([
            "Номер счёта",
            "Дата платежа",
            "Сумма платежа"
        ])

        payments = self.data["payments"]

        self.payments_table.setRowCount(len(payments))

        for row, payment in enumerate(payments):
            values = [
                payment["invoice_number"],
                payment["payment_date"],
                f'{payment["amount"]:,.2f}'
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                self.payments_table.setItem(row, column, item)

        self.payments_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.payments_table.resizeColumnsToContents()

        payments_layout.addWidget(self.payments_table)
        layout.addWidget(payments_group)
        ## График динамики задолженности
        chart_group = QGroupBox("Динамика задолженности")

        chart_layout = QVBoxLayout(chart_group)

        self.figure = Figure(figsize=(10, 5))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(400)

        ## Получение области построения графика
        ax = self.figure.add_subplot(111)

        ## Получение истории задолженности
        debt_history = self.data["debt_history"]

        if debt_history:
            dates = [
                item["date"]
                for item in debt_history
            ]

            total_debt = [
                float(item["total_debt"])
                for item in debt_history
            ]

            overdue_debt = [
                float(item["overdue_debt"])
                for item in debt_history
            ]

            ## Линия общей задолженности
            ax.plot(
                dates,
                total_debt,
                marker="o",
                label="Общая задолженность"
            )

            ## Линия просроченной задолженности
            ax.plot(
                dates,
                overdue_debt,
                marker="o",
                label="Просроченная задолженность"
            )

            ax.set_xlabel("Дата")
            ax.set_ylabel("Сумма, руб.")
            ax.set_title("Изменение задолженности")
            ax.legend()
            ax.grid(True)

            self.figure.autofmt_xdate()

        else:
            ax.text(
                0.5,
                0.5,
                "История задолженности отсутствует",
                ha="center",
                va="center"
            )

        self.figure.tight_layout()
        self.canvas.draw()

        chart_layout.addWidget(self.canvas)
        layout.addWidget(chart_group)

                ## Форма регистрации платежа
        payment_group = QGroupBox("Регистрация платежа")
        payment_layout = QFormLayout(payment_group)

        ## Выбор счёта
        self.invoice_combo = QComboBox()

        for invoice in self.data["invoices"]:
            balance = float(invoice["balance"])

            if balance > 0:
                self.invoice_combo.addItem(
                    f'{invoice["number"]} — остаток: {balance:,.2f} руб.',
                    invoice["id"]
                )

        payment_layout.addRow("Счёт:", self.invoice_combo)

        ## Сумма платежа
        self.payment_amount = QDoubleSpinBox()
        self.payment_amount.setMinimum(0.01)
        self.payment_amount.setMaximum(1000000000)
        self.payment_amount.setDecimals(2)
        self.payment_amount.setSuffix(" руб.")

        payment_layout.addRow("Сумма:", self.payment_amount)

        ## Дата платежа
        self.payment_date = QDateEdit()
        self.payment_date.setDate(QDate.currentDate())
        self.payment_date.setCalendarPopup(True)

        payment_layout.addRow("Дата платежа:", self.payment_date)

        ## Кнопка регистрации
        self.payment_button = QPushButton("Зарегистрировать платёж")

        payment_layout.addRow(self.payment_button)

         ## Подключение кнопки регистрации платежа
        self.payment_button.clicked.connect(self.register_payment)

        layout.addWidget(payment_group)

         ## Кнопка формирования письма
        self.email_button = QPushButton("Сформировать письмо о задолженности")
        self.email_button.clicked.connect(self.generate_debt_letter)

        layout.addWidget(self.email_button)
    def add_contract(self):
        dialog = AddContractDialog(self.counterparty_id, self)
        if dialog.exec():
            self.refresh_data()
            QMessageBox.information(self, "Успешно", "Договор успешно добавлен.")
    def add_invoice(self):
        contracts = self.data["contracts"]
        if not contracts: 
            QMessageBox.warning(self, "Нет договоров", "Сначала добавьте договор контрагенту.")
            return

        dialog = AddInvoiceDialog(contracts, self)

        if dialog.exec():
            self.refresh_data()
            self.invoice_registered.emit()
            QMessageBox.information(self, "Успешно", "Счёт успешно добавлен.")
    
    def export_to_excel(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчёт",
            f"Отчёт_{self.data['name']}.xlsx",
            "Excel Files (*.xlsx)"
        )

        if not file_path:
            return

        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            if not self.refresh_data():
                return

            export_counterparty_report(
                self.data,
                file_path
            )

            QMessageBox.information(
                self,
                "Экспорт завершён",
                f"Отчёт успешно сохранён:\n{file_path}"
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка экспорта",
                f"Не удалось сформировать отчёт:\n{error}"
            )

            
    def register_payment(self):
        invoice_id = self.invoice_combo.currentData()

        if invoice_id is None:
            QMessageBox.warning(
                self,
                "Регистрация платежа",
                "Нет счетов с непогашенной задолженностью."
            )
            return

        amount = self.payment_amount.value()
        payment_date = self.payment_date.date().toString("yyyy-MM-dd")

        try:
            create_payment(
                invoice_id=invoice_id,
                amount=amount,
                payment_date=payment_date
            )
            self.refresh_data()
            self.payment_registered.emit()

            QMessageBox.information(
                self,
                "Успешно",
                "Платёж зарегистрирован."
            )

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Ошибка",
                str(error)
            )
    def edit_contacts(self):
        dialog = EditContactsDialog(self.data, self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            contact_data = dialog.get_data()

            try:
                update_counterparty(
                    self.data["id"],
                    contact_data["contact_person"],
                    contact_data["phone"],
                    contact_data["email"]
                )

                self.refresh_data()

                QMessageBox.information(
                    self,
                    "Успешно",
                    "Контактные данные обновлены."
                )

            except RuntimeError as error:
                QMessageBox.critical(
                    self,
                    "Ошибка",
                    str(error)
                )

    def refresh_scoring(self):
        try:
            scoring = get_counterparty_scoring(self.counterparty_id)

            if scoring["status"] == "insufficient_data":
                self.risk_score_label.setText("—")
                self.risk_level_label.setText("Недостаточно данных")
                self.paid_invoice_count_label.setText("—")
                self.overdue_invoice_count_label.setText("—")
                self.overdue_share_label.setText("—")
                self.max_overdue_days_label.setText("—")

                self.history_score_label.setText("Недостаточно данных")
                self.industry_score_label.setText("—")
                self.debt_score_label.setText("—")
                self.overdue_score_label.setText("—")
                self.scoring_debt_label.setText("—")
                return

            self.risk_score_label.setText(
                f'{scoring["risk_score"]} из 100'
            )
            self.risk_level_label.setText(scoring["risk_level"])

            self.paid_invoice_count_label.setText(
                str(scoring["paid_invoice_count"])
            )
            self.overdue_invoice_count_label.setText(
                str(scoring["overdue_invoice_count"])
            )

            share = scoring["overdue_share_percent"]

            self.overdue_share_label.setText(
                f"{share:.2f}%" if share is not None else "Недостаточно данных"
            )

            self.max_overdue_days_label.setText(
                f'{scoring["max_overdue_days"]} дн.'
            )

            factors = scoring["factors"]

            self.history_score_label.setText(
                f'{factors["payment_history"]["score"]} из 100'
            )
            self.industry_score_label.setText(
                f'{factors["industry"]["score"]} из 100'
            )
            self.debt_score_label.setText(
                f'{factors["debt"]["score"]} из 100'
            )
            self.overdue_score_label.setText(
                f'{factors["overdue"]["score"]} из 100'
            )

            self.scoring_debt_label.setText(
                f'{scoring["total_debt"]:,.2f} руб.'
            )

        except RuntimeError as error:
            self.risk_score_label.setText("Ошибка")
            self.risk_level_label.setText(str(error))


    
    def refresh_data(self):
        ## Повторно получаем актуальные данные контрагента
        try:
            self.data = get_counterparty_details(
                self.counterparty_id
            )
        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Ошибка обновления",
                str(error)
            )
            return False
        ## Обновляем контактные данные
        self.contact_person_label.setText(
            self.data["contact_person"] or "—"
        )

        self.phone_label.setText(
            self.data["phone"] or "—"
        )

        self.email_label.setText(
            self.data["email"] or "—"
        )
        ## Обновляем финансовые показатели
        self.total_debt_label.setText(
            f'{self.data["total_debt"]:,.2f} руб.'
        )

        self.overdue_debt_label.setText(
            f'{self.data["overdue_debt"]:,.2f} руб.'
        )

        self.contracts_count_label.setText(
            str(len(self.data["contracts"]))
        )
        ## Обновляем таблицу договоров
        contracts = self.data["contracts"]

        self.contracts_table.setRowCount(len(contracts))

        for row, contract in enumerate(contracts):
            values = [
                contract["number"],
                contract["date"],
                f'{contract["amount"]:,.2f}',
                contract["manager_name"] or "—"
                ]
            for column, value in enumerate(values):
                self.contracts_table.setItem(row, column, QTableWidgetItem(str(value)))

        self.contracts_table.resizeColumnsToContents()

        self.invoices_count_label.setText(
            str(len(self.data["invoices"]))
        )

        ## Обновляем таблицу счетов
        invoices = self.data["invoices"]

        self.invoices_table.setRowCount(len(invoices))

        for row, invoice in enumerate(invoices):
            values = [
                invoice["number"],
                invoice["contract_number"],
                invoice["issue_date"],
                invoice["due_date"],
                f'{invoice["amount"]:,.2f}',
                f'{invoice["paid_amount"]:,.2f}',
                f'{invoice["balance"]:,.2f}',
                invoice["status"],
                invoice["overdue_days"],
                (
                    ""
                    if float(invoice["balance"]) <= 0
                    else (
                        f'{invoice["forecast_probability"]:.1f}% '
                        f'({invoice["forecast_risk_level"]})'
                        if invoice["forecast_probability"] is not None
                        else "Недостаточно данных"
                    )
                )
            ]

            for column, value in enumerate(values):
                self.invoices_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value))
                )

        self.invoices_table.resizeColumnsToContents()

        ## Обновляем историю платежей
        payments = self.data["payments"]

        self.payments_table.setRowCount(len(payments))

        for row, payment in enumerate(payments):
            values = [
                payment["invoice_number"],
                payment["payment_date"],
                f'{payment["amount"]:,.2f}'
            ]

            for column, value in enumerate(values):
                self.payments_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value))
                )

        self.payments_table.resizeColumnsToContents()

        ## Обновляем список счетов для регистрации платежа
        self.invoice_combo.clear()
        self.refresh_debt_chart()

        for invoice in invoices:
            balance = float(invoice["balance"])

            if balance > 0:
                self.invoice_combo.addItem(
                    f'{invoice["number"]} — остаток: {balance:,.2f} руб.',
                    invoice["id"]
                )
        self.refresh_scoring()
        return True
    
    def refresh_debt_chart(self):
        self.figure.clear()

        ax = self.figure.add_subplot(111)
        history = self.data["debt_history"]

        if not history:
            ax.text(
                0.5,
                0.5,
                "История задолженности отсутствует",
                ha="center",
                va="center"
            )
        else:
            dates = [item["date"] for item in history]

            total_debt = [
                float(item["total_debt"]) for item in history
            ]

            overdue_debt = [
                float(item["overdue_debt"]) for item in history
            ]

            ax.plot(
                dates,
                total_debt,
                marker="o",
                label="Общая задолженность"
            )

            ax.plot(
                dates,
                overdue_debt,
                marker="o",
                label="Просроченная задолженность"
            )

            ax.set_title("Динамика задолженности")
            ax.set_xlabel("Дата")
            ax.set_ylabel("Сумма, руб.")
            ax.legend()
            ax.grid(True)

        self.figure.autofmt_xdate()
        self.figure.tight_layout()
        self.canvas.draw()
    
    def generate_debt_letter(self):
        email = self.data.get("email")

        if not email:
            QMessageBox.warning(
                self,
                "Нет электронной почты",
                "У контрагента не указан адрес электронной почты."
            )
            return

        name = self.data["name"]
        manager_names = [
            contract["manager_name"]
            for contract in self.data["contracts"]
            if contract.get("manager_name")
        ]

        manager_name = (
            manager_names[0]
            if manager_names
            else "Менеджер МЭИ института"
        )
        overdue_debt = float(self.data["overdue_debt"])

        overdue_invoices = [
            invoice for invoice in self.data["invoices"]
            if invoice["overdue_days"] > 0 and float(invoice["balance"]) > 0
        ]

        invoice_lines = []

        for invoice in overdue_invoices:
            invoice_lines.append(
                f'Счёт №{invoice["number"]}, '
                f'срок оплаты: {invoice["due_date"]}, '
                f'просрочка: {invoice["overdue_days"]} дн., '
                f'остаток: {float(invoice["balance"]):,.2f} руб.'
            )

        if invoice_lines:
            invoices_text = "\n".join(invoice_lines)
        else:
            invoices_text = "Просроченные счета отсутствуют."

        letter = (
            f"Тема: Напоминание о погашении задолженности\n\n"
            f"Добрый день!\n\n"
            f"По данным нашей системы, у организации «{name}» "
            f"имеется просроченная дебиторская задолженность "
            f"в размере {overdue_debt:,.2f} руб.\n\n"
            f"Информация по просроченным счетам:\n"
            f"{invoices_text}\n\n"
            f"Просим проверить состояние взаиморасчётов и сообщить "
            f"планируемую дату погашения задолженности.\n\n"
            f"С уважением,\n"
            f"{manager_name}\n"
            f"ФГБОУ ВО «Национальный исследовательский университет „МЭИ“"
        )

        dialog = QDialog(self)
        dialog.setWindowTitle("Письмо контрагенту")
        dialog.resize(650, 500)

        dialog_layout = QVBoxLayout(dialog)

        dialog_layout.addWidget(QLabel(f"Получатель: {email}"))

        text_edit = QTextEdit()
        text_edit.setPlainText(letter)

        dialog_layout.addWidget(text_edit)

        close_button = QPushButton("Закрыть")
        close_button.clicked.connect(dialog.accept)

        dialog_layout.addWidget(close_button)

        dialog.exec()
