// Copyright (c) 2025, Mohamed Elyamany and contributors
// For license information, please see license.txt

frappe.query_reports["invoices_but_not_delivered"] = {
	filters: [
                {
                        label: __("Company"),
                        fieldname: "company",
                        fieldtype: "Link",
                        options: "Company",
                        reqd: 1,
                        default: frappe.defaults.get_default("Company"),
                },
                {
                        label: __("As on Date"),
                        fieldname: "posting_date",
                        fieldtype: "Date",
                        reqd: 1,
                        default: frappe.datetime.get_today(),
                },
                {
                        label: __("Sales Invoice"),
                        fieldname: "sales_invoice",
                        fieldtype: "Link",
                        options: "Sales Invoice",
                },
        ],

};
