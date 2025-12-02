# library_management/custom/create_sales_fields.py
import frappe

def create_custom_fields():
    custom_fields = {
        "Item": [
            dict(fieldname="purity", label="Purity", fieldtype="Data", insert_after="item_name"),
            dict(fieldname="stone_weight", label="Stone Weight", fieldtype="Float", insert_after="purity")
        ],
        "Sales Order Item": [
            dict(fieldname="purity", label="Purity", fieldtype="Data", insert_after="item_name"),
            dict(fieldname="stone_weight", label="Stone Weight", fieldtype="Float", insert_after="purity")
        ],
        "Sales Invoice Item": [
            dict(fieldname="purity", label="Purity", fieldtype="Data", insert_after="item_name"),
            dict(fieldname="stone_weight", label="Stone Weight", fieldtype="Float", insert_after="purity")
        ]
    }

    for dt, fields in custom_fields.items():
        for field in fields:
            field_name = f"{dt}-{field['fieldname']}"
            if not frappe.db.exists("Custom Field", field_name):
                cf = frappe.get_doc({
                    "doctype": "Custom Field",
                    "dt": dt,
                    **field
                })
                cf.insert(ignore_permissions=True)
                print(f"Created custom field {field['fieldname']} in {dt}")
            else:
                print(f"Custom field {field['fieldname']} already exists in {dt}")
