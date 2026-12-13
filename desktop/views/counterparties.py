from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal
from desktop.views.counterparty_detail import CounterpartyDetailWindow
from desktop.services.api_client import get_counterparties_with_debt
from desktop.views.add_counterparty import AddCounterpartyDialog

class Counterparties(QWidget):
    payment_registered = pyqtSignal()
    invoice_registered = pyqtSignal()
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)

        title = QLabel("Контрагенты")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        ## Панель поиска и фильтров
        controls_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Поиск по наименованию или ИНН..."
        )
        controls_layout.addWidget(self.search_input)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "Все контрагенты",
            "С задолженностью",
            "С просроченной задолженностью",
        ])
        controls_layout.addWidget(self.filter_combo)

        self.add_button = QPushButton("Добавить контрагента")
        controls_layout.addWidget(self.add_button)

        self.refresh_button = QPushButton("Обновить")
        controls_layout.addWidget(self.refresh_button)

        layout.addLayout(controls_layout)

        # Таблица контрагентов
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "Наименование",
            "ИНН",
            "КПП",
            "Контактное лицо",
            "Телефон",
            "Email",
            "Общий долг",
            "Просрочка",
        ])

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table)

        ## Открытие карточки контрагента двойным щелчком
        self.table.cellDoubleClicked.connect(
            self.open_counterparty_detail
        )

        self.load_counterparties()

        self.search_input.textChanged.connect(
            self.filter_counterparties
        )
        self.filter_combo.currentIndexChanged.connect(
            self.filter_counterparties
        )
        self.refresh_button.clicked.connect(
            self.load_counterparties
        )
        self.add_button.clicked.connect(
        self.add_counterparty
        )

    def load_counterparties(self):
        try:
            self.counterparties_data = get_counterparties_with_debt()
            self.filter_counterparties()
        except RuntimeError as error:
            self.table.setRowCount(0)
            print(error)

    def filter_counterparties(self):
        search_text = self.search_input.text().lower().strip()
        filter_index = self.filter_combo.currentIndex()

        filtered_data = []

        for counterparty in getattr(
            self, "counterparties_data", []
        ):
            ## Поиск по названию и ИНН
            if (
                search_text not in counterparty["name"].lower()
                and search_text not in counterparty["inn"]
            ):
                continue

            # Фильтр по задолженности
            if filter_index == 1 and not counterparty["has_debt"]:
                continue

            if filter_index == 2 and not counterparty["has_overdue"]:
                continue

            filtered_data.append(counterparty)

        self.table.setRowCount(len(filtered_data))

        for row, counterparty in enumerate(filtered_data):
            values = [
                counterparty["id"],
                counterparty["name"],
                counterparty["inn"],
                counterparty["kpp"] or "",
                counterparty["contact_person"] or "",
                counterparty["phone"] or "",
                counterparty["email"] or "",
                f'{counterparty["total_debt"]:,.2f}',
                f'{counterparty["overdue_debt"]:,.2f}',
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                self.table.setItem(row, column, item)

        self.table.resizeColumnsToContents()

    def open_counterparty_detail(self, row, column):
        ## Получаем ID выбранного контрагента
        item = self.table.item(row, 0)

        if item is None:
            return

        counterparty_id = int(item.text())

        ## Открываем карточку контрагента
        self.detail_window = CounterpartyDetailWindow(
            counterparty_id
        )
         ## Передаём сигнал об успешной регистрации платежа
        self.detail_window.payment_registered.connect(
            self.payment_registered.emit
        )
        self.detail_window.invoice_registered.connect(self.invoice_registered.emit)

        self.detail_window.show()
    def add_counterparty(self):
        dialog = AddCounterpartyDialog(self)
        if dialog.exec():
            self.load_counterparties()