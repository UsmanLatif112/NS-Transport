from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QPushButton, QHBoxLayout
from PyQt5.QtGui import QFont
from database import list_helpers

class HelpersWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("Helpers Management")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        layout.addWidget(title)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Helper Name", "Total Wage", "Sales Count", "Action"])
        layout.addWidget(self.table)
        self.load_helpers()

    def load_helpers(self):
        helpers = list_helpers()
        self.table.setRowCount(0)
        for i, h in enumerate(helpers):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(h["name"]))
            self.table.setItem(i, 1, QTableWidgetItem(str(h["total_wage"])))
            self.table.setItem(i, 2, QTableWidgetItem(str(h["sales_count"])))
            btn = QPushButton("Manage")
            btn.setEnabled(False)  # placeholder for future use
            self.table.setCellWidget(i, 3, btn)
