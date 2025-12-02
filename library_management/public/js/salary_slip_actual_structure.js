// apps/library_management/library_management/public/js/salary_slip_actual_structure.js
console.log('salary_slip_actual_structure.js loaded');

(function() {
    frappe.ui.form.on('Salary Slip', {
        refresh: function(frm) {
            // optional: auto-run if employee already set (useful when opening existing doc)
            if (frm.doc.employee && frm.doc.salary_structure && (!frm.doc.actual_structure_earnings || !frm.doc.actual_structure_earnings.length)) {
                _wait_for_earnings_then_preview(frm);
            }
        },
        employee: function(frm) {
            console.log('employee handler fired', frm.doc && frm.doc.employee);
            if (!frm.doc.employee) return;
            _set_structure_then_preview(frm);
        },
        salary_structure: function(frm) {
            console.log('salary_structure handler fired', frm.doc && frm.doc.salary_structure);
            if (!frm.doc.salary_structure) {
                frm.clear_table('actual_structure_earnings');
                frm.clear_table('actual_structure_deductions');
                frm.refresh_fields();
                return;
            }
            // When salary_structure changes, ensure server recalculation happens
            _wait_for_earnings_then_preview(frm);
        }
    });

    function _set_structure_then_preview(frm) {
        // fetch assignment or employee-default structure
        frappe.db.get_value('Salary Structure Assignment', {
            'employee': frm.doc.employee,
            'is_active': 1
        }, 'salary_structure').then(function(r) {
            const ss = r && r.message && r.message.salary_structure;
            if (ss) {
                frm.set_value('salary_structure', ss).then(function() {
                    // trigger server recalculation
                    _trigger_server_populate_then_preview(frm);
                });
            } else {
                frappe.db.get_value('Employee', frm.doc.employee, 'salary_structure').then(function(r2) {
                    const emp_ss = r2 && r2.message && r2.message.salary_structure;
                    if (emp_ss) {
                        frm.set_value('salary_structure', emp_ss).then(function() {
                            _trigger_server_populate_then_preview(frm);
                        });
                    } else {
                        frm.set_value('salary_structure', null);
                        frm.clear_table('actual_structure_earnings');
                        frm.clear_table('actual_structure_deductions');
                        frm.refresh_fields();
                    }
                });
            }
        }).catch(function(err){
            console && console.error('Error fetching salary structure assignment', err);
        });
    }

    function _trigger_server_populate_then_preview(frm) {
        // call ERPNext server method that populates earnings/deductions on Salary Slip
        // this is the same method ERPNext uses on the server; calling it ensures `frm.doc.earnings` is filled
        console.log('calling server: get_emp_and_working_day_details');
        frm.call('get_emp_and_working_day_details')
        .then(function() {
            // server finished — now wait for client doc.earnings to be populated, then preview
            _wait_for_earnings_then_preview(frm);
        })
        .catch(function(err){
            console && console.error('Error calling get_emp_and_working_day_details', err);
            // still attempt preview (fallback)
            _wait_for_earnings_then_preview(frm);
        });
    }

    function _wait_for_earnings_then_preview(frm) {
        console.log('_wait_for_earnings_then_preview started');
        const interval_ms = 150;
        const max_attempts = 60; // ~9s
        let attempts = 0;
        const timer = setInterval(function() {
            attempts++;
            const len = (frm.doc.earnings && frm.doc.earnings.length) ? frm.doc.earnings.length : 0;
            console.log('waiting for earnings, attempt', attempts, 'earnings length', len);
            if (len || attempts >= max_attempts) {
                clearInterval(timer);
                // short extra delay to let client render finish
                setTimeout(function() { _fetch_and_fill_actual_structure(frm); }, 150);
            }
        }, interval_ms);
    }

    function _fetch_and_fill_actual_structure(frm) {
        console.log('_fetch_and_fill_actual_structure called — earnings length:', frm.doc.earnings && frm.doc.earnings.length);
        const payload = {
            doctype: 'Salary Slip',
            employee: frm.doc.employee || null,
            salary_structure: frm.doc.salary_structure || null,
            payment_days: frm.doc.payment_days || 0,
            total_working_days: frm.doc.total_working_days || 0,
            start_date: frm.doc.start_date || null,
            end_date: frm.doc.end_date || null,
            earnings: (frm.doc.earnings && frm.doc.earnings.length) ? frm.doc.earnings : [],
            deductions: (frm.doc.deductions && frm.doc.deductions.length) ? frm.doc.deductions : []
        };

        frappe.call({
            method: 'library_management.salary_helpers.get_actual_structure_preview',
            args: { doc: payload },
            freeze: true,
            freeze_message: 'Building Actual Structure preview...',
            callback: function(r) {
                if (!r || !r.message) return;
                if (r.message.error) {
                    frappe.msgprint({
                        title: 'Preview error',
                        message: 'Could not generate Actual Structure preview. See server logs.'
                    });
                    console && console.error('Preview error:', r.message.message);
                    return;
                }

                // use correct keys from Python API
                const actual = r.message.actual || {};

                // Fill actual_structure_earnings
                frm.clear_table('actual_structure_earnings');
                (actual.earnings || []).forEach(function(row) {
                    frm.add_child('actual_structure_earnings', {
                        salary_component: row.salary_component,
                        base: row.base,
                        amount: row.amount
                    });
                });

                // Fill actual_structure_deductions
                frm.clear_table('actual_structure_deductions');
                (actual.deductions || []).forEach(function(row) {
                    frm.add_child('actual_structure_deductions', {
                        salary_component: row.salary_component,
                        base: row.base,
                        amount: row.amount
                    });
                });

                // set Total Deduction (prorated) from preview response if provided
                if (r.message && typeof r.message.monthly_total_deduction !== "undefined") {
                    frm.set_value("total_deduction", r.message.monthly_total_deduction);
                }

                frm.refresh_fields();
                console.log('Actual Structure tables populated from preview');
            },
            error: function(err) {
                console && console.error('Server call failed', err);
            }
        });
    }

})();
