
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QDoubleSpinBox,
    QDateEdit,
    QPushButton,
    QMessageBox,
    QHBoxLayout,
    QLabel,
)
from PyQt6.QtCore import QDate

from desktop.services.api_client import create_contract


class AddContractDialog(QDialog):
    def __init__(self, counterparty_id: int, parent=None):
        super().__init__(parent)

        self.counterparty_id = counterparty_id
        self.created_contract = None

        self.setWindowTitle("Добавление договора")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Новый договор"))

        form = QFormLayout()

        self.number_input = QLineEdit()
        self.number_input.setMaxLength(50)
        self.number_input.setPlaceholderText("Например, Д-001")

        self.date_input = QDateEdit()
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat("dd.MM.yyyy")

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0.01, 9999999999999.99)
        self.amount_input.setDecimals(2)
        self.amount_input.setSuffix(" руб.")

        self.manager_input = QLineEdit()
        self.manager_input.setMaxLength(100)

        form.addRow("Номер договора *:", self.number_input)
        form.addRow("Дата заключения *:", self.date_input)
        form.addRow("Сумма *:", self.amount_input)
        form.addRow("Менеджер:", self.manager_input)

        layout.addLayout(form)
        layout.addWidget(QLabel("* — обязательные поля"))

        buttons = QHBoxLayout()

        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Отмена")

        self.save_button.clicked.connect(self.save_contract)
        self.cancel_button.clicked.connect(self.reject)

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.cancel_button)

        layout.addLayout(buttons)

    def save_contract(self):
        number = self.number_input.text().strip()

        if not number:
            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите номер договора."
            )
            return

        try:
            self.created_contract = create_contract(
                counterparty_id=self.counterparty_id,
                number=number,
                contract_date=self.date_input.date().toString("yyyy-MM-dd"),
                amount=self.amount_input.value(),
                manager_name=self.manager_input.text().strip()
            )

            QMessageBox.information(
                self,
                "Успешно",
                "Договор успешно добавлен."
            )

            self.accept()

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Ошибка сохранения",
                str(error)
            )
