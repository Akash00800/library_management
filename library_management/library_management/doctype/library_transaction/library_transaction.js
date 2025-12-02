frappe.call({
    method: "frappe.client.get_list",
    args: {
        doctype: "Library Transaction",
        fields: ["type", "date"],
        limit_page_length: 1000,
    },
    callback: function(r) {
        if (r.message) {
            let data = r.message;

            // Process data: e.g., count number of issues and returns by date

            let chart_data = {
                labels: [],  // dates
                datasets: [
                    {name: "Issues", values: []},
                    {name: "Returns", values: []}
                ]
            };

            // Example: aggregate counts by date (you can customize this logic)
            let date_counts = {};
            data.forEach(trx => {
                let dt = trx.date;
                if (!date_counts[dt]) date_counts[dt] = {issue: 0, return: 0};
                if (trx.type === "Issue") date_counts[dt].issue++;
                else if (trx.type === "Return") date_counts[dt].return++;
            });

            // Prepare labels and values arrays
            chart_data.labels = Object.keys(date_counts);
            chart_data.datasets[0].values = chart_data.labels.map(d => date_counts[d].issue);
            chart_data.datasets[1].values = chart_data.labels.map(d => date_counts[d].return);

            // Create the chart
            new frappe.Chart("#chart-container", {
                title: "Library Transactions Over Time",
                data: chart_data,
                type: 'line', // or bar, pie, etc.
                height: 250,
                colors: ['#7cd6fd', '#743ee2']
            });
        }
    }
});
