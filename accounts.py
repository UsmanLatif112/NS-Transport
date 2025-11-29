# accounts.py
from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QMessageBox
from database import totals, get_setting, set_setting

class AccountsWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("Accounts Summary")
        title.setStyleSheet("font-weight:700; font-size:16px;")
        layout.addWidget(title)
        self.totals_label = QLabel("Totals will show here")
        layout.addWidget(self.totals_label)
        row = QHBoxLayout()
        self.tax_input = QtWidgets.QDoubleSpinBox()
        self.tax_input.setMaximum(1e9)
        self.tax_input.setValue(float(get_setting("tax_rate") or 0))
        save_tax_btn = QPushButton("Save Tax Rate")
        save_tax_btn.clicked.connect(self.save_tax)
        row.addWidget(QLabel("Default Tax Rate:"))
        row.addWidget(self.tax_input)
        row.addWidget(save_tax_btn)
        layout.addLayout(row)
        refresh_btn = QPushButton("Refresh Totals")
        refresh_btn.clicked.connect(self.refresh)
        layout.addWidget(refresh_btn)

    def refresh(self):
        t = totals()
        self.totals_label.setText(f"Total sales: {t['total_sales']:.2f}  | Helpers paid: {t['helpers_paid']:.2f}")

    def save_tax(self):
        rate = float(self.tax_input.value())
        set_setting("tax_rate", rate)
        QMessageBox.information(self, "Saved", "Tax rate saved")
