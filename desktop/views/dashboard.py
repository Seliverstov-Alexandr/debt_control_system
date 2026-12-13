
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QFrame,
    QGridLayout,
)
from datetime import datetime

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.ticker import FuncFormatter

from desktop.services.api_client import get_dashboard_data


class Dashboard(QWidget):
    def __init__(self):
        super().__init__()

        self.init_ui()
        self.load_dashboard_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        ## Заголовок страницы
        title = QLabel("Панель аналитики")
        title.setStyleSheet(
            "font-size: 26px; font-weight: bold; padding: 10px;"
        )
        main_layout.addWidget(title)

        ## Карточки основных показателей
        cards_layout = QGridLayout()

        self.total_debt_card, self.total_debt_value = self.create_card(
            "Общая задолженность",
            "Загрузка..."
        )

        self.overdue_debt_card, self.overdue_debt_value = self.create_card(
            "Просроченная задолженность",
            "Загрузка..."
        )

        self.dso_card, self.dso_value = self.create_card(
            "DSO",
            "—"
        )

        self.debtors_card, self.debtors_value = self.create_card(
            "Неоплаченные счета",
            "Загрузка..."
        )

        cards_layout.addWidget(self.total_debt_card, 0, 0)
        cards_layout.addWidget(self.overdue_debt_card, 0, 1)
        cards_layout.addWidget(self.dso_card, 1, 0)
        cards_layout.addWidget(self.debtors_card, 1, 1)

        main_layout.addLayout(cards_layout)

        ## Топ-5 должников
        debtors_title = QLabel("Топ-5 должников")
        debtors_title.setStyleSheet(
            "font-size: 20px; font-weight: bold; padding-top: 20px;"
        )
        main_layout.addWidget(debtors_title)

        self.top_debtors_label = QLabel("Загрузка данных...")
        self.top_debtors_label.setStyleSheet("font-size: 14px;")
        main_layout.addWidget(self.top_debtors_label)
        trend_title = QLabel("Динамика задолженности")
        trend_title.setStyleSheet(
        "font-size: 20px; font-weight: bold; padding-top: 20px;"
        )
        main_layout.addWidget(trend_title)

        self.trend_figure = Figure(figsize=(8, 3))
        self.trend_canvas = FigureCanvasQTAgg(self.trend_figure)

        self.trend_canvas.setMinimumHeight(250)

        main_layout.addWidget(self.trend_canvas)
        self.data_status_label = QLabel()
        self.data_status_label.setStyleSheet(
            "font-size: 12px; color: gray;"
        )
        main_layout.addWidget(self.data_status_label)

        main_layout.addStretch()

    def create_card(self, title_text, value_text):
        card = QFrame()
        card.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(card)

        title = QLabel(title_text)
        title.setStyleSheet("font-size: 15px; color: gray;")

        value = QLabel(value_text)
        value.setStyleSheet(
            "font-size: 25px; font-weight: bold;"
        )

        layout.addWidget(title)
        layout.addWidget(value)

        return card, value


    @staticmethod
    def format_money(value):
        return f"{float(value):,.2f}".replace(",", " ").replace(".", ",") + " ₽"

    def update_trend_chart(self, debt_trend):
        self.trend_figure.clear()

        ax = self.trend_figure.add_subplot(111)

        if not debt_trend:
            ax.text(
                0.5,
                0.5,
                "Нет данных для построения графика",
                ha="center",
                va="center",
                transform=ax.transAxes
            )
            self.trend_canvas.draw()
            return

        dates = [
            datetime.strptime(item["date"], "%Y-%m-%d")
            for item in debt_trend
        ]

        total_debt = [
            float(item["total_debt"])
            for item in debt_trend
        ]

        overdue_debt = [
            float(item["overdue_debt"])
            for item in debt_trend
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

        ax.set_ylabel("Сумма, млн ₽")

        ax.yaxis.set_major_formatter(
            FuncFormatter(
                lambda value, position: f"{value / 1_000_000:.0f}"
            )
        )

        ax.set_xlabel("Дата")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis="x", rotation=30)

        self.trend_figure.tight_layout()
        self.trend_canvas.draw()
    def refresh(self):
        self.load_dashboard_data()

    def load_dashboard_data(self):
        try:
            data = get_dashboard_data()

            # Обновление графика
            self.update_trend_chart(data.get("debt_trend", []))

            kpi = data["kpi"]

            self.total_debt_value.setText(
                self.format_money(kpi["total_debt"])
            )

            self.overdue_debt_value.setText(
                self.format_money(kpi["overdue_debt"])
            )

            self.debtors_value.setText(
                str(kpi["unpaid_invoices"])
            )

            dso = data["dso"]

            if dso is not None:
                self.dso_value.setText(f"{float(dso):.2f} дня")
            else:
                self.dso_value.setText("Нет данных")

            debtors = data["top_debtors"]

            if debtors:
                lines = []

                for index, debtor in enumerate(debtors, start=1):
                    line = (
                        f"{index}. {debtor['counterparty_name']}\n"
                        f"   Общий долг: {self.format_money(debtor['total_debt'])}\n"
                        f"   Просрочено: {self.format_money(debtor['overdue_debt'])}"
                    )
                    lines.append(line)

                self.top_debtors_label.setText("\n\n".join(lines))
            else:
                self.top_debtors_label.setText("Должников нет.")

            self.data_status_label.setText(
                f"Данные актуальны на {data['calculation_date']}"
            )

        except Exception as error:
            self.top_debtors_label.setText(
                "Не удалось загрузить аналитические данные."
            )
            self.data_status_label.setText(str(error))