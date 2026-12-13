
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QDoubleSpinBox,
    QDateEdit,
    QComboBox,
    QPushButton,
    QMessageBox,
    QHBoxLayout,
    QLabel,
)
from PyQt6.QtCore import QDate

from desktop.services.api_client import create_invoice


class AddInvoiceDialog(QDialog):
    def __init__(self, contracts, parent=None):
        super().__init__(parent)

        self.contracts = contracts
        self.created_invoice = None

        self.setWindowTitle("Добавление счёта")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Новый счёт"))

        form = QFormLayout()

        self.contract_combo = QComboBox()

        for contract in self.contracts:
            self.contract_combo.addItem(
                f'{contract["number"]} — {float(contract["amount"]):,.2f} руб.',
                contract["id"]
            )

        self.number_input = QLineEdit()
        self.number_input.setMaxLength(50)
        self.number_input.setPlaceholderText("Например, С-001")

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, 9999999999999.99)
        self.amount_input.setDecimals(2)
        self.amount_input.setSuffix(" руб.")

        self.issue_date_input = QDateEdit()
        self.issue_date_input.setDate(QDate.currentDate())
        self.issue_date_input.setCalendarPopup(True)
        self.issue_date_input.setDisplayFormat("dd.MM.yyyy")

        self.due_date_input = QDateEdit()
        self.due_date_input.setDate(QDate.currentDate().addDays(30))
        self.due_date_input.setCalendarPopup(True)
        self.due_date_input.setDisplayFormat("dd.MM.yyyy")

        form.addRow("Договор *:", self.contract_combo)
        form.addRow("Номер счёта *:", self.number_input)
        form.addRow("Сумма *:", self.amount_input)
        form.addRow("Дата выставления *:", self.issue_date_input)
        form.addRow("Срок оплаты *:", self.due_date_input)

        layout.addLayout(form)
        layout.addWidget(QLabel("* — обязательные поля"))

        buttons = QHBoxLayout()

        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Отмена")

        self.save_button.clicked.connect(self.save_invoice)
        self.cancel_button.clicked.connect(self.reject)

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.cancel_button)

        layout.addLayout(buttons)

    def save_invoice(self):
        number = self.number_input.text().strip()

        if not number:
            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите номер счёта."
            )
            return

        contract_id = self.contract_combo.currentData()

        if contract_id is None:
            QMessageBox.warning(
                self,
                "Проверка данных",
                "Выберите договор."
            )
            return

        issue_date = self.issue_date_input.date()
        due_date = self.due_date_input.date()

        if due_date < issue_date:
            QMessageBox.warning(
                self,
                "Проверка данных",
                "Срок оплаты не может быть раньше даты выставления."
            )
            return

        try:
            self.created_invoice = create_invoice(
                contract_id=contract_id,
                number=number,
                amount=self.amount_input.value(),
                issue_date=issue_date.toString("yyyy-MM-dd"),
                due_date=due_date.toString("yyyy-MM-dd")
            )

            QMessageBox.information(
                self,
                "Успешно",
                "Счёт успешно добавлен."
            )

            self.accept()

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Ошибка сохранения",
                str(error)
            )
