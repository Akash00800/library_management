import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields as frappe_create_custom_fields

def create_custom_fields():
    custom_fields = {
        "Item": [
            {
                "fieldname": "purity",
                "label": "Purity",
                "fieldtype": "Data",
                "insert_after": "stock_uom",
                "description": "Purity of the metal or material",
            },
            {
                "fieldname": "stone_weight",
                "label": "Stone Weight",
                "fieldtype": "Float",
                "insert_after": "purity",
                "description": "Total weight of stones in the item",
            },
        ]
    }

    # Call Frappe's function using the alias
    frappe_create_custom_fields(custom_fields)

    # Add fields to list view
    update_item_list_view(["purity", "stone_weight"])


def update_item_list_view(fields):
    doctype = "Item"
    meta = frappe.get_meta(doctype)
    
    for fieldname in fields:
        if fieldname not in [d.fieldname for d in meta.fields if d.in_list_view]:
            frappe.db.set_value(
                "Custom Field",
                {"dt": doctype, "fieldname": fieldname},
                "in_list_view",
                1
            )
    frappe.db.commit()
    print(f"Fields {fields} added to {doctype} list view.")

# library_management/patches/create_custom_fields.py


