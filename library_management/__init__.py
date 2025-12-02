import frappe

# Correct imports for ERPNext v15 + HRMS
from hrms.hr.doctype.interview.interview import Interview
from hrms.hr.doctype.interview_feedback.interview_feedback import InterviewFeedback

# Import your custom methods
# Trigger your custom patches automatically when the module is imported
from library_management.custom import stock_entry_patch
from library_management.custom import interview, interview_feedback

# Monkey patching: override internal methods
Interview.reschedule_interview = interview.reschedule_interview
InterviewFeedback.calculate_average_rating = interview_feedback.calculate_average_score
