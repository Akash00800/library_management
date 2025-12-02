# apps/library_management/library_management/patches/v1_0/create_actual_structure_on_salary_slip.py
from __future__ import unicode_literals
import frappe
import traceback

def execute():
    """
    Idempotent patch: ensure Actual Structure child DocType exists with required fields,
    and add Custom Fields on Salary Slip to show Actual Structure (two tables) plus
    Actual Gross Pay and Actual Total Deduction fields laid out side-by-side under the tables.
    """
    try:
        frappe.reload_doc('core', 'doctype', 'custom_field')
        create_or_update_actual_structure_child()
        ensure_child_fields()
        create_layout_and_table_fields()
        frappe.db.commit()
        frappe.clear_cache(doctype="Salary Slip")
        frappe.msgprint("Patch completed: Actual Structure ensured on Salary Slip")
    except Exception:
        frappe.db.rollback()
        frappe.log_error(traceback.format_exc(), 'create_actual_structure_on_salary_slip failed')
        raise


def create_or_update_actual_structure_child():
    dt_name = "Actual Structure"
    try:
        ss_meta = frappe.get_meta('Salary Slip')
        module_name = getattr(ss_meta, 'module', frappe.local.site)
    except Exception:
        module_name = frappe.get_hooks().get('app_name') or 'Custom'

    fields_def = [
        {"fieldname": "salary_component", "label": "Component", "fieldtype": "Link", "options": "Salary Component", "reqd": 0},
        {"fieldname": "amount", "label": "Amount", "fieldtype": "Currency"},
        {"fieldname": "base", "label": "Base", "fieldtype": "Currency", "in_list_view": 1}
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
        # ensure missing fields exist
        meta = frappe.get_doc('DocType', dt_name)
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


def ensure_child_fields():
    dt_name = 'Actual Structure'
    if not frappe.db.exists('DocType', dt_name):
        frappe.throw("Child DocType not found: %s" % dt_name)

    meta = frappe.get_doc('DocType', dt_name)
    desired_order = [
        ('salary_component', 'Link', 'Salary Component'),
        ('amount', 'Currency', None),
        ('base', 'Currency', None),
    ]

    existing = {f.fieldname: f for f in meta.fields}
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
            if getattr(f, 'fieldtype', None) != ftype:
                f.fieldtype = ftype
                if fopts:
                    f.options = fopts
                changed = True
        else:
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


def create_layout_and_table_fields():
    """
    Create the Actual Structure section and the two custom Table fields (earnings & deductions)
    on Salary Slip, plus Actual Gross Pay and Actual Total Deduction arranged side-by-side.
    This function is idempotent and will update existing Custom Field records if necessary.
    """
    target = 'Salary Slip'
    anchor = 'earnings_and_deductions_tab'

    def upsert_cf(payload):
        # key unique id used by Custom Field doctype: dt-fieldname
        key = f"{payload['dt']}-{payload['fieldname']}"
        if frappe.db.exists('Custom Field', key):
            cf = frappe.get_doc('Custom Field', key)
            changed = False
            # update a small set of attributes if they differ (safe idempotent update)
            for k in ('label', 'insert_after', 'options', 'fieldtype', 'hidden', 'permlevel', 'read_only', 'precision'):
                if k in payload and getattr(cf, k, None) != payload.get(k):
                    setattr(cf, k, payload.get(k))
                    changed = True
            # also update default if provided
            if 'default' in payload and (getattr(cf, 'default', None) != str(payload.get('default'))):
                cf.default = str(payload.get('default') or "")
                changed = True
            if changed:
                cf.save(ignore_permissions=True)
                frappe.log('Updated Custom Field: %s' % key)
        else:
            frappe.get_doc(payload).insert(ignore_permissions=True)
            frappe.log('Created Custom Field: %s' % key)

    # Section: Actual Structure (anchor inside Earnings & Deductions tab)
    upsert_cf({
        'doctype': 'Custom Field', 'dt': target, 'fieldname': 'section_actual_structure',
        'label': 'Actual Structure', 'fieldtype': 'Section Break', 'insert_after': anchor,
        'permlevel': 0, 'hidden': 0
    })

    # left column break
    upsert_cf({
        'doctype': 'Custom Field', 'dt': target, 'fieldname': 'col_actual_structure_left',
        'label': 'Column Break', 'fieldtype': 'Column Break', 'insert_after': 'section_actual_structure',
        'permlevel': 0, 'hidden': 0
    })

    # Actual Structure earnings (top left) -> points to Actual Structure child table
    upsert_cf({
        'doctype': 'Custom Field', 'dt': target, 'fieldname': 'actual_structure_earnings',
        'label': 'Earnings', 'fieldtype': 'Table', 'insert_after': 'col_actual_structure_left',
        'options': 'Actual Structure', 'permlevel': 0, 'hidden': 0
    })

    # right column break (to allow a two-column layout)
    upsert_cf({
        'doctype': 'Custom Field', 'dt': target, 'fieldname': 'col_actual_structure_right',
        'label': 'Column Break', 'fieldtype': 'Column Break', 'insert_after': 'actual_structure_earnings',
        'permlevel': 0, 'hidden': 0
    })

    # Actual Structure deductions (top right)
    upsert_cf({
        'doctype': 'Custom Field', 'dt': target, 'fieldname': 'actual_structure_deductions',
        'label': 'Deductions', 'fieldtype': 'Table', 'insert_after': 'col_actual_structure_right',
        'options': 'Actual Structure', 'permlevel': 0, 'hidden': 0
    })

    # --- Actual Structure Totals (clean layout) ---
    # Section heading under the two Actual Structure tables
    upsert_cf({
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'section_actual_structure_totals',
        'label': 'Totals',
        'fieldtype': 'Section Break',
        'insert_after': 'actual_structure_deductions',
        'permlevel': 0,
        'hidden': 0
    })

    # left column for the gross field
    upsert_cf({
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'col_actual_structure_totals_left',
        'label': 'Column Break',
        'fieldtype': 'Column Break',
        'insert_after': 'section_actual_structure_totals',
        'permlevel': 0,
        'hidden': 0
    })

    # Actual Gross Pay (left)
    upsert_cf({
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'actual_gross_pay',
        'label': 'Actual Gross Pay',
        'fieldtype': 'Currency',
        'insert_after': 'col_actual_structure_totals_left',
        'permlevel': 0,
        'hidden': 0,
        'read_only': 1,
        'precision': 2,
        'default': 0
    })

    # right column for the deduction field
    upsert_cf({
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'col_actual_structure_totals_right',
        'label': 'Column Break',
        'fieldtype': 'Column Break',
        'insert_after': 'actual_gross_pay',
        'permlevel': 0,
        'hidden': 0
    })

    # Actual Total Deduction (right)
    upsert_cf({
        'doctype': 'Custom Field',
        'dt': target,
        'fieldname': 'actual_total_deduction',
        'label': 'Actual Total Deduction',
        'fieldtype': 'Currency',
        'insert_after': 'col_actual_structure_totals_right',
        'permlevel': 0,
        'hidden': 0,
        'read_only': 1,
        'precision': 2,
        'default': 0
    })

    # commit and log
    frappe.db.commit()
    frappe.log('Layout + Actual Structure table & totals fields created/updated on %s' % target)
