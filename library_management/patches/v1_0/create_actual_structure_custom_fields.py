# apps/library_management/library_management/patches/create_actual_structure_custom_fields.py
import frappe
from frappe import _
from frappe.utils import flt

def execute():
    """
    Create Custom Field records on Salary Slip:
      - totals_section (Section Break)  <-- new heading "Totals"
      - actual_gross_pay (Currency)
      - actual_total_deduction (Currency)

    Idempotent: if fields already exist, this will skip creation.
    Run with:
      bench --site <site> execute library_management.patches.create_actual_structure_custom_fields.execute
    """
    doctype = "Salary Slip"

    # 1) Section break (heading) that will appear above the two numeric fields
    section_field = {
        "fieldname": "totals_section",
        "label": "Totals",
        "fieldtype": "Section Break",
        # place the section after both actual_structure tables (so the totals appear grouped)
        "insert_after": "actual_structure_deductions",
    }

    # 2) the numeric fields (we will insert them after the section we create above)
    fields = [
        {
            "fieldname": "actual_gross_pay",
            "label": "Actual Gross Pay",
            "fieldtype": "Currency",
            # will be adjusted to insert after totals_section below
            "insert_after": "totals_section",
            "read_only": 1,
            "hidden": 0,
            "default": 0
        },
        {
            "fieldname": "actual_total_deduction",
            "label": "Actual Total Deduction",
            "fieldtype": "Currency",
            "insert_after": "actual_gross_pay",  # place next to / under gross in the same section
            "read_only": 1,
            "hidden": 0,
            "default": 0
        }
    ]

    created = []
    skipped = []

    # create section break first
    try:
        exists_section = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": section_field["fieldname"]})
        if not exists_section:
            docdict = {
                "doctype": "Custom Field",
                "dt": doctype,
                "fieldname": section_field["fieldname"],
                "label": section_field["label"],
                "fieldtype": section_field["fieldtype"],
                "insert_after": section_field.get("insert_after") or "",
                # Section Break doesn't need options/precision
            }
            cf = frappe.get_doc(docdict)
            cf.insert(ignore_permissions=True)
            created.append(section_field["fieldname"])
        else:
            skipped.append(section_field["fieldname"])
    except Exception:
        frappe.log_error(frappe.get_traceback(), "create_actual_structure_custom_fields (section) failed")
        # continue to attempt numeric fields — but note the error in logs

    # now create the currency fields (idempotent)
    for f in fields:
        # check by (dt, fieldname)
        exists = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": f["fieldname"]})
        if exists:
            skipped.append(f["fieldname"])
            continue

        docdict = {
            "doctype": "Custom Field",
            "dt": doctype,
            "fieldname": f["fieldname"],
            "label": f["label"],
            "fieldtype": f["fieldtype"],
            # ensure we insert after the totals_section so the heading appears above both fields
            "insert_after": f.get("insert_after") or "totals_section",
            "read_only": 1 if f.get("read_only") else 0,
            "hidden": 1 if f.get("hidden") else 0,
            "default": flt(f.get("default", 0)) if f.get("fieldtype") in ("Currency", "Float", "Int") else (f.get("default") or "")
        }

        # optional extras that are common for Currency
        if f["fieldtype"] == "Currency":
            docdict["options"] = ""
            docdict["precision"] = 2

        try:
            cf = frappe.get_doc(docdict)
            cf.insert(ignore_permissions=True)
            created.append(f["fieldname"])
        except Exception as e:
            frappe.log_error(frappe.get_traceback(), "create_actual_structure_custom_fields failed")
            frappe.throw(_("Failed to create custom field {0}: {1}").format(f["fieldname"], e))

    # clear relevant caches so UI shows the fields
    try:
        frappe.clear_cache(doctype=doctype)
    except Exception:
        pass

    frappe.db.commit()

    frappe.msgprint(
        _("Custom fields created: {0}. Skipped (already exist): {1}").format(
            ", ".join(created) if created else "none", ", ".join(skipped) if skipped else "none"
        )
    )
