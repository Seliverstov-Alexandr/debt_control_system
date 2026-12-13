
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QStackedWidget,
)
from PyQt6.QtCore import Qt
from desktop.views.reports import Reports
from desktop.views.dashboard import Dashboard
from desktop.views.counterparties import Counterparties


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Система контроля дебиторской задолженности")
        self.setMinimumSize(1100, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)

        ## Левая панель навигации
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(self.sidebar)
        title = QLabel("Управление\nзадолженностью")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )
        sidebar_layout.addWidget(title)

        ## Область страниц
        self.pages = QStackedWidget()

        # Кнопки бокового меню
        self.page_names = [
            "Контрагенты",
            "Дашборд",
            "Отчёты",
        ]

        self.buttons = []

        for index, name in enumerate(self.page_names):
            button = QPushButton(name)
            button.setMinimumHeight(45)

            button.clicked.connect(
                lambda checked=False, i=index:
                self.pages.setCurrentIndex(i)
            )

            sidebar_layout.addWidget(button)
            self.buttons.append(button)

        sidebar_layout.addStretch()

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.pages)

        ## Создаём страницы приложения
        self.counterparties_page = Counterparties()
        self.dashboard_page = Dashboard()
        self.reports_page = Reports()

        ## Добавляем страницы в основное окно
        self.pages.addWidget(self.counterparties_page)
        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.reports_page)

        ## Обновляем дашборд после регистрации платежа
        self.counterparties_page.payment_registered.connect(
        self.dashboard_page.load_dashboard_data)
        self.counterparties_page.invoice_registered.connect(
        self.dashboard_page.refresh)


        ## При запуске открываем контрагентов
        self.pages.setCurrentIndex(0)