import frappe
from erpnext.stock.doctype.item.item import Item

# Keep a reference to the original validate method
original_validate = Item.validate

def new_validate(self):
    """
    Monkey patch to copy purity and stone_weight from parent/template item
    when creating a new Item.
    """
    # Only for new Items
    if self.get("__islocal") and self.variant_of:
        try:
            parent_item = frappe.get_doc("Item", self.variant_of)
            # Only copy if fields exist
            if hasattr(parent_item, "purity"):
                self.purity = parent_item.purity
            if hasattr(parent_item, "stone_weight"):
                self.stone_weight = parent_item.stone_weight

            frappe.msgprint(f"Copied purity and stone_weight from {self.variant_of}")
        except frappe.DoesNotExistError:
            frappe.msgprint(f"Parent item {self.variant_of} does not exist")

    # Call the original validate method
    original_validate(self)

# Apply monkey patch
Item.validate = new_validate
