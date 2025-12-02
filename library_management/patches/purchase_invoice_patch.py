import frappe
from erpnext.accounts.doctype.purchase_invoice.purchase_invoice import PurchaseInvoice

# Keep original validate method
_original_validate = PurchaseInvoice.validate

def custom_validate(self):
    # ---- Your custom logic ----
    if self.supplier_name:
        frappe.msgprint(f"Custom Validate: Supplier is {self.supplier_name}")

    # Example: require at least one item
    if not self.items:
        frappe.throw("A Purchase Invoice must have at least one item (Custom Patch)")

    # Call original validate
    _original_validate(self)

# Apply the monkey patch
PurchaseInvoice.validate = custom_validate
