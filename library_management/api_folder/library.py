import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Count
from pypika.terms import Case

@frappe.whitelist()
def notify_library_member(member_name):
    frappe.msgprint(f"Reminder sent to {member_name}")

@frappe.whitelist()
def get_webpage_view_stats(start_date, end_date):
    WebPageView = DocType("Web Page View")

    count_all = Count('*').as_("count")
    case = Case().when(WebPageView.is_unique == "1", "1")
    count_is_unique = Count(case).as_("unique_count")

    result = (
        frappe.qb.from_(WebPageView)
        .select(WebPageView.path, count_all, count_is_unique)
        .where(WebPageView.creation.between(start_date, end_date))
        .groupby(WebPageView.path)
    ).run(as_dict=True)

    return result

@frappe.whitelist(allow_guest=False)  # Change to True if you want public API
def create_library_member(first_name, last_name, email_address, phone):
    """Create a new Library Member"""
    doc = frappe.get_doc({
        "doctype": "Library Member",
        "first_name": first_name,
        "last_name": last_name,
        "full_name": f"{first_name} {last_name}",
        "email_address": email_address,
        "phone": phone,  # Must include +country code
        
    })
    doc.insert()
    frappe.db.commit()

    # Return the created document's info
    return {
        "message": "Library member created successfully"
        
    }