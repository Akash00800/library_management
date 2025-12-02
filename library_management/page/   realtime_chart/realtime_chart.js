frappe.pages['realtime_chart'].on_page_load = function(wrapper) {
    let page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Real-Time Chart',
        single_column: true
    });

    // Create chart container inside wrapper
    $(wrapper).html(`
        <div class="page">
            <div class="page-head">
                <h3>📊 Real-Time Chart</h3>
            </div>
            <div class="page-body">
                <div id="my-chart" style="height: 400px;"></div>
            </div>
        </div>
    `);

    // Fetch initial data from server
    frappe.call('path.to.get_chart_data').then(r => {
        let chart_data = r.message;

        // Create chart
        let chart = new frappe.Chart("#my-chart", {
            data: chart_data,
            type: 'line',
            height: 300
        });

        // Listen for realtime updates
        frappe.realtime.on('update_chart', (data) => {
            chart.update(data);
        });
    });
};
