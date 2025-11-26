# Patch: add_actual_structure_to_salary_slip.py
# Path: your_app/patches/v1_0/add_actual_structure_to_salary_slip.py
# Paste this file into your custom app (replace `your_app` with your app package name)
# Then add the import path to your_app/patches.txt and run `bench --site <site> migrate`.

from __future__ import unicode_literals
import frappe
import traceback


def execute():
    """Patch entry point. Idempotent: safe to run multiple times."""
    try:
        frappe.reload_doc('core', 'doctype', 'custom_field')
        create_or_update_actual_structure_child()
        ensure_child_fields()
        create_layout_and_table_fields()
        frappe.db.commit()
        frappe.clear_cache(doctype="Salary Slip")
        frappe.msgprint("Patch completed: Actual Structure added to Salary Slip")
    except Exception:
        frappe.db.rollback()
        frappe.log_error(traceback.format_exc(), 'add_actual_structure_to_salary_slip failed')
        raise


# -------------------------
# Child DocType creation
# -------------------------

def create_or_update_actual_structure_child():
    dt_name = "Actual Structure"
    # determine module from Salary Slip's module so DOCTYPE belongs to correct app
    try:
        ss_meta = frappe.get_meta('Salary Slip')
        module_name = getattr(ss_meta, 'module', frappe.local.site)
    except Exception:
        module_name = frappe.get_hooks().get('app_name') or 'Custom'

    fields_def = [
        {"fieldname": "salary_component", "label": "Component", "fieldtype": "Link", "options": "Salary Component", "reqd": 0},
        {"fieldname": "amount", "label": "Amount", "fieldtype": "Currency"},
        {"fieldname": "abbr", "label": "Abbr", "fieldtype": "Data"},
        {"fieldname": "year_to_date", "label": "Year To Date", "fieldtype": "Currency"},
    ]

    if not frappe.db.exists('DocType', dt_name):
        dt = frappe.get_doc({
            'doctype': 'DocType',
            'name': dt_name,
            'module': module_name,
            'custom': 1,
            'istable': 1,
            'fields': fields_def,
            'permissions': [{"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1}],
        })
        dt.insert(ignore_permissions=True)
        frappe.db.commit()
        frappe.log("Created DocType: %s" % dt_name)
    else:
        # ensure fields exist on the child table
        meta = frappe.get_meta(dt_name)
        existing = {f.fieldname: f for f in meta.fields}
        added = False
        for f in fields_def:
            if f['fieldname'] not in existing:
                dt = frappe.get_doc('DocType', dt_name)
                dt.append('fields', f)
                dt.save(ignore_permissions=True)
                added = True
        if added:
            frappe.log('Added missing fields to %s' % dt_name)


# -------------------------
# Ensure child fields show in list view and order
# -------------------------

def ensure_child_fields():
    dt_name = 'Actual Structure'
    if not frappe.db.exists('DocType', dt_name):
        frappe.throw("Child DocType not found: %s" % dt_name)

    meta = frappe.get_doc('DocType', dt_name)
    # ensure fields exist and are visible in list view with desired order
    desired_order = [
        ('salary_component', 'Link', 'Salary Component'),
        ('amount', 'Currency', None),
        ('abbr', 'Data', None),
        ('year_to_date', 'Currency', None),
    ]

    existing = {f.fieldname: f for f in meta.fields}
    max_idx = max([getattr(f, 'idx', 0) or 0 for f in meta.fields] + [0])
    changed = False

    for i, (fname, ftype, fopts) in enumerate(desired_order, start=1):
        if fname in existing:
            f = existing[fname]
            if not getattr(f, 'in_list_view', 0):
                f.in_list_view = 1
                changed = True
            if getattr(f, 'idx', None) != i:
                f.idx = i
                changed = True
            # sync type/options if missing
            if getattr(f, 'fieldtype', None) != ftype:
                f.fieldtype = ftype
                if fopts:
                    f.options = fopts
                changed = True
        else:
            # add missing field
            fld = {
                'fieldname': fname,
                'label': fname.replace('_', ' ').title(),
                'fieldtype': ftype,
                'options': fopts or '',
                'in_list_view': 1,
                'idx': i,
            }
            meta.append('fields', fld)
            changed = True

    if changed:
        meta.save(ignore_permissions=True)
        frappe.db.commit()
        frappe.log('Updated Actual Structure fields (in_list_view and idx)')


# -------------------------
# Create layout: Section + two columns + two table fields
# -------------------------

def create_layout_and_table_fields():
    target = 'Salary Slip'
    # anchor tab
    anchor = 'earnings_and_deductions_tab'

    # helper to create/update custom field
    def upsert_cf(payload):
        key = f"{payload['dt']}-{payload['fieldname']}"
        if frappe.db.exists('Custom Field', key):
            cf = frappe.get_doc('Custom Field', key)
            changed = False
            for k, v in payload.items():
                if k in ('label', 'insert_after', 'options', 'fieldtype', 'hidden', 'permlevel') and getattr(cf, k, None) != v:
                    setattr(cf, k, v)
                    changed = True
            if changed:
                cf.save(ignore_permissions=True)
                frappe.log('Updated Custom Field: %s' % key)
        else:
            frappe.get_doc(payload).insert(ignore_permissions=True)
            frappe.log('Created Custom Field: %s' % key)

    # 1. Section Break
    sec = {
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'section_actual_structure',
        'label': 'Actual Structure',
        'fieldtype': 'Section Break',
        'insert_after': anchor,
        'permlevel': 0,
        'hidden': 0
    }
    upsert_cf(sec)

    # 2. Left Column Break
    col_left = {
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'col_actual_structure_left',
        'label': 'Column Break',
        'fieldtype': 'Column Break',
        'insert_after': 'section_actual_structure',
        'permlevel': 0,
        'hidden': 0
    }
    upsert_cf(col_left)

    # 3. Earnings table
    earnings = {
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'actual_structure_earnings',
        'label': 'Earnings',
        'fieldtype': 'Table',
        'insert_after': 'col_actual_structure_left',
        'options': 'Actual Structure',
        'permlevel': 0,
        'hidden': 0
    }
    upsert_cf(earnings)

    # 4. Right Column Break
    col_right = {
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'col_actual_structure_right',
        'label': 'Column Break',
        'fieldtype': 'Column Break',
        'insert_after': 'actual_structure_earnings',
        'permlevel': 0,
        'hidden': 0
    }
    upsert_cf(col_right)

    # 5. Deductions table
    deductions = {
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'actual_structure_deductions',
        'label': 'Deductions',
        'fieldtype': 'Table',
        'insert_after': 'col_actual_structure_right',
        'options': 'Actual Structure',
        'permlevel': 0,
        'hidden': 0
    }
    upsert_cf(deductions)

    frappe.db.commit()
    frappe.log('Layout + table fields created/updated on %s' % target)


# End of patch
