import frappe
from erpnext.stock.doctype.stock_entry.stock_entry import StockEntry

def custom_validate(self):
    frappe.msgprint(f"Monkey patch active! Stock Entry {self.name} is being validated.")

StockEntry.validate = custom_validate
