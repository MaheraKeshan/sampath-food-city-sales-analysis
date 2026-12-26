"""PySide6 desktop interface for Sampath Food City Sales Analysis."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QStandardItem, QStandardItemModel

from sampath_sales.desktop_service import DesktopService


APP_STYLE = """
QWidget { color: #19283d; font-family: 'Segoe UI', sans-serif; font-size: 14px; }
QLabel { background: transparent; }
QMainWindow, QDialog, QWidget#appRoot, QWidget#contentArea { background: #f4f7fb; }
QLabel#eyebrow { color: #718198; font-size: 11px; font-weight: 700; letter-spacing: 1px; }
QLabel#pageTitle { color: #17263c; font-size: 25px; font-weight: 700; }
QLabel#muted { color: #718198; }
QFrame#sidebar { background: #13243a; border: none; }
QLabel#brand { color: white; font-size: 18px; font-weight: 700; }
QLabel#brandSub { color: #a7b8cc; font-size: 11px; }
QPushButton#navButton { text-align: left; color: #c5d2e1; background: transparent; border: 0; border-radius: 8px; padding: 12px 14px; font-weight: 600; }
QPushButton#navButton:hover { background: #203650; color: white; }
QPushButton#navButton[active="true"] { background: #1d907e; color: white; }
QPushButton#primary { color: white; background: #168a78; border: 0; border-radius: 7px; padding: 10px 16px; font-weight: 700; }
QPushButton#primary:hover { background: #107563; }
QPushButton#secondary { color: #243751; background: white; border: 1px solid #dce4ed; border-radius: 7px; padding: 9px 14px; font-weight: 600; }
QPushButton#secondary:hover { background: #edf3f7; }
QLineEdit, QComboBox, QDateEdit { background: white; border: 1px solid #d6e0ea; border-radius: 6px; padding: 8px; min-height: 20px; }
QTableView { background: white; alternate-background-color: #f8fafc; border: 1px solid #e2e9f0; border-radius: 9px; gridline-color: #edf1f5; selection-background-color: #d9f0ec; selection-color: #15283e; }
QHeaderView::section { background: #f5f8fb; color: #5b6b81; border: 0; border-bottom: 1px solid #e2e9f0; padding: 10px; font-weight: 700; }
QFrame#card { background: white; border: 1px solid #e4ebf2; border-radius: 10px; }
QLabel#metricValue { color: #17263c; font-size: 26px; font-weight: 700; }
QTabWidget::pane { border: 1px solid #e2e9f0; background: white; border-radius: 8px; }
QTabBar::tab { background: #eaf0f5; padding: 10px 16px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: white; color: #168a78; font-weight: 700; }
"""


def money(value: float) -> str:
    return f"LKR {value:,.2f}"


def build_model(headers: list[str], rows: list[list[object]]) -> QStandardItemModel:
    model = QStandardItemModel(0, len(headers))
    model.setHorizontalHeaderLabels(headers)
    model.setSortRole(Qt.ItemDataRole.UserRole)
    for row in rows:
        items = []
        for column, value in enumerate(row):
            display = value
            if isinstance(value, (int, float)) and headers[column].lower() in {
                "amount", "total sales", "revenue"
            }:
                display = money(float(value))
            item = QStandardItem(str(display))
            item.setData(value, Qt.ItemDataRole.UserRole)
            item.setEditable(False)
            items.append(item)
        model.appendRow(items)
    return model


def build_table(headers: list[str], rows: list[list[object]]) -> QTableView:
    table = QTableView()
    table.setModel(build_model(headers, rows))
    table.setAlternatingRowColors(True)
    table.setSortingEnabled(True)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def page_heading(title: str, subtitle: str) -> tuple[QWidget, QWidget, QWidget]:
    eyebrow = QLabel("SAMPATH FOOD CITY  /  SALES DESK")
    eyebrow.setObjectName("eyebrow")
    heading = QLabel(title)
    heading.setObjectName("pageTitle")
    note = QLabel(subtitle)
    note.setObjectName("muted")
    return eyebrow, heading, note


class LoginDialog(QDialog):
    """Sign-in dialog with a maximum of three attempts."""

    def __init__(self, service: DesktopService, parent=None):
        super().__init__(parent)
        self.service = service
        self.role: str | None = None
        self.attempts = 0
        self.setWindowTitle("Sign in · Sampath Sales")
        self.setFixedWidth(410)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 28, 30, 26)
        brand = QLabel("SAMPATH FOOD CITY")
        brand.setObjectName("eyebrow")
        title = QLabel("Welcome back")
        title.setObjectName("pageTitle")
        hint = QLabel("Sign in to view your sales workspace.")
        hint.setObjectName("muted")
        layout.addWidget(brand)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addSpacing(10)
        form = QFormLayout()
        self.username = QLineEdit()
        self.username.setPlaceholderText("Enter your username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Enter your password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.returnPressed.connect(self.try_login)
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)
        layout.addLayout(form)
        self.error = QLabel("")
        self.error.setStyleSheet("color: #b53b45; font-weight: 600;")
        layout.addWidget(self.error)
        self.login_button = QPushButton("Sign in")
        self.login_button.setObjectName("primary")
        self.login_button.clicked.connect(self.try_login)
        layout.addWidget(self.login_button)
    def try_login(self):
        role = self.service.authenticate(self.username.text(), self.password.text())
        if role:
            self.role = role
            self.accept()
            return
        self.attempts += 1
        remaining = 3 - self.attempts
        self.error.setText(
            f"Incorrect username or password. {remaining} attempt(s) remaining."
            if remaining
            else "Too many failed attempts."
        )
        self.password.clear()
        if not remaining:
            self.login_button.setEnabled(False)
            self.username.setEnabled(False)
            self.password.setEnabled(False)
            self.reject()


class MetricCard(QFrame):
    def __init__(self, label: str, value: str, detail: str = ""):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 15, 18, 15)
        title = QLabel(label.upper())
        title.setObjectName("eyebrow")
        number = QLabel(value)
        number.setObjectName("metricValue")
        foot = QLabel(detail)
        foot.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(number)
        layout.addWidget(foot)


class DashboardPage(QWidget):
    def __init__(self, service: DesktopService, user: str, role: str):
        super().__init__()
        self.service = service
        self.user = user
        self.role = role
        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(28, 24, 28, 26)
        self.refresh()

    def refresh(self, start: date | None = None, end: date | None = None):
        if start is None and hasattr(self, "start_date"):
            start = self.start_date.date().toPython()
        if end is None and hasattr(self, "end_date"):
            end = self.end_date.date().toPython()
        start = start or date.today().replace(day=1)
        end = end or date.today()
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for widget in page_heading("Dashboard", f"Good to see you, {self.user} · {self.role.title()} access"):
            self.content_layout.addWidget(widget)
        date_controls = QHBoxLayout()
        date_controls.addWidget(QLabel("From"))
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate(start.year, start.month, start.day))
        date_controls.addWidget(self.start_date)
        date_controls.addWidget(QLabel("Through"))
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate(end.year, end.month, end.day))
        date_controls.addWidget(self.end_date)
        apply_range = QPushButton("Apply range")
        apply_range.setObjectName("primary")
        apply_range.clicked.connect(self.update_range)
        date_controls.addWidget(apply_range)
        date_controls.addStretch(1)
        self.content_layout.addLayout(date_controls)
        try:
            metrics = self.service.dashboard_metrics(start, end)
        except ValueError as error:
            QMessageBox.warning(self, "Invalid date range", str(error))
            return
        cards = QHBoxLayout()
        cards.setSpacing(14)
        cards.addWidget(MetricCard("Sales revenue", money(float(metrics["revenue"])), "Selected date range"))
        cards.addWidget(MetricCard("Transactions", f"{metrics['transactions']:,}", "Valid sales in range"))
        cards.addWidget(MetricCard(
            "vs previous period", f"{float(metrics['change_percent']):+.1f}%",
            f"Prior revenue {money(float(metrics['comparison_revenue']))}",
        ))
        cards.addWidget(MetricCard("Branches", str(metrics["branches"]), "In the branch catalog"))
        cards.addWidget(MetricCard("Products", str(metrics["products"]), "In the product catalog"))
        self.content_layout.addLayout(cards)
        self.content_layout.addSpacing(10)
        week_card = QFrame()
        week_card.setObjectName("card")
        week_layout = QVBoxLayout(week_card)
        week_layout.setContentsMargins(20, 16, 20, 16)
        week_title = QLabel("CURRENT WEEK")
        week_title.setObjectName("eyebrow")
        week_value = QLabel(money(float(metrics["week_revenue"])))
        week_value.setObjectName("metricValue")
        week_range = QLabel(f"{metrics['week_start']}  —  {metrics['week_end']}")
        week_range.setObjectName("muted")
        week_layout.addWidget(week_title)
        week_layout.addWidget(week_value)
        week_layout.addWidget(week_range)
        self.content_layout.addWidget(week_card)
        self.content_layout.addSpacing(8)
        self.content_layout.addWidget(QLabel("RECENT SALES"))
        rows = self._sale_rows()[:8]
        self.recent_table = build_table(
            ["Branch", "Product", "Amount", "Date"], rows
        )
        self.content_layout.addWidget(self.recent_table, 1)

    def update_range(self):
        start = self.start_date.date().toPython()
        end = self.end_date.date().toPython()
        if end < start:
            QMessageBox.warning(self, "Invalid date range", "End date must be on or after start date.")
            return
        self.refresh(start, end)

    def _sale_rows(self):
        branch_names = {row[0]: row[1] for row in self.service.rows(self.service.paths.branches) if len(row) >= 2}
        product_names = {row[0]: row[1] for row in self.service.rows(self.service.paths.products) if len(row) >= 2}
        rows = []
        for sale in reversed(self.service.recent_sales(8)):
            rows.append([
                f"{sale.branch_id} · {branch_names.get(sale.branch_id, 'Unknown branch')}",
                f"{sale.product_id} · {product_names.get(sale.product_id, 'Unknown product')}",
                sale.amount,
                sale.date.isoformat(),
            ])
        return rows


class SalesPage(QWidget):
    def __init__(self, service: DesktopService, role: str, actor_username: str = ""):
        super().__init__()
        self.service = service
        self.role = role
        self.actor_username = actor_username
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 26)
        heading = page_heading("Sales", "Browse recorded transactions and enter new sales.")
        for widget in heading:
            layout.addWidget(widget)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by branch, product, amount, or date")
        self.search.setAccessibleName("Filter sales by branch, product, amount, or date")
        self.search.textChanged.connect(self.filter_rows)
        toolbar.addWidget(self.search, 1)
        self.add_button = QPushButton("＋  Add sale")
        self.add_button.setObjectName("primary")
        self.add_button.setVisible(role in {"admin", "manager"})
        self.add_button.clicked.connect(self.add_sale)
        toolbar.addWidget(self.add_button)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("secondary")
        refresh.clicked.connect(self.refresh)
        toolbar.addWidget(refresh)
        layout.addLayout(toolbar)
        self.table_hint = QLabel("Showing the latest 5,000 valid sales at most; reports analyze the full dataset.")
        self.table_hint.setObjectName("muted")
        layout.addWidget(self.table_hint)
        self.page_size = QComboBox()
        self.page_size.addItems(["50", "100", "250"])
        self.page_size.setCurrentText("100")
        self.page_size.currentTextChanged.connect(lambda _text: self.filter_rows(self.search.text()))
        self.current_page = 0
        self.all_rows = []
        self.filtered_rows = []
        self.table = QTableView()
        self.table.setAccessibleName("Sales transaction results")
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        pager = QHBoxLayout()
        pager.addWidget(QLabel("Rows per page"))
        pager.addWidget(self.page_size)
        pager.addStretch(1)
        self.page_label = QLabel("")
        self.previous_page = QPushButton("Previous")
        self.next_page = QPushButton("Next")
        self.previous_page.setObjectName("secondary")
        self.next_page.setObjectName("secondary")
        self.previous_page.clicked.connect(lambda: self.change_page(-1))
        self.next_page.clicked.connect(lambda: self.change_page(1))
        pager.addWidget(self.previous_page)
        pager.addWidget(self.page_label)
        pager.addWidget(self.next_page)
        layout.addLayout(pager)
        self.refresh()

    def refresh(self):
        branches = {row[0]: row[1] for row in self.service.rows(self.service.paths.branches) if len(row) >= 2}
        products = {row[0]: row[1] for row in self.service.rows(self.service.paths.products) if len(row) >= 2}
        self.all_rows = [[sale.branch_id, branches.get(sale.branch_id, "Unknown"), sale.product_id,
                          products.get(sale.product_id, "Unknown"), sale.amount, sale.date.isoformat()]
                         for sale in reversed(self.service.recent_sales(5000))]
        self.current_page = 0
        self.filter_rows(self.search.text())

    def filter_rows(self, text: str):
        needle = text.strip().casefold()
        self.filtered_rows = [
            row for row in self.all_rows
            if not needle or any(needle in str(value).casefold() for value in row)
        ]
        if not self.filtered_rows:
            self.table_hint.setText(
                "No sales match this search." if needle else "No valid sales are available yet."
            )
        else:
            self.table_hint.setText(
                "Showing the latest 5,000 valid sales at most; reports analyze the full dataset."
            )
        page_count = max(1, (len(self.filtered_rows) + int(self.page_size.currentText()) - 1)
                         // int(self.page_size.currentText()))
        self.current_page = min(self.current_page, page_count - 1)
        self.render_page()

    def render_page(self):
        size = int(self.page_size.currentText())
        start = self.current_page * size
        self.table.setSortingEnabled(False)
        self.table.setModel(build_model(
            ["Branch ID", "Branch", "Product ID", "Product", "Amount", "Date"],
            self.filtered_rows[start:start + size],
        ))
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        page_count = max(1, (len(self.filtered_rows) + size - 1) // size)
        self.page_label.setText(
            f"Page {self.current_page + 1} of {page_count} · {len(self.filtered_rows):,} rows"
        )
        self.previous_page.setEnabled(self.current_page > 0)
        self.next_page.setEnabled(self.current_page + 1 < page_count)

    def change_page(self, delta: int):
        self.current_page = max(0, self.current_page + delta)
        self.render_page()

    def add_sale(self):
        branches = [row for row in self.service.rows(self.service.paths.branches) if len(row) >= 2]
        products = [row for row in self.service.rows(self.service.paths.products) if len(row) >= 2]
        if not branches or not products:
            QMessageBox.warning(self, "Cannot add sale", "Add at least one branch and one product first.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Record a sale")
        form = QFormLayout(dialog)
        branch = QComboBox()
        branch.addItem("Select a branch…", "")
        for branch_id, name, *_ in branches:
            branch.addItem(f"{branch_id} · {name}", branch_id)
        product = QComboBox()
        product.addItem("Select a product…", "")
        for product_id, name, *_ in products:
            product.addItem(f"{product_id} · {name}", product_id)
        amount = QLineEdit()
        amount.setPlaceholderText("e.g. 1250.00")
        form.addRow("Branch", branch)
        form.addRow("Product", product)
        form.addRow("Amount (LKR)", amount)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.service.add_sale(
                self.role, branch.currentData(), product.currentData(), amount.text(),
                self.actor_username,
            )
        except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Sale not saved", str(error))
            return
        self.refresh()
        QMessageBox.information(self, "Sale saved", "The sale was added successfully.")


class CatalogPage(QWidget):
    def __init__(self, service: DesktopService, role: str, actor_username: str = ""):
        super().__init__()
        self.service = service
        self.role = role
        self.actor_username = actor_username
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 26)
        for widget in page_heading("Catalogs", "Branches and products used for sales entry and reporting."):
            layout.addWidget(widget)
        self.tabs = QTabWidget()
        self.branch_table = QTableView()
        self.product_table = QTableView()
        self.tabs.addTab(self.branch_table, "Branches")
        self.tabs.addTab(self.product_table, "Products")
        layout.addWidget(self.tabs, 1)
        actions = QHBoxLayout()
        self.add_branch_button = QPushButton("＋  Add branch")
        self.add_product_button = QPushButton("＋  Add product")
        self.rename_product_button = QPushButton("Rename selected product")
        for button in (self.add_branch_button, self.add_product_button, self.rename_product_button):
            button.setObjectName("primary" if button == self.add_branch_button else "secondary")
            button.setVisible(role == "admin")
            actions.addWidget(button)
        actions.addStretch(1)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("secondary")
        refresh.clicked.connect(self.refresh)
        actions.addWidget(refresh)
        layout.addLayout(actions)
        self.add_branch_button.clicked.connect(self.add_branch)
        self.add_product_button.clicked.connect(self.add_product)
        self.rename_product_button.clicked.connect(self.rename_product)
        self.refresh()

    @staticmethod
    def configure_table(table: QTableView):
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def refresh(self):
        self.branch_table.setModel(build_model(["Branch ID", "Branch Name", "Location"], self.service.rows(self.service.paths.branches)))
        self.product_table.setModel(build_model(["Product ID", "Product Name"], self.service.rows(self.service.paths.products)))
        self.configure_table(self.branch_table)
        self.configure_table(self.product_table)

    def add_branch(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Add branch")
        form = QFormLayout(dialog)
        branch_id, name, location = QLineEdit(), QLineEdit(), QLineEdit()
        form.addRow("Branch ID", branch_id)
        form.addRow("Branch name", name)
        form.addRow("Location", location)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                self.service.add_branch(
                self.role, branch_id.text(), name.text(), location.text(), self.actor_username
            )
            except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
                QMessageBox.warning(self, "Branch not saved", str(error))
                return
            self.refresh()

    def add_product(self):
        product_id, accepted = QInputDialog.getText(self, "Add product", "Product ID")
        if not accepted:
            return
        name, accepted = QInputDialog.getText(self, "Add product", "Product name")
        if not accepted:
            return
        try:
            self.service.add_product(self.role, product_id, name, self.actor_username)
        except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Product not saved", str(error))
            return
        self.refresh()

    def rename_product(self):
        selected = self.product_table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(self, "Select a product", "Choose a product row to rename.")
            return
        product_id = self.product_table.model().index(selected[0].row(), 0).data()
        old_name = self.product_table.model().index(selected[0].row(), 1).data()
        name, accepted = QInputDialog.getText(self, "Rename product", "New product name", QLineEdit.EchoMode.Normal, old_name)
        if not accepted:
            return
        try:
            self.service.rename_product(self.role, product_id, name, self.actor_username)
        except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Product not updated", str(error))
            return
        self.refresh()


class UserAccountsPage(QWidget):
    """Role-aware account provisioning for managers and administrators."""

    def __init__(self, service: DesktopService, actor_username: str, actor_role: str):
        super().__init__()
        self.service = service
        self.actor_username = actor_username
        self.actor_role = actor_role
        subtitle = (
            "Admins can create staff, manager, and admin accounts."
            if actor_role == "admin"
            else "Managers can create staff accounts only. Admins manage higher roles."
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 26)
        for widget in page_heading("User accounts", subtitle):
            layout.addWidget(widget)
        self.table = QTableView()
        self.table.setAccessibleName("User accounts and account status")
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        actions = QHBoxLayout()
        create_button = QPushButton("＋  Create account")
        create_button.setObjectName("primary")
        create_button.clicked.connect(self.create_account)
        actions.addWidget(create_button)
        self.status_button = QPushButton("Disable selected account")
        self.status_button.setObjectName("secondary")
        self.status_button.setVisible(actor_role == "admin")
        self.status_button.clicked.connect(self.toggle_selected_account)
        actions.addWidget(self.status_button)
        self.role_button = QPushButton("Change selected role")
        self.role_button.setObjectName("secondary")
        self.role_button.setVisible(actor_role == "admin")
        self.role_button.clicked.connect(self.change_selected_role)
        actions.addWidget(self.role_button)
        actions.addStretch(1)
        refresh_button = QPushButton("Refresh")
        refresh_button.setObjectName("secondary")
        refresh_button.clicked.connect(self.refresh)
        actions.addWidget(refresh_button)
        layout.addLayout(actions)
        self.refresh()

    def refresh(self):
        self.table.setModel(
            build_model(["Username", "Role", "Status"], self.service.account_rows())
        )
        self.table.selectionModel().selectionChanged.connect(self.update_status_button)
        self.status_button.setText("Disable selected account")

    def update_status_button(self, *_args):
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            self.status_button.setText("Disable selected account")
            return
        status = self.table.model().index(selected[0].row(), 2).data()
        self.status_button.setText(
            "Enable selected account" if status == "Disabled" else "Disable selected account"
        )

    def toggle_selected_account(self):
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(self, "Select an account", "Choose a user row first.")
            return
        row_index = selected[0].row()
        model = self.table.model()
        target = model.index(row_index, 0).data()
        status = model.index(row_index, 2).data()
        enabling = status == "Disabled"
        action = "enable" if enabling else "disable"
        if QMessageBox.question(
            self,
            f"{action.title()} account?",
            f"Are you sure you want to {action} {target}?",
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.set_account_enabled(
                self.actor_role, self.actor_username, target, enabling
            )
        except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Account status unchanged", str(error))
            return
        self.refresh()

    def change_selected_role(self):
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(self, "Select an account", "Choose a user row first.")
            return
        model = self.table.model()
        index = selected[0].row()
        target = model.index(index, 0).data()
        current = model.index(index, 1).data()
        roles = ["admin", "manager", "staff"]
        role, accepted = QInputDialog.getItem(
            self, "Change account role", f"Role for {target}", roles,
            roles.index(current) if current in roles else 0, False,
        )
        if not accepted:
            return
        try:
            self.service.set_account_role(
                self.actor_role, self.actor_username, target, role
            )
        except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Role unchanged", str(error))
            return
        self.refresh()

    def create_account(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Create user account")
        form = QFormLayout(dialog)
        username = QLineEdit()
        password = QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        confirm = QLineEdit()
        confirm.setEchoMode(QLineEdit.EchoMode.Password)
        role = QComboBox()
        role.addItems(
            ["staff"] if self.actor_role == "manager" else ["staff", "manager", "admin"]
        )
        form.addRow("Username", username)
        form.addRow("Password (12+ characters)", password)
        form.addRow("Confirm password", confirm)
        form.addRow("Role", role)
        error_label = QLabel("")
        error_label.setStyleSheet("color: #b53b45; font-weight: 600;")
        error_label.setWordWrap(True)
        form.addRow(error_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        create_button = buttons.addButton(
            "Create account", QDialogButtonBox.ButtonRole.AcceptRole
        )
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)

        def submit():
            if password.text() != confirm.text():
                error_label.setText("The passwords do not match.")
                return
            try:
                self.service.create_user(
                    self.actor_role, username.text(), password.text(), role.currentText(),
                    actor_username=self.actor_username,
                )
            except (ValueError, PermissionError, OSError, sqlite3.Error) as error:
                error_label.setText(str(error))
                return
            dialog.accept()

        create_button.clicked.connect(submit)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.refresh()
        QMessageBox.information(self, "Account created", "The new account is ready to use.")


class ReportPage(QWidget):
    REPORTS = {
        "Network total": "network_total",
        "Branch comparison": "branch_comparison",
        "Daily sales trend": "daily_trend",
        "Monthly sales trend": "monthly_trend",
        "Product ranking by branch": "product_ranking",
    }

    def __init__(self, service: DesktopService):
        super().__init__()
        self.service = service
        self.last_headers: list[str] = []
        self.last_rows: list[list[object]] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 26)
        for widget in page_heading("Reports", "Filter sales by date and export report data to CSV."):
            layout.addWidget(widget)
        controls = QHBoxLayout()
        self.report_type = QComboBox()
        self.report_type.addItems(self.REPORTS)
        self.branch = QComboBox()
        self.branch.addItem("Choose branch…", "")
        for row in self.service.rows(self.service.paths.branches):
            if len(row) >= 2:
                self.branch.addItem(f"{row[0]} · {row[1]}", row[0])
        self.use_dates = QCheckBox("Use date range")
        self.start = QDateEdit()
        self.start.setCalendarPopup(True)
        month_start = date.today().replace(day=1)
        self.start.setDate(QDate(month_start.year, month_start.month, month_start.day))
        self.end = QDateEdit()
        self.end.setCalendarPopup(True)
        today = date.today()
        self.end.setDate(QDate(today.year, today.month, today.day))
        self.start.setEnabled(False)
        self.end.setEnabled(False)
        self.use_dates.toggled.connect(self.start.setEnabled)
        self.use_dates.toggled.connect(self.end.setEnabled)
        self.report_type.currentTextChanged.connect(self.update_branch_visibility)
        self.run_button = QPushButton("Run report")
        self.run_button.setObjectName("primary")
        self.run_button.clicked.connect(self.run_report)
        self.export_button = QPushButton("Export CSV")
        self.export_button.setObjectName("secondary")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export)
        for widget in (self.report_type, self.branch, self.use_dates, self.start, self.end, self.run_button, self.export_button):
            controls.addWidget(widget)
        layout.addLayout(controls)
        self.branch.setVisible(False)
        self.summary = QLabel("Choose a report and run it to see results.")
        self.summary.setObjectName("muted")
        layout.addWidget(self.summary)
        body = QHBoxLayout()
        self.table = QTableView()
        self.table.setAccessibleName("Sales report results")
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        body.addWidget(self.table, 3)
        self.figure = Figure(figsize=(5, 3), tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        body.addWidget(self.canvas, 2)
        layout.addLayout(body, 1)
        self.update_branch_visibility(self.report_type.currentText())

    def update_branch_visibility(self, text: str):
        self.branch.setVisible(self.REPORTS.get(text) == "product_ranking")

    def run_report(self):
        start = self.start.date().toPython() if self.use_dates.isChecked() else None
        end = self.end.date().toPython() if self.use_dates.isChecked() else None
        branch_id = self.branch.currentData()
        try:
            result = self.service.report(self.REPORTS[self.report_type.currentText()], start, end, branch_id)
        except (ValueError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Report not available", str(error))
            return
        report_type = self.REPORTS[self.report_type.currentText()]
        if report_type == "network_total":
            self.last_headers = ["Metric", "Value"]
            self.last_rows = [["Transactions", result.transactions], ["Total sales", money(result.total)]]
            self.summary.setText(f"Network sales · {result.transactions:,} transactions · {money(result.total)}")
            chart_labels, chart_values = ["Total"], [result.total]
        elif report_type == "branch_comparison":
            self.last_headers = ["Branch ID", "Total sales"]
            self.last_rows = [[key, value] for key, value in sorted(result.items(), key=lambda item: (-item[1], item[0]))]
            self.summary.setText(f"{len(self.last_rows)} branches compared")
            chart_labels, chart_values = [row[0] for row in self.last_rows], [value for _, value in sorted(result.items(), key=lambda item: (-item[1], item[0]))]
        elif report_type in {"daily_trend", "monthly_trend"}:
            self.last_headers = ["Period", "Transactions", "Total sales"]
            self.last_rows = [[item.period, item.transactions, money(item.total)] for item in result]
            total = sum(item.total for item in result)
            self.summary.setText(f"{len(result)} periods · {money(total)} total")
            chart_labels, chart_values = [item.period for item in result], [item.total for item in result]
        else:
            self.last_headers = ["Product ID", "Transactions", "Total sales"]
            self.last_rows = [[item.product_id, item.transactions, item.total] for item in result]
            self.summary.setText(f"Product revenue ranking · {len(result)} products")
            chart_labels, chart_values = [item.product_id for item in result], [item.total for item in result]
        self.table.setModel(build_model(self.last_headers, self.last_rows))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.export_button.setEnabled(bool(self.last_rows))
        self.figure.clear()
        axes = self.figure.add_subplot(111)
        axes.bar(chart_labels, chart_values, color="#168a78")
        axes.set_ylabel("Revenue (LKR)")
        axes.tick_params(axis="x", labelrotation=35)
        axes.grid(axis="y", alpha=0.2)
        self.canvas.draw_idle()

    def export(self):
        if not self.last_rows:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export report", "sales-report.csv", "CSV files (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            saved = self.service.export_report(path, self.last_headers, self.last_rows)
        except (OSError, ValueError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Export failed", str(error))
            return
        QMessageBox.information(self, "Report exported", f"Saved to {saved}")


class MaintenancePage(QWidget):
    def __init__(self, service: DesktopService, role: str, actor_username: str = ""):
        super().__init__()
        self.service = service
        self.role = role
        self.actor_username = actor_username
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 26)
        for widget in page_heading("Data maintenance", "Audit, back up, validate, and restore application data."):
            layout.addWidget(widget)
        actions = QHBoxLayout()
        audit_button = QPushButton("Run data audit")
        audit_button.setObjectName("primary")
        audit_button.clicked.connect(self.run_audit)
        backup_button = QPushButton("Create backup")
        backup_button.setObjectName("secondary")
        backup_button.clicked.connect(self.create_backup)
        restore_button = QPushButton("Preview import / restore")
        restore_button.setObjectName("secondary")
        restore_button.clicked.connect(self.restore_backup)
        actions.addWidget(audit_button)
        actions.addWidget(backup_button)
        actions.addWidget(restore_button)
        actions.addStretch(1)
        layout.addLayout(actions)
        self.status = QLabel("Run an audit to review catalogs and transactions.")
        self.status.setObjectName("muted")
        layout.addWidget(self.status)
        self.table = QTableView()
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

    def run_audit(self):
        try:
            report = self.service.audit(self.role, self.actor_username)
        except (OSError, ValueError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Audit failed", str(error))
            return
        self.status.setText(f"Scanned {report.rows_scanned:,} rows · {report.issue_count} issue(s)")
        rows = [[issue.file_name, issue.row_number, issue.message] for issue in report.issues]
        if not rows and report.issue_count == 0:
            rows = [["—", "—", "No data issues found."]]
        self.table.setModel(build_model(["File", "Row", "Finding"], rows))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def create_backup(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose backup folder", str(Path.cwd() / "backups"))
        if not folder:
            return
        try:
            destination = self.service.backup(self.role, folder, self.actor_username)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Backup failed", str(error))
            return
        QMessageBox.information(self, "Backup complete", f"Backup created at:\n{destination}")

    def restore_backup(self):
        selected = QFileDialog.getExistingDirectory(
            self, "Choose a backup or CSV import folder", str(Path.cwd() / "backups")
        )
        if not selected:
            return
        selected_path = Path(selected)
        is_csv_bundle = selected_path.is_dir() and all(
            (selected_path / f"{name}.csv").is_file()
            for name in ("users", "branches", "products", "sales")
        )
        action = "CSV import" if self.service.store.backend == "sqlite" and is_csv_bundle else "restore"
        try:
            report = self.service.preview_restore(self.role, selected)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Backup validation failed", str(error))
            return
        preview = (
            f"Scanned {report.rows_scanned:,} records. "
            f"The source contains {report.issue_count} audit finding(s).\n\n"
            f"This {action} replaces the current users, catalogs, and sales. Continue?"
        )
        findings = "\n".join(
            f"{issue.file_name}:{issue.row_number} — {issue.message}"
            for issue in report.issues
        )
        if report.details_truncated:
            findings += "\nAdditional findings are omitted from this preview."
        answer = QMessageBox(self)
        answer.setWindowTitle("Review backup before restore")
        answer.setText(preview)
        if findings:
            answer.setDetailedText(findings)
        answer.setStandardButtons(
            QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Yes
        )
        answer.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if answer.exec() != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.restore_backup(self.role, selected, self.actor_username)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
            QMessageBox.critical(self, "Restore failed", str(error))
            return
        completion = (
            "CSV data imported successfully."
            if action == "CSV import" else "Backup restored successfully."
        )
        self.status.setText(f"{completion} Sign out and sign in again to reload account state.")
        QMessageBox.information(
            self, "Data operation complete",
            f"{completion} Sign out and sign in again to reload account state.",
        )


class MainWindow(QMainWindow):
    """Role-aware application shell and navigation."""

    logout_requested = Signal()

    def __init__(self, service: DesktopService, username: str, role: str):
        super().__init__()
        self.service = service
        self.username = username
        self.role = role
        self.setWindowTitle("Sampath Food City · Sales Desk")
        self.resize(1320, 850)
        root = QWidget()
        root.setObjectName("appRoot")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 22, 16, 20)
        brand = QLabel("SAMPATH\nSALES DESK")
        brand.setObjectName("brand")
        subtitle = QLabel("SUPERMARKET ANALYTICS")
        subtitle.setObjectName("brandSub")
        side_layout.addWidget(brand)
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(26)
        self.stack = QStackedWidget()
        self.pages: dict[str, QWidget] = {
            "Dashboard": DashboardPage(service, username, role),
            "Sales": SalesPage(service, role, username),
            "Reports": ReportPage(service),
            "Catalogs": CatalogPage(service, role, username),
        }
        if role in {"admin", "manager"}:
            self.pages["Users"] = UserAccountsPage(service, username, role)
        if role == "admin":
            self.pages["Maintenance"] = MaintenancePage(service, role, username)
        self.nav_buttons: list[QPushButton] = []
        for index, (name, page) in enumerate(self.pages.items()):
            button = QPushButton(name)
            button.setObjectName("navButton")
            button.setProperty("active", index == 0)
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            side_layout.addWidget(button)
            self.nav_buttons.append(button)
            self.stack.addWidget(page)
        side_layout.addStretch(1)
        user_label = QLabel(f"SIGNED IN AS\n{username} · {role.upper()}")
        user_label.setStyleSheet("color:#bdcadd; font-size:11px; padding:8px 4px;")
        side_layout.addWidget(user_label)
        root_layout.addWidget(sidebar)
        content = QWidget()
        content.setObjectName("contentArea")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        topbar = QHBoxLayout()
        topbar.setContentsMargins(28, 17, 28, 17)
        marker = QLabel("SALES MANAGEMENT")
        marker.setObjectName("eyebrow")
        topbar.addWidget(marker)
        topbar.addStretch(1)
        password_button = QPushButton("Change password")
        password_button.setObjectName("secondary")
        password_button.clicked.connect(self.change_password)
        topbar.addWidget(password_button)
        self.refresh_button = QPushButton("↻  Refresh workspace")
        self.refresh_button.setObjectName("secondary")
        self.refresh_button.clicked.connect(self.refresh_current)
        topbar.addWidget(self.refresh_button)
        sign_out = QPushButton("Sign out")
        sign_out.setObjectName("secondary")
        sign_out.clicked.connect(self.sign_out)
        topbar.addWidget(sign_out)
        content_layout.addLayout(topbar)
        content_layout.addWidget(self.stack, 1)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)
        self.navigate(0)

    def navigate(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setProperty("active", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

    def refresh_current(self):
        page = self.stack.currentWidget()
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def change_password(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Change password")
        form = QFormLayout(dialog)
        current = QLineEdit()
        new = QLineEdit()
        confirm = QLineEdit()
        for field in (current, new, confirm):
            field.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Current password", current)
        form.addRow("New password (12+ characters)", new)
        form.addRow("Confirm new password", confirm)
        error = QLabel("")
        error.setWordWrap(True)
        error.setStyleSheet("color: #b53b45; font-weight: 600;")
        form.addRow(error)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if new.text() != confirm.text():
            QMessageBox.warning(self, "Password unchanged", "The new passwords do not match.")
            return
        try:
            self.service.change_password(self.username, current.text(), new.text())
        except (ValueError, PermissionError, OSError, sqlite3.Error) as exc:
            QMessageBox.warning(self, "Password unchanged", str(exc))
            return
        QMessageBox.information(self, "Password changed", "Your password was updated.")

    def sign_out(self):
        self.logout_requested.emit()
        self.close()


def run_first_admin_setup(service: DesktopService) -> bool:
    """Show a local first-run form; it is available only for an empty user store."""
    dialog = QDialog()
    dialog.setWindowTitle("Set up first administrator")
    dialog.setMinimumWidth(440)
    layout = QVBoxLayout(dialog)
    for widget in page_heading(
        "Create first administrator",
        "This trusted local setup is available only before any accounts exist.",
    ):
        layout.addWidget(widget)
    form = QFormLayout()
    username = QLineEdit()
    password = QLineEdit()
    confirm = QLineEdit()
    password.setEchoMode(QLineEdit.EchoMode.Password)
    confirm.setEchoMode(QLineEdit.EchoMode.Password)
    form.addRow("Username", username)
    form.addRow("Password (12+ characters)", password)
    form.addRow("Confirm password", confirm)
    layout.addLayout(form)
    error = QLabel("")
    error.setWordWrap(True)
    error.setStyleSheet("color: #b53b45; font-weight: 600;")
    layout.addWidget(error)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    setup = buttons.addButton("Create administrator", QDialogButtonBox.ButtonRole.AcceptRole)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    def submit():
        if password.text() != confirm.text():
            error.setText("The passwords do not match.")
            return
        try:
            service.bootstrap_admin(username.text(), password.text())
        except (ValueError, PermissionError, OSError, sqlite3.Error) as exc:
            error.setText(str(exc))
            return
        dialog.accept()

    setup.clicked.connect(submit)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False
    QMessageBox.information(dialog, "Administrator ready", "Your administrator account is ready. Sign in to continue.")
    return True


def run_desktop(service: DesktopService) -> int:
    """Show sign-in and let authenticated users sign out and switch accounts."""
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Sampath Sales Desk")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    while True:
        login = LoginDialog(service)
        if login.exec() != QDialog.DialogCode.Accepted:
            return 0
        window = MainWindow(service, login.username.text().strip(), login.role or "staff")
        signed_out = [False]

        def logout():
            signed_out[0] = True
            app.quit()

        window.logout_requested.connect(logout)
        window.show()
        result = app.exec()
        if not signed_out[0]:
            return result
