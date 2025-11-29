from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QStackedWidget, QSizePolicy, QFrame
)
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtCore import Qt
import sys
import os

from database import create_tables
from sales import SalesWindow
from helpers import HelpersWindow
from accounts import AccountsWindow

class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NS Transport Management System")
        self.setStyleSheet("background-color: #e6f0f7;")
        self.init_ui()
        self.showMaximized()  # Open maximized on launch

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setStyleSheet("background-color: #2b4f60;")
        sidebar.setFixedWidth(200)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setAlignment(Qt.AlignTop)
        sidebar_layout.setSpacing(20)

        # Logo or App Name
        logo_path = "media/logo.png"
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            pixmap = pixmap.scaled(150, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label = QLabel()
            logo_label.setPixmap(pixmap)
            logo_label.setAlignment(Qt.AlignCenter)
            sidebar_layout.addWidget(logo_label)
        else:
            label = QLabel("NS Transport")
            label.setFont(QFont("Arial", 18, QFont.Bold))
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color: white;")
            sidebar_layout.addWidget(label)

        # Sidebar Buttons
        btn_style = """
            QPushButton {
                background-color: transparent;
                color: white;
                border: none;
                padding: 14px 8px;
                font-size: 15px;
                font-weight: 600;
                text-align: left;
            }
            QPushButton[selected="true"] {
                background-color: #416c88;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #416c88;
            }
        """
        self.sales_btn = QPushButton("🧾 Sales")
        self.helpers_btn = QPushButton("👷 Helpers")
        self.accounts_btn = QPushButton("💰 Accounts")
        for btn in (self.sales_btn, self.helpers_btn, self.accounts_btn):
            btn.setStyleSheet(btn_style)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()

        # Central stacked widget
        self.stack = QStackedWidget()
        self.sales_page = SalesWindow()
        self.helpers_page = HelpersWindow()
        self.accounts_page = AccountsWindow()

        self.stack.addWidget(self.sales_page)
        self.stack.addWidget(self.helpers_page)
        self.stack.addWidget(self.accounts_page)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.stack)

        # Connect sidebar navigation
        self.sales_btn.clicked.connect(lambda: self.switch_page(0))
        self.helpers_btn.clicked.connect(lambda: self.switch_page(1))
        self.accounts_btn.clicked.connect(lambda: self.switch_page(2))
        self._highlight_sidebar(0)

    def switch_page(self, idx):
        self.stack.setCurrentIndex(idx)
        self._highlight_sidebar(idx)

    def _highlight_sidebar(self, idx):
        # Helper to visually mark selected sidebar button
        btns = [self.sales_btn, self.helpers_btn, self.accounts_btn]
        for i, btn in enumerate(btns):
            btn.setProperty("selected", "true" if i == idx else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

if __name__ == "__main__":
    create_tables()
    app = QApplication(sys.argv)
    dashboard = Dashboard()
    sys.exit(app.exec_())
