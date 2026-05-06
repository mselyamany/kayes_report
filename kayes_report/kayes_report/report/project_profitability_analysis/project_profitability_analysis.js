// Copyright (c) 2026, Mohamed Elyamany
// For license information, please see license.txt

frappe.query_reports["Project Profitability Analysis"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "fiscal_year",
			label: __("Fiscal Year"),
			fieldtype: "Link",
			options: "Fiscal Year",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today()),
			reqd: 1,
			on_change: function (query_report) {
				const fiscal_year = query_report.get_values().fiscal_year;
				if (!fiscal_year) return;

				frappe.model.with_doc("Fiscal Year", fiscal_year, function () {
					const fy = frappe.model.get_doc("Fiscal Year", fiscal_year);
					frappe.query_report.set_filter_value({
						from_date: fy.year_start_date,
						to_date: fy.year_end_date,
					});
				});
			},
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today(), true)[1],
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today(), true)[2],
			reqd: 1,
		},
	],

	formatter: function (value, row, column, data, default_formatter) {
		if (!data) {
			return default_formatter(value, row, column, data);
		}

		if (column.fieldname === "project_name") {
			column.is_tree = true;
		}

		const detail_rows = [
			"total_expenses",
			"cogs",
			"indirect",
			"cogs_account",
			"indirect_account",
		];

		if (detail_rows.includes(data.row_type)) {
			if (column.fieldname === "project_name") {
				value = default_formatter(value, row, column, data);

				if (data.row_type === "total_expenses") {
					value = `<span style="font-weight:600">${value}</span>`;
				}

				// اسم الحساب كرابط
				if (
					["cogs_account", "indirect_account"].includes(data.row_type) &&
					data.account &&
					data.project_name
				) {
					value = `<a href="/app/account/${encodeURIComponent(data.account)}">${frappe.utils.escape_html(data.project_name)}</a>`;
				}

				return value;
			}

			if (column.fieldname === "total_expenses") {
				return default_formatter(value, row, column, data);
			}

			if (
				(column.fieldname === "cogs" && ["cogs", "cogs_account"].includes(data.row_type)) ||
				(column.fieldname === "indirect_expenses" &&
					["indirect", "indirect_account"].includes(data.row_type))
			) {
				return default_formatter(value, row, column, data);
			}

			return "";
		}

		value = default_formatter(value, row, column, data);

		if (data.row_type === "project" && column.fieldname === "project_name") {
			value = `<span style="font-weight:600">${value}</span>`;
		}

		if (data.is_total) {
			value = `<span style="font-weight:700">${value}</span>`;
		}

		if (column.fieldname === "net_profit" && data.net_profit < 0) {
			value = `<span class="text-danger" style="font-weight:600">${value}</span>`;
		}

		if (column.fieldname === "profit_percent" && data.profit_percent < 0) {
			value = `<span class="text-danger" style="font-weight:600">${value}</span>`;
		}

		return value;
	},

	tree: true,
	name_field: "project_name",
	parent_field: "parent",
	initial_depth: 0,

	onload: function (report) {
		report.page.wrapper.on("render-complete", function () {
			frappe.query_reports["Project Profitability Analysis"].hide_hidden_rows(report);
			frappe.query_reports["Project Profitability Analysis"].bind_toggle_click(report);
		});
	},

	hide_hidden_rows: function (report) {
		const dt = report.datatable;
		if (!dt || !dt.rowmanager) return;

		(report.data || []).forEach((d, idx) => {
			if (d && d.hidden_row) {
				try {
					dt.rowmanager.hideRow(idx);
				} catch (e) {}
			}
		});
	},

	bind_toggle_click: function (report) {
		const dt = report.datatable;
		if (!dt) return;

		if (dt.__project_profitability_bind_done) return;
		dt.__project_profitability_bind_done = true;

		dt.on("rowClick", (row) => {
			const data = report.data || [];
			const rowIndex = row && row.rowIndex;
			const current_row = data[rowIndex];

			if (!current_row) return;

			if (!["total_expenses", "cogs", "indirect"].includes(current_row.row_type)) return;

			frappe.query_reports["Project Profitability Analysis"].toggle_children(report, rowIndex);
		});
	},

	toggle_children: function (report, parentIndex) {
		const dt = report.datatable;
		const data = report.data || [];
		const parentRow = data[parentIndex];

		if (!dt || !dt.rowmanager || !parentRow) return;

		const children = [];

		for (let i = parentIndex + 1; i < data.length; i++) {
			if ((data[i] && data[i].indent) <= parentRow.indent) break;
			children.push(i);
		}

		if (!children.length) return;

		let firstHidden = false;
		try {
			firstHidden = dt.rowmanager.isRowHidden(children[0]);
		} catch (e) {
			firstHidden = false;
		}

		if (firstHidden) {
			children.forEach((i) => {
				try {
					dt.rowmanager.showRow(i);
				} catch (e) {}
			});
		} else {
			children.forEach((i) => {
				if (data[i] && data[i].hidden_row) {
					try {
						dt.rowmanager.hideRow(i);
					} catch (e) {}
				}
			});
		}
	},
};
