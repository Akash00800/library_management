# library_management/library_management/salary_helpers.py
from __future__ import unicode_literals
import frappe
from frappe import _

def populate_actual_structure_from_salary_structure(doc, method=None):
    """
    Server-side helper for Salary Slip.
    Behavior:
    - If doc.salary_structure is set, use it.
    - Otherwise attempt to find a Salary Structure assigned to the employee (search patterns).
    - Read table rows from the salary structure (attempt to detect earnings/deductions tables).
    - Populate doc.actual_structure_earnings and doc.actual_structure_deductions (child tables).
    """
    if not doc.employee and not doc.salary_structure:
        # nothing to do
        return

    ss_name = None
    # 1) If salary_structure is already selected on the Salary Slip, use it
    if doc.salary_structure:
        ss_name = doc.salary_structure
    else:
        # 2) Try common places to find employee's salary structure
        # a) Salary Structure records linked to employee
        ss = frappe.get_all("Salary Structure", filters={"employee": doc.employee}, order_by="modified desc", limit_page_length=1)
        if ss:
            ss_name = ss[0].name
        else:
            # b) Some sites use Salary Structure Assignment or Salary Structure Assignment doctype
            ss2 = frappe.get_all("Salary Structure Assignment", filters={"employee": doc.employee}, order_by="modified desc", limit_page_length=1)
            if ss2:
                # many implementations store the Salary Structure name in field 'salary_structure'
                try:
                    ass = frappe.get_doc("Salary Structure Assignment", ss2[0].name)
                    ss_name = ass.get("salary_structure") or ass.get("structure")
                except Exception:
                    ss_name = None

            # c) Try Employee doc itself (custom field `salary_structure`)
            if not ss_name:
                try:
                    emp = frappe.get_doc("Employee", doc.employee)
                    ss_name = getattr(emp, "salary_structure", None) or getattr(emp, "default_salary_structure", None)
                except Exception:
                    ss_name = None

    if not ss_name:
        # nothing found — skip quietly
        return

    # fetch Salary Structure doc (if it exists)
    try:
        ss_doc = frappe.get_doc("Salary Structure", ss_name)
    except frappe.DoesNotExistError:
        # nothing to do
        return

    # Helper: find candidate table fields on salary structure
    table_fields = [f for f in ss_doc.meta.fields if f.fieldtype == "Table"]
    # Map table_name -> rows
    table_map = {}
    for tf in table_fields:
        rows = ss_doc.get(tf.fieldname) or []
        table_map[tf.fieldname] = rows

    # Heuristics: identify earnings and deductions tables
    earnings_table = None
    deductions_table = None
    # prefer explicit names
    for name in table_map:
        lname = (name or "").lower()
        if "earn" in lname:
            earnings_table = name
        if "deduct" in lname or "deduction" in lname:
            deductions_table = name

    # fallback: if only 1 table, assume first is earnings (and none for deductions)
    names = list(table_map.keys())
    if not earnings_table and names:
        earnings_table = names[0]
    # fallback second table to deductions
    if not deductions_table and len(names) >= 2:
        deductions_table = names[1]

    # Clear existing actual_structure child rows (we will repopulate)
    # Use safe keys in case your custom fields have different names; adjust if needed
    if hasattr(doc, "actual_structure_earnings"):
        doc.set("actual_structure_earnings", [])
    if hasattr(doc, "actual_structure_deductions"):
        doc.set("actual_structure_deductions", [])

    def extract_row_values(row):
        """Return (component, amount, abbr, ytd) based on common possible field names."""
        # Common field names seen in different setups
        component = row.get("salary_component") or row.get("component") or row.get("component_name") or row.get("salary_component_name")
        # amount fields
        amount = None
        for key in ("amount", "default_amount", "salary_amount", "amount_amount", "value"):
            if key in row:
                amount = row.get(key)
                if amount is not None:
                    break
        abbr = row.get("abbr") or row.get("abbreviation") or row.get("short_name")
        ytd = None
        for key in ("year_to_date", "ytd", "year_to_date_amount"):
            if key in row:
                ytd = row.get(key)
                break
        return component, amount, abbr, ytd

    # Populate earnings
    if earnings_table:
        for r in table_map.get(earnings_table, []):
            comp, amt, ab, ytd = extract_row_values(r)
            # append to Salary Slip child table Actual Structure (Earnings)
            # fieldname of the child table rows on Salary Slip is actual_structure_earnings
            # and child's fields are salary_component, amount, abbr, year_to_date
            if comp is None and amt is None:
                # skip empty rows
                continue
            doc.append("actual_structure_earnings", {
                "salary_component": comp,
                "amount": amt or 0.0,
                "abbr": ab or "",
                "year_to_date": ytd or 0.0
            })

    # Populate deductions
    if deductions_table:
        for r in table_map.get(deductions_table, []):
            comp, amt, ab, ytd = extract_row_values(r)
            if comp is None and amt is None:
                continue
            doc.append("actual_structure_deductions", {
                "salary_component": comp,
                "amount": amt or 0.0,
                "abbr": ab or "",
                "year_to_date": ytd or 0.0
            })

    # if Salary Slip has salary_structure field empty, set it from ss_name so it's saved
    if not doc.salary_structure:
        doc.salary_structure = ss_name
