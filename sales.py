# sales.py
import os, csv, json
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtCore import Qt, QSize

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox, QDialog, QFormLayout,
    QLineEdit, QComboBox, QSpinBox, QCheckBox
)

from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QIcon
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from database import (
    list_companies, list_customers, list_helpers,
    add_company, add_customer, add_helper, update_helper_amount,
    list_sales, save_sale, get_sale, update_sale, delete_sale
)

MEDIA_DIR = "media"
INVOICES_DIR = "invoices"
LOGO_PATH = os.path.join(MEDIA_DIR, "logo.png")

class SaleDialog(QDialog):
    def __init__(self, parent=None, sale_data=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Sale" if sale_data else "Add New Sale")
        self.setModal(True)
        self.resize(500, 400)
        self.sale_data = sale_data
        self.edit_mode = sale_data is not None

        self.main_layout = QVBoxLayout(self)
        form = QFormLayout()

        # --- Company ComboBox with Helper checkbox on the same row ---
        company_row = QHBoxLayout()
        # --- Company ComboBox (same style as others) ---
        self.company_cb = QComboBox()
        self.company_cb.setEditable(True)
        self.company_cb.lineEdit().setPlaceholderText("Select company")
        for r in list_companies():
            self.company_cb.addItem(r["name"], r["id"])
        self.company_cb.setCurrentIndex(-1)
        form.addRow("Company", self.company_cb)

        # --- Customer ComboBox ---
        self.customer_cb = QComboBox()
        self.customer_cb.setEditable(True)
        self.customer_cb.lineEdit().setPlaceholderText("Select customer")
        for r in list_customers():
            self.customer_cb.addItem(r["name"], r["id"])
        self.customer_cb.setCurrentIndex(-1)
        form.addRow("Customer", self.customer_cb)

        # --- Other fields with placeholders ---
        self.from_le = QLineEdit()
        self.from_le.setPlaceholderText("Enter location you are traveling from")
        form.addRow("From", self.from_le)

        self.to_le = QLineEdit()
        self.to_le.setPlaceholderText("Enter location you are going towards")
        form.addRow("To", self.to_le)

        self.amount_le = QLineEdit()
        self.amount_le.setPlaceholderText("Enter sale amount")
        form.addRow("Amount", self.amount_le)

        self.payment_cb = QComboBox()
        self.payment_cb.addItems(["Cash", "IBFT"])
        form.addRow("Payment", self.payment_cb)

        self.credit_cb = QComboBox()
        self.credit_cb.addItems(["Net", "Credit"])
        form.addRow("Method", self.credit_cb)

        # --- Helpers container (initially hidden) ---
        self.helper_container = QWidget()
        self.helper_layout = QVBoxLayout(self.helper_container)
        self.helper_container.setVisible(False)

        # Existing helpers (for edit mode)
        self.existing_helpers_widget = QWidget()
        self.existing_helpers_layout = QVBoxLayout(self.existing_helpers_widget)
        self.existing_helpers_layout.setContentsMargins(0, 0, 0, 0)
        self.helper_layout.addWidget(self.existing_helpers_widget)

        # Helper checkbox (now below listing)
        self.helper_chk = QCheckBox("Helper")
        self.helper_chk.setChecked(False)
        self.helper_chk.stateChanged.connect(self.toggle_helpers)
        self.helper_layout.addWidget(self.helper_chk)

        # Helper count (for adding new helpers)
        count_layout = QHBoxLayout()
        self.helper_count = QSpinBox()
        self.helper_count.setMinimum(0)
        self.helper_count.setMaximum(10)
        self.helper_count.setValue(0)
        self.helper_count.valueChanged.connect(self.generate_helper_fields)
        count_layout.addWidget(QLabel("No. of Helpers:"))
        count_layout.addWidget(self.helper_count)
        self.helper_layout.addLayout(count_layout)

        # New helper input fields
        self.helper_fields = QWidget()
        self.helper_fields_layout = QVBoxLayout(self.helper_fields)
        self.helper_layout.addWidget(self.helper_fields)

        form.addRow(self.helper_container)

        self.main_layout.addLayout(form)

        # --- Buttons ---
        btns = QHBoxLayout()
        self.save_btn = QPushButton("Update Sale" if self.edit_mode else "💾 Save Sale")
        self.cancel_btn = QPushButton("❌ Cancel")
        btns.addStretch()
        btns.addWidget(self.save_btn)
        btns.addWidget(self.cancel_btn)
        self.main_layout.addLayout(btns)

        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)

        # Track existing helpers in edit mode
        self.edit_helpers = []
        if self.edit_mode:
            self.populate_fields()
        else:
            self.helper_count.setValue(0)
            self.generate_helper_fields()

    def toggle_helpers(self, state):
        checked = self.helper_chk.isChecked()
        self.helper_container.setVisible(checked)
        if checked and not self.edit_mode and self.helper_count.value() == 0:
            self.helper_count.setValue(1)
        elif not checked:
            self.helper_count.setValue(0)
        self.generate_helper_fields()
        if self.edit_mode:
            self.show_existing_helpers()

    def populate_fields(self):
        d = self.sale_data
        self.company_cb.setCurrentText(d.get("company_name", ""))
        self.customer_cb.setCurrentText(d.get("customer_name", ""))
        self.from_le.setText(d.get("from_location", ""))
        self.to_le.setText(d.get("to_location", ""))
        self.amount_le.setText(str(d.get("amount", "")))
        self.payment_cb.setCurrentText(d.get("payment_method", "Cash"))
        self.credit_cb.setCurrentText("Credit" if d.get("credit", 0) else "Net")

        # Existing helpers
        helpers = d.get("helpers", [])
        self.edit_helpers = helpers.copy() if helpers else []

        if self.edit_helpers:
            self.helper_chk.setChecked(True)
            self.helper_container.setVisible(True)
            self.helper_count.setValue(0)  # Only for new helpers
            self.generate_helper_fields()
            self.show_existing_helpers()
        else:
            self.helper_chk.setChecked(False)
            self.helper_container.setVisible(False)
            self.helper_count.setValue(0)
            self.generate_helper_fields()
            self.show_existing_helpers()  # Ensures empty if none


    def show_existing_helpers(self):
        # Clear the layout
        while self.existing_helpers_layout.count():
            item = self.existing_helpers_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        # Add widgets for each helper
        for idx, h in enumerate(self.edit_helpers):
            row = QHBoxLayout()
            name = QLineEdit(h["name"])
            wage = QLineEdit(str(h["wage"]))
            name.setReadOnly(True)
            wage.setReadOnly(True)
            del_btn = QPushButton("❌")
            del_btn.setFixedWidth(30)
            del_btn.setToolTip("Remove this helper")
            del_btn.clicked.connect(lambda checked, i=idx: self.remove_existing_helper(i))
            row.addWidget(name)
            row.addWidget(wage)
            row.addWidget(del_btn)
            row_widget = QWidget()
            row_widget.setLayout(row)
            self.existing_helpers_layout.addWidget(row_widget)

    def remove_existing_helper(self, idx):
        if 0 <= idx < len(self.edit_helpers):
            del self.edit_helpers[idx]
            self.show_existing_helpers()

    def generate_helper_fields(self):
        # Remove old new-helper input fields
        for i in reversed(range(self.helper_fields_layout.count())):
            widget = self.helper_fields_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        # Add new fields if count > 0
        for i in range(self.helper_count.value()):
            h_layout = QHBoxLayout()
            name = QLineEdit()
            name.setPlaceholderText("Enter helper name")
            wage = QLineEdit()
            wage.setPlaceholderText("Enter wage")
            h_layout.addWidget(name)
            h_layout.addWidget(wage)
            container = QWidget()
            container.setLayout(h_layout)
            self.helper_fields_layout.addWidget(container)

    def get_sale_data(self):
        company = self.company_cb.currentText().strip()
        customer = self.customer_cb.currentText().strip()
        from_loc = self.from_le.text().strip()
        to_loc = self.to_le.text().strip()
        amount = float(self.amount_le.text() or 0)
        payment = self.payment_cb.currentText()
        credit = 1 if self.credit_cb.currentText().lower() == "credit" else 0
        helpers = []

        # Add existing helpers (if editing)
        if hasattr(self, 'edit_helpers'):
            helpers += self.edit_helpers

        # Add new helpers from editable rows
        if self.helper_chk.isChecked():
            for i in range(self.helper_fields_layout.count()):
                cont = self.helper_fields_layout.itemAt(i).widget()
                if cont:
                    le_name = cont.layout().itemAt(0).widget().text().strip()
                    le_wage = cont.layout().itemAt(1).widget().text().strip()
                    if le_name and le_wage:
                        helpers.append({"name": le_name, "wage": float(le_wage)})

        return {
            "company_text": company,
            "customer_text": customer,
            "from_location": from_loc,
            "to_location": to_loc,
            "amount": amount,
            "payment_method": payment,
            "credit": credit,
            "helpers": helpers
        }
# class SaleDialog(QDialog):
#     def __init__(self, parent=None, sale_data=None):
#         super().__init__(parent)
#         self.setWindowTitle("Edit Sale" if sale_data else "Add New Sale")
#         self.setModal(True)
#         self.resize(500, 400)
#         self.sale_data = sale_data
#         self.edit_mode = sale_data is not None

#         self.main_layout = QVBoxLayout(self)
#         form = QFormLayout()

#         # Company ComboBox with placeholder
#         self.company_cb = QComboBox()
#         self.company_cb.setEditable(True)
#         self.company_cb.lineEdit().setPlaceholderText("Select company")
#         for r in list_companies():
#             self.company_cb.addItem(r["name"], r["id"])
#         self.company_cb.setCurrentIndex(-1)

#         # Customer ComboBox with placeholder
#         self.customer_cb = QComboBox()
#         self.customer_cb.setEditable(True)
#         self.customer_cb.lineEdit().setPlaceholderText("Select customer")
#         for r in list_customers():
#             self.customer_cb.addItem(r["name"], r["id"])
#         self.customer_cb.setCurrentIndex(-1)

#         # Other fields with placeholders
#         self.from_le = QLineEdit()
#         self.from_le.setPlaceholderText("Enter location you are traveling from")

#         self.to_le = QLineEdit()
#         self.to_le.setPlaceholderText("Enter location you are going towards")

#         self.amount_le = QLineEdit()
#         self.amount_le.setPlaceholderText("Enter sale amount")

#         self.payment_cb = QComboBox()
#         self.payment_cb.addItems(["Cash", "IBFT"])

#         self.credit_cb = QComboBox()
#         self.credit_cb.addItems(["Net", "Credit"])

#         # Helpers section
#         self.helper_chk = QPushButton("Include Helpers")
#         self.helper_chk.setCheckable(True)
#         self.helper_chk.setChecked(False)
#         self.helper_chk.clicked.connect(self.toggle_helpers)

#         self.helper_container = QWidget()
#         self.helper_layout = QVBoxLayout(self.helper_container)
#         self.helper_container.setVisible(False)

#         # Helper count
#         count_layout = QHBoxLayout()
#         self.helper_count = QSpinBox()
#         self.helper_count.setMinimum(0)
#         self.helper_count.setMaximum(10)
#         count_layout.addWidget(QLabel("No. of Helpers:"))
#         count_layout.addWidget(self.helper_count)

#         self.helper_fields = QWidget()
#         self.helper_fields_layout = QVBoxLayout(self.helper_fields)
#         self.helper_count.valueChanged.connect(self.generate_helper_fields)

#         self.helper_layout.addLayout(count_layout)
#         self.helper_layout.addWidget(self.helper_fields)

#         form.addRow("Company", self.company_cb)
#         form.addRow("Customer", self.customer_cb)
#         form.addRow("From", self.from_le)
#         form.addRow("To", self.to_le)
#         form.addRow("Amount", self.amount_le)
#         form.addRow("Payment", self.credit_cb)
#         form.addRow("Method", self.payment_cb)
#         form.addRow(self.helper_chk)
#         form.addRow(self.helper_container)

#         self.main_layout.addLayout(form)

#         # Buttons
#         btns = QHBoxLayout()
#         self.save_btn = QPushButton("Update Sale" if self.edit_mode else "💾 Save Sale")
#         self.cancel_btn = QPushButton("❌ Cancel")
#         btns.addStretch()
#         btns.addWidget(self.save_btn)
#         btns.addWidget(self.cancel_btn)
#         self.main_layout.addLayout(btns)

#         self.save_btn.clicked.connect(self.accept)
#         self.cancel_btn.clicked.connect(self.reject)

#         if self.edit_mode:
#             self.populate_fields()

#     def toggle_helpers(self):
#         self.helper_container.setVisible(self.helper_chk.isChecked())

#     def generate_helper_fields(self):
#         # Remove old fields
#         for i in reversed(range(self.helper_fields_layout.count())):
#             widget = self.helper_fields_layout.itemAt(i).widget()
#             if widget:
#                 widget.deleteLater()

#         # Add new fields with placeholders
#         for i in range(self.helper_count.value()):
#             h_layout = QHBoxLayout()
#             name = QLineEdit()
#             name.setPlaceholderText("Enter helper name")
#             wage = QLineEdit()
#             wage.setPlaceholderText("Enter wage")
#             h_layout.addWidget(name)
#             h_layout.addWidget(wage)
#             container = QWidget()
#             container.setLayout(h_layout)
#             self.helper_fields_layout.addWidget(container)

#     def populate_fields(self):
#         d = self.sale_data
#         self.company_cb.setCurrentText(d.get("company_name", ""))
#         self.customer_cb.setCurrentText(d.get("customer_name", ""))
#         self.from_le.setText(d.get("from_location", ""))
#         self.to_le.setText(d.get("to_location", ""))
#         self.amount_le.setText(str(d.get("amount", "")))
#         self.payment_cb.setCurrentText(d.get("payment_method", "Cash"))
#         self.credit_cb.setCurrentText("Credit" if d.get("credit", 0) else "Net")

#         helpers = d.get("helpers", [])
#         if helpers:
#             self.helper_chk.setChecked(True)
#             self.helper_container.setVisible(True)
#             self.helper_count.setValue(len(helpers))
#             self.generate_helper_fields()
#             for i, h in enumerate(helpers):
#                 cont = self.helper_fields_layout.itemAt(i).widget()
#                 cont.layout().itemAt(0).widget().setText(h["name"])
#                 cont.layout().itemAt(1).widget().setText(str(h["wage"]))
#         else:
#             self.helper_chk.setChecked(False)
#             self.helper_container.setVisible(False)
#             self.helper_count.setValue(0)
#             self.generate_helper_fields()

#     def get_sale_data(self):
#         company = self.company_cb.currentText().strip()
#         customer = self.customer_cb.currentText().strip()
#         from_loc = self.from_le.text().strip()
#         to_loc = self.to_le.text().strip()
#         amount = float(self.amount_le.text() or 0)
#         payment = self.payment_cb.currentText()
#         credit = 1 if self.credit_cb.currentText().lower() == "credit" else 0
#         helpers = []

#         if self.helper_chk.isChecked():
#             for i in range(self.helper_fields_layout.count()):
#                 cont = self.helper_fields_layout.itemAt(i).widget()
#                 if cont:
#                     le_name = cont.layout().itemAt(0).widget().text().strip()
#                     le_wage = cont.layout().itemAt(1).widget().text().strip()
#                     if le_name and le_wage:
#                         helpers.append({"name": le_name, "wage": float(le_wage)})

#         return {
#             "company_text": company,
#             "customer_text": customer,
#             "from_location": from_loc,
#             "to_location": to_loc,
#             "amount": amount,
#             "payment_method": payment,
#             "credit": credit,
#             "helpers": helpers
#         }


# ---------------------- Sales Page ----------------------
class SalesWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()
        os.makedirs(INVOICES_DIR, exist_ok=True)

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # --- Header ---
        title = QLabel("Sales Management")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        layout.addWidget(title)

        # --- Button Row (Horizontal, right-aligned) ---
        btn_row = QHBoxLayout()
        btn_row.addStretch()  # Pushes the buttons to the right

        btn_style = """
            QPushButton {
                background-color: #e6f0f7;
                border: 2px solid #2b4f60;
                border-radius: 12px;
                padding: 8px 18px;
                font-size: 14px;
                font-weight: bold;
                color: #2b4f60;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #c8e0f4;
                border: 2px solid #416c88;
            }
        """

        self.add_btn = QPushButton("➕  Add Sale")
        self.add_btn.setStyleSheet(btn_style)
        self.add_btn.setIconSize(QSize(24, 24))
        btn_row.addWidget(self.add_btn)

        self.export_csv_btn = QPushButton("📤  Export CSV")
        self.export_csv_btn.setStyleSheet(btn_style)
        self.export_csv_btn.setIconSize(QSize(24, 24))
        btn_row.addWidget(self.export_csv_btn)

        layout.addLayout(btn_row)

        # --- Sales Table ---
        self.table = QTableWidget(0, 11)
        self.table.setHorizontalHeaderLabels([
            "Invoice", "Company", "Customer", "From", "To", "Amount", "Helpers Count", "Type", "Date", "Edit", "Delete"
        ])
        self.table.horizontalHeader().setStretchLastSection(True)
        # --- Style the table header ---
        self.table.setStyleSheet("""
            QHeaderView::section {
                background-color: #2b4f60;
                color: white;
                font-weight: bold;
                font-size: 11px;
                padding: 6px 0;
                border: none;
                border-right: 1px solid #eeeeee;
            }
            QTableWidget {
                gridline-color: #b0c4de;
                font-size: 13px;
            }
        """)
        layout.addWidget(self.table)

        # --- Connect events ---
        self.add_btn.clicked.connect(self.add_sale)
        self.export_csv_btn.clicked.connect(self.on_export_csv)

        self.setLayout(layout)
        self.load_sales()

    def add_sale(self):
        dlg = SaleDialog(self)
        if dlg.exec_():
            data = dlg.get_sale_data()
            company_id = self._get_company_id_or_create(data["company_text"])
            customer_id = self._get_customer_id_or_create(data["customer_text"], company_id)
            sale = {
                "company_id": company_id,
                "customer_id": customer_id,
                "from_location": data["from_location"],
                "to_location": data["to_location"],
                "amount": data["amount"],
                "helpers": data["helpers"],
                "payment_method": data["payment_method"],
                "credit": data["credit"],
                "type": "general"
            }
            inv = save_sale(sale)
            # Save or update helper records
            for h in data["helpers"]:
                existing = next((x for x in list_helpers() if x["name"].lower() == h["name"].lower()), None)
                if existing:
                    update_helper_amount(existing["id"], h["wage"])
                else:
                    add_helper(h["name"], h["wage"], inv)
            self.generate_invoice(inv, sale)
            QMessageBox.information(self, "Success", f"Sale added! Invoice #{inv}")
            self.load_sales()

    def _get_company_id_or_create(self, name):
        for r in list_companies():
            if r["name"].lower() == name.lower():
                return r["id"]
        return add_company(name)

    def _get_customer_id_or_create(self, name, company_id):
        for r in list_customers():
            if r["name"].lower() == name.lower():
                return r["id"]
        return add_customer(company_id, name)

    def load_sales(self):
        self.table.setRowCount(0)
        for i, r in enumerate(list_sales()):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(str(r["invoice_no"])))
            self.table.setItem(i, 1, QTableWidgetItem(r["company_name"] or ""))
            self.table.setItem(i, 2, QTableWidgetItem(r["customer_name"] or ""))
            self.table.setItem(i, 3, QTableWidgetItem(r["from_location"] or ""))
            self.table.setItem(i, 4, QTableWidgetItem(r["to_location"] or ""))
            total = (r["amount"] or 0) 
            helpers_count = len(json.loads(r["helpers_json"] or "[]"))
            self.table.setItem(i, 5, QTableWidgetItem(str(total)))
            self.table.setItem(i, 6, QTableWidgetItem(str(helpers_count)))
            self.table.setItem(i, 7, QTableWidgetItem(r["type"] or ""))
            self.table.setItem(i, 8, QTableWidgetItem(r["created_at"] or ""))

            # --- Edit button (icon only) ---
            edit_btn = QPushButton("🖉")
            edit_btn.setToolTip("Edit")
            edit_btn.setStyleSheet("border: none;")
            edit_btn.setCursor(Qt.PointingHandCursor)
            edit_btn.clicked.connect(lambda checked, row=i: self.edit_sale(row))
            self.table.setCellWidget(i, 9, edit_btn)

            # --- Delete button (icon only) ---
            delete_btn = QPushButton("🗑️")
            delete_btn.setToolTip("Delete")
            delete_btn.setStyleSheet("border: none;")
            delete_btn.setCursor(Qt.PointingHandCursor)
            delete_btn.clicked.connect(lambda checked, row=i: self.delete_sale(row))
            self.table.setCellWidget(i, 10, delete_btn)

    def edit_sale(self, row):
        invoice_no = int(self.table.item(row, 0).text())
        sale_row = next((s for s in list_sales() if s["invoice_no"] == invoice_no), None)
        if not sale_row:
            QMessageBox.warning(self, "Error", "Sale not found.")
            return
        sale_row["helpers"] = json.loads(sale_row.get("helpers_json", "[]"))
        dlg = SaleDialog(self, sale_data=sale_row)
        if dlg.exec_():
            data = dlg.get_sale_data()
            company_id = self._get_company_id_or_create(data["company_text"])
            customer_id = self._get_customer_id_or_create(data["customer_text"], company_id)
            sale = {
                "company_id": company_id,
                "customer_id": customer_id,
                "from_location": data["from_location"],
                "to_location": data["to_location"],
                "amount": data["amount"],
                "helpers": data["helpers"],
                "credit": data["credit"],
                "payment_method": data["payment_method"],
                
                "type": "general"
            }
            update_sale(invoice_no, sale)
            QMessageBox.information(self, "Updated", "Sale updated!")
            self.load_sales()

    def delete_sale(self, row):
        invoice_no = int(self.table.item(row, 0).text())
        reply = QMessageBox.question(self, "Delete Sale",
            f"Are you sure you want to delete sale {invoice_no}?",
            QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            delete_sale(invoice_no)
            QMessageBox.information(self, "Deleted", f"Sale {invoice_no} deleted")
            self.load_sales()

    def generate_invoice(self, invoice_no, sale):
        os.makedirs(INVOICES_DIR, exist_ok=True)
        path = os.path.join(INVOICES_DIR, f"Invoice_{invoice_no}.pdf")
        c = canvas.Canvas(path, pagesize=A4)
        width, height = A4
        if os.path.exists(LOGO_PATH):
            c.drawImage(LOGO_PATH, 40, height - 80, width=120, height=60)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(200, height - 50, "NS Transports")
        c.setFont("Helvetica", 10)
        c.drawString(40, height - 100, f"Invoice #: {invoice_no}")
        c.drawString(40, height - 115, f"Date: --")  # Add date as needed
        c.drawString(40, height - 130, f"From: {sale['from_location']}")
        c.drawString(40, height - 145, f"To: {sale['to_location']}")
        c.drawString(40, height - 160, f"Amount: {sale['amount']}")
        total = sale["amount"] + sum([h["wage"] for h in sale.get("helpers", [])])
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, height - 200, f"Total: {total}")
        c.showPage()
        c.save()

    def on_export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Sales CSV", "sales.csv", "CSV Files (*.csv)")
        if not path:
            return
        rows = list_sales()
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["invoice_no", "company", "customer", "from", "to", "amount", "type", "date"])
            for r in rows:
                writer.writerow([
                    r["invoice_no"], r["company_name"], r["customer_name"],
                    r["from_location"], r["to_location"], r["amount"],
                    r["type"], r["created_at"]
                ])
        QMessageBox.information(self, "Exported", "Sales exported as CSV.")