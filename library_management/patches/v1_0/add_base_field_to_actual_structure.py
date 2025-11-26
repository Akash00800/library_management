# add_base_field_to_actual_structure.py
from __future__ import unicode_literals
import frappe

def execute():
    dt = "Actual Structure"
    if not frappe.db.exists("DocType", dt):
        # nothing to do if child doctype doesn't exist
        return

    # Check if field exists
    meta = frappe.get_doc("DocType", dt)
    for f in meta.fields:
        if f.fieldname == "base":
            # ensure type and in_list_view
            changed = False
            if f.fieldtype != "Currency":
                f.fieldtype = "Currency"; changed = True
            if not getattr(f, "in_list_view", 0):
                f.in_list_view = 1; changed = True
            if changed:
                meta.save(ignore_permissions=True)
                frappe.db.commit()
            return

    # append the base field
    idx = max([getattr(f, "idx", 0) or 0 for f in meta.fields] + [0]) + 1
    meta.append("fields", {
        "fieldname": "base",
        "label": "Base",
        "fieldtype": "Currency",
        "in_list_view": 1,
        "idx": idx
    })
    meta.save(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache(doctype=dt)
