import frappe

def calculate_average_score(self):
    """
    Custom logic to calculate average rating for InterviewFeedback.
    This will replace the core InterviewFeedback.calculate_average_rating method.
    """
    # Example: simple message to show patch works
    frappe.msgprint(f"Calculating custom average rating for {self.name}")

    # You can implement your own calculation here
    total = 0
    count = 0
    for rating in getattr(self, "ratings", []):
        total += rating
        count += 1

    self.average_rating = total / count if count else 0
    return self.average_rating
