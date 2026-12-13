
import re

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QHBoxLayout,
    QLabel,
)

from desktop.services.api_client import create_counterparty


class AddCounterpartyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Добавление контрагента")
        self.setMinimumWidth(450)

        self.created_counterparty = None

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("Новый контрагент")
        layout.addWidget(title)

        form = QFormLayout()

        self.name_input = QLineEdit()
        self.name_input.setMaxLength(255)
        self.name_input.setPlaceholderText("Например, ООО «Авангард»")

        self.inn_input = QLineEdit()
        self.inn_input.setMaxLength(12)
        self.inn_input.setPlaceholderText("10 или 12 цифр")

        self.kpp_input = QLineEdit()
        self.kpp_input.setMaxLength(9)
        self.kpp_input.setPlaceholderText("9 цифр")

        self.address_input = QLineEdit()
        self.address_input.setMaxLength(255)

        self.contact_input = QLineEdit()
        self.contact_input.setMaxLength(100)

        self.phone_input = QLineEdit()
        self.phone_input.setMaxLength(20)
        self.phone_input.setPlaceholderText("+7 (999) 123-45-67")

        self.email_input = QLineEdit()
        self.email_input.setMaxLength(100)
        self.email_input.setPlaceholderText("company@example.ru")

        form.addRow("Наименование *:", self.name_input)
        form.addRow("ИНН *:", self.inn_input)
        form.addRow("КПП:", self.kpp_input)
        form.addRow("Юридический адрес:", self.address_input)
        form.addRow("Контактное лицо:", self.contact_input)
        form.addRow("Телефон:", self.phone_input)
        form.addRow("Email:", self.email_input)

        layout.addLayout(form)

        hint = QLabel("* — обязательные поля")
        layout.addWidget(hint)

        buttons = QHBoxLayout()

        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Отмена")

        self.save_button.clicked.connect(self.save_counterparty)
        self.cancel_button.clicked.connect(self.reject)

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.cancel_button)

        layout.addLayout(buttons)

    def validate_fields(self):
        name = self.name_input.text().strip()
        inn = self.inn_input.text().strip()
        kpp = self.kpp_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()

        if len(name) < 2:
            return "Введите наименование организации (не менее 2 символов)"

        if not inn.isdigit() or len(inn) not in (10, 12):
            return "ИНН должен содержать 10 или 12 цифр"

        if kpp and not re.fullmatch(r"\d{9}", kpp):
            return "КПП должен содержать 9 цифр"

        if phone:
            if not re.fullmatch(r"[+0-9()\- ]{7,20}", phone):
                return "Проверьте формат телефона"

            digits = re.sub(r"\D", "", phone)

            if not 10 <= len(digits) <= 15:
                return "Телефон должен содержать от 10 до 15 цифр"

        if email:
            email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

            if not re.fullmatch(email_pattern, email):
                return "Введите корректный email"

        return None

    def save_counterparty(self):
        error = self.validate_fields()

        if error:
            QMessageBox.warning(
                self,
                "Проверка данных",
                error
            )
            return

        try:
            self.created_counterparty = create_counterparty(
                name=self.name_input.text().strip(),
                inn=self.inn_input.text().strip(),
                kpp=self.kpp_input.text().strip(),
                address=self.address_input.text().strip(),
                contact_person=self.contact_input.text().strip(),
                phone=self.phone_input.text().strip(),
                email=self.email_input.text().strip(),
            )

            QMessageBox.information(
                self,
                "Успешно",
                "Контрагент успешно добавлен"
            )

            self.accept()

        except RuntimeError as error:
            QMessageBox.critical(
                self,
                "Ошибка сохранения",
                str(error)
            )
