import frappe
from erpnext.accounts.doctype.sales_invoice.sales_invoice import SalesInvoice

# Save reference to the original validate method
_original_validate = SalesInvoice.validate

# Define your new method
def custom_validate(self):
    # Call the original method
    _original_validate(self)

    # Add your custom logic
    if "Test" in (self.customer or ""):
        frappe.throw("Customer names containing 'Test' are not allowed!")

# Apply the monkey patch
SalesInvoice.validate = custom_validate
