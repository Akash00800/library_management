import frappe
from frappe import _
from frappe.utils import today

def get_context(context):
    context.title = _("Real-time Chart")
    context.chart_data = get_chart_data()

def get_chart_data():
    """
    Returns chart data for the last 7 days of Library Transactions
    """
    data = frappe.db.sql("""
        SELECT 
            DATE(transaction_date) as date,
            COUNT(name) as total
        FROM `tabLibrary Transaction`
        WHERE transaction_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        GROUP BY DATE(transaction_date)
        ORDER BY date ASC
    """, as_dict=True)

    labels = [row.date.strftime("%Y-%m-%d") for row in data]
    values = [row.total for row in data]

    return {
        "labels": labels,
        "datasets": [
            {
                "name": "Transactions",
                "values": values
            }
        ],
        "type": "line"
    }

@frappe.whitelist()
def send_realtime_update():
    """
    Publishes the latest chart data to all connected clients
    """
    new_data = get_chart_data()
    frappe.publish_realtime(
        event="update_chart",
        message=new_data,
        after_commit=True
    )
    return "Realtime update sent"


