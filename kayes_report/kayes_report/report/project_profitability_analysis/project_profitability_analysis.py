# Copyright (c) 2026, Mohamed Elyamany
# For license information, please see license.txt

import frappe
from frappe import _, qb
from frappe.query_builder import Criterion
from frappe.utils import cstr, flt

from erpnext.accounts.report.trial_balance.trial_balance import validate_filters


def execute(filters=None):
	filters = filters or {}
	validate_filters(filters)

	columns = get_columns()
	data = get_data(filters)
	chart = get_chart_data(data)
	report_summary = get_report_summary(data)

	return columns, data, None, chart, report_summary

def get_columns():
	return [
		{
			"fieldname": "project",
			"label": _("Project ID"),
			"fieldtype": "Link",
			"options": "Project",
			"width": 160,
		},
		{
			"fieldname": "project_name",
			"label": _("Project Name"),
			"fieldtype": "Data",
			"width": 260,
		},
		{
			"fieldname": "project_type",
			"label": _("Project Type"),
			"fieldtype": "Data",
			"width": 140,
		},
		{
			"fieldname": "customer",
			"label": _("Customer"),
			"fieldtype": "Link",
			"options": "Customer",
			"width": 180,
		},
		{
			"fieldname": "currency",
			"label": _("Currency"),
			"fieldtype": "Link",
			"options": "Currency",
			"hidden": 1,
		},
		{
			"fieldname": "income",
			"label": _("Income"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "cogs",
			"label": _("COGS"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "indirect_expenses",
			"label": _("Indirect Expenses"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 160,
		},
		{
			"fieldname": "gross_profit",
			"label": _("Gross Profit"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "total_expenses",
			"label": _("Total Expenses"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 150,
		},
		{
			"fieldname": "net_profit",
			"label": _("Net Profit"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 140,
		},
		{
			"fieldname": "profit_percent",
			"label": _("Profit Percentage %"),
			"fieldtype": "Percent",
			"width": 140,
		},
		{
			"fieldname": "account",
			"label": _("Account"),
			"fieldtype": "Link",
			"options": "Account",
			"hidden": 1,
		},
		{
			"fieldname": "parent",
			"label": _("Parent"),
			"fieldtype": "Data",
			"hidden": 1,
		},
		{
			"fieldname": "indent",
			"label": _("Indent"),
			"fieldtype": "Int",
			"hidden": 1,
		},
		{
			"fieldname": "row_type",
			"label": _("Row Type"),
			"fieldtype": "Data",
			"hidden": 1,
		},
		{
			"fieldname": "hidden_row",
			"label": _("Hidden Row"),
			"fieldtype": "Int",
			"hidden": 1,
		},
		{
			"fieldname": "is_total",
			"label": _("Is Total"),
			"fieldtype": "Int",
			"hidden": 1,
		},
	]


def get_data(filters):
	all_projects = frappe.get_all(
		"Project",
		fields=["name", "project_name", "project_type", "customer"],
		filters={"company": filters.get("company")},
		order_by="name",
	)

	if not all_projects:
		return []

	project_meta = {d.name: d for d in all_projects}
	all_project_names = [d.name for d in all_projects]

	gl_entries_by_project = {}
	set_gl_entries_by_project(
		filters.get("company"),
		filters.get("from_date"),
		filters.get("to_date"),
		"project",
		gl_entries_by_project,
		ignore_closing_entries=not flt(filters.get("with_period_closing_entry")),
		project_names=all_project_names,
	)

	cogs_ranges = get_cogs_ranges()
	company_currency = frappe.get_cached_value("Company", filters.get("company"), "default_currency")

	if filters.get("show_zero_values"):
		project_names = all_project_names
	else:
		project_names = sorted(gl_entries_by_project.keys())

	data = []
	total_income = 0.0
	total_cogs = 0.0
	total_indirect = 0.0

	for project in project_names:
		meta = project_meta.get(project)
		if not meta:
			continue

		income = 0.0
		cogs = 0.0
		indirect = 0.0

		cogs_accounts = {}
		indirect_accounts = {}

		for entry in gl_entries_by_project.get(project, []):
			if cstr(entry.is_opening) == "Yes":
				continue

			if entry.type == "Income":
				income += flt(entry.credit) - flt(entry.debit)

			elif entry.type == "Expense":
				expense_value = flt(entry.debit) - flt(entry.credit)

				if is_cogs_account(entry.account_lft, entry.account_rgt, entry.account_type, cogs_ranges):
					cogs += expense_value
					if entry.account:
						cogs_accounts.setdefault(
							entry.account,
							{
								"account": entry.account,
								"account_name": entry.account_name or entry.account,
								"amount": 0.0,
							},
						)
						cogs_accounts[entry.account]["amount"] += expense_value
				else:
					indirect += expense_value
					if entry.account:
						indirect_accounts.setdefault(
							entry.account,
							{
								"account": entry.account,
								"account_name": entry.account_name or entry.account,
								"amount": 0.0,
							},
						)
						indirect_accounts[entry.account]["amount"] += expense_value

		total_expenses = cogs + indirect
		gross_profit = income - cogs
		net_profit = income - total_expenses
		profit_percent = (net_profit / income * 100) if income else 0.0

		total_income += income
		total_cogs += cogs
		total_indirect += indirect

		prj_key = "PRJ::" + project
		tot_key = "TOT::" + project
		cogs_key = "COGS::" + project
		ind_key = "IND::" + project

		# Project row
		data.append({
			"project": project,
			"project_name": meta.project_name or project,
			"project_type": meta.project_type,
			"customer": meta.customer,
			"currency": company_currency,
			"income": flt(income, 3),
			"cogs": flt(cogs, 3),
			"indirect_expenses": flt(indirect, 3),
			"gross_profit": flt(gross_profit, 3),
			"total_expenses": flt(total_expenses, 3),
			"net_profit": flt(net_profit, 3),
			"profit_percent": flt(profit_percent, 2),
			"parent": None,
			"indent": 0,
			"row_type": "project",
			"hidden_row": 0,
			"node_key": prj_key,
		})

		# Total Expenses row
		data.append({
			"project": "",
			"project_name": _("Total Expenses"),
			"project_type": "",
			"customer": "",
			"currency": company_currency,
			"income": 0,
			"cogs": 0,
			"indirect_expenses": 0,
			"gross_profit": 0,
			"total_expenses": flt(total_expenses, 3),
			"net_profit": 0,
			"profit_percent": 0,
			"parent": prj_key,
			"indent": 1,
			"row_type": "total_expenses",
			"hidden_row": 0,
			"node_key": tot_key,
		})

		# COGS row
		data.append({
			"project": "",
			"project_name": _("COGS"),
			"project_type": "",
			"customer": "",
			"currency": company_currency,
			"income": 0,
			"cogs": flt(cogs, 3),
			"indirect_expenses": 0,
			"gross_profit": 0,
			"total_expenses": flt(cogs, 3),
			"net_profit": 0,
			"profit_percent": 0,
			"parent": tot_key,
			"indent": 2,
			"row_type": "cogs",
			"hidden_row": 1,
			"node_key": cogs_key,
		})

		for acc in sorted(cogs_accounts.values(), key=lambda x: x["account_name"]):
			data.append({
				"project": "",
				"project_name": acc["account_name"],
				"project_type": "",
				"customer": "",
				"currency": company_currency,
				"income": 0,
				"cogs": flt(acc["amount"], 3),
				"indirect_expenses": 0,
				"gross_profit": 0,
				"total_expenses": flt(acc["amount"], 3),
				"net_profit": 0,
				"profit_percent": 0,
				"account": acc["account"],
				"parent": cogs_key,
				"indent": 3,
				"row_type": "cogs_account",
				"hidden_row": 1,
			})

		# Indirect row
		data.append({
			"project": "",
			"project_name": _("Indirect Expenses"),
			"project_type": "",
			"customer": "",
			"currency": company_currency,
			"income": 0,
			"cogs": 0,
			"indirect_expenses": flt(indirect, 3),
			"gross_profit": 0,
			"total_expenses": flt(indirect, 3),
			"net_profit": 0,
			"profit_percent": 0,
			"parent": tot_key,
			"indent": 2,
			"row_type": "indirect",
			"hidden_row": 1,
			"node_key": ind_key,
		})

		for acc in sorted(indirect_accounts.values(), key=lambda x: x["account_name"]):
			data.append({
				"project": "",
				"project_name": acc["account_name"],
				"project_type": "",
				"customer": "",
				"currency": company_currency,
				"income": 0,
				"cogs": 0,
				"indirect_expenses": flt(acc["amount"], 3),
				"gross_profit": 0,
				"total_expenses": flt(acc["amount"], 3),
				"net_profit": 0,
				"profit_percent": 0,
				"account": acc["account"],
				"parent": ind_key,
				"indent": 3,
				"row_type": "indirect_account",
				"hidden_row": 1,
			})

	grand_total_expenses = total_cogs + total_indirect
	grand_gross_profit = total_income - total_cogs
	grand_net_profit = total_income - grand_total_expenses
	grand_profit_percent = (grand_net_profit / total_income * 100) if total_income else 0.0

	data.extend([
		{},
		{
			"project": "",
			"project_name": _("Grand Total"),
			"project_type": "",
			"customer": "",
			"currency": company_currency,
			"income": flt(total_income, 3),
			"cogs": flt(total_cogs, 3),
			"indirect_expenses": flt(total_indirect, 3),
			"gross_profit": flt(grand_gross_profit, 3),
			"total_expenses": flt(grand_total_expenses, 3),
			"net_profit": flt(grand_net_profit, 3),
			"profit_percent": flt(grand_profit_percent, 2),
			"parent": None,
			"indent": 0,
			"row_type": "grand_total",
			"hidden_row": 0,
			"is_total": 1,
		},
	])

	return data


def get_cogs_ranges():
	account = qb.DocType("Account")

	cogs_accounts = (
		qb.from_(account)
		.select(account.name, account.lft, account.rgt)
		.where(
			(account.root_type == "Expense")
			& (account.disabled == 0)
			& (account.account_type == "Cost of Goods Sold")
		)
		.run(as_dict=True)
	)

	ranges = []
	for row in cogs_accounts:
		if row.get("lft") is not None and row.get("rgt") is not None:
			ranges.append((row.lft, row.rgt))

	return ranges


def is_cogs_account(entry_lft, entry_rgt, account_type, cogs_ranges):
	if account_type == "Cost of Goods Sold":
		return True

	if entry_lft is None or entry_rgt is None:
		return False

	for lft, rgt in cogs_ranges:
		if entry_lft >= lft and entry_rgt <= rgt:
			return True

	return False


def set_gl_entries_by_project(
	company,
	from_date,
	to_date,
	based_on,
	gl_entries_by_project,
	ignore_closing_entries=False,
	project_names=None,
):
	gl = qb.DocType("GL Entry")
	acc = qb.DocType("Account")

	conditions = [
		gl.company.eq(company),
		gl[based_on].notnull(),
		gl.is_cancelled.eq(0),
	]

	if from_date and to_date:
		conditions.append(gl.posting_date.between(from_date, to_date))
	elif from_date and not to_date:
		conditions.append(gl.posting_date.gte(from_date))
	elif not from_date and to_date:
		conditions.append(gl.posting_date.lte(to_date))

	if ignore_closing_entries:
		conditions.append(gl.voucher_type.ne("Period Closing Voucher"))

	if project_names:
		conditions.append(gl[based_on].isin(project_names))

	gl_entries = (
		qb.from_(gl)
		.inner_join(acc)
		.on(gl.account == acc.name)
		.select(
			gl.posting_date,
			gl[based_on].as_("based_on"),
			gl.debit,
			gl.credit,
			gl.is_opening,
			acc.name.as_("account"),
			acc.account_name.as_("account_name"),
			acc.root_type.as_("type"),
			acc.account_type,
			acc.lft.as_("account_lft"),
			acc.rgt.as_("account_rgt"),
		)
		.where(Criterion.all(conditions))
		.orderby(gl[based_on], gl.posting_date)
		.run(as_dict=True)
	)

	for entry in gl_entries:
		gl_entries_by_project.setdefault(entry.based_on, []).append(entry)

	return gl_entries_by_project





def get_chart_data(data):
	# نأخذ فقط صفوف المشاريع الأساسية، ونستبعد صفوف الشجرة والإجمالي
	project_rows = [
		d for d in data
		if d
		and d.get("row_type") == "project"
		and d.get("project_name")
	]

	# أعلى 10 مشاريع حسب صافي الربح
	project_rows = sorted(
		project_rows,
		key=lambda x: flt(x.get("net_profit")),
		reverse=True
	)[:10]

	labels = [d.get("project_name") for d in project_rows]
	income = [flt(d.get("income")) for d in project_rows]
	total_expenses = [flt(d.get("total_expenses")) for d in project_rows]
	net_profit = [flt(d.get("net_profit")) for d in project_rows]

	return {
		"data": {
			"labels": labels,
			"datasets": [
				{
					"name": _("Income"),
					"values": income,
				},
				{
					"name": _("Total Expenses"),
					"values": total_expenses,
				},
				{
					"name": _("Net Profit"),
					"values": net_profit,
				},
			],
		},
		"type": "bar",
		"barOptions": {
			"stacked": 0
		},
		"colors": ["#5e64ff", "#ff5858", "#28a745"],
	}


def get_report_summary(data):
	project_rows = [
		d for d in data
		if d
		and d.get("row_type") == "project"
	]

	total_income = sum(flt(d.get("income")) for d in project_rows)
	total_cogs = sum(flt(d.get("cogs")) for d in project_rows)
	total_indirect = sum(flt(d.get("indirect_expenses")) for d in project_rows)
	total_expenses = sum(flt(d.get("total_expenses")) for d in project_rows)
	total_net_profit = sum(flt(d.get("net_profit")) for d in project_rows)

	currency = None
	for d in project_rows:
		if d.get("currency"):
			currency = d.get("currency")
			break

	profit_percent = (total_net_profit / total_income * 100) if total_income else 0

	return [
		{
			"value": total_income,
			"indicator": "Green" if total_income >= 0 else "Red",
			"label": _("Income"),
			"datatype": "Currency",
			"currency": currency,
		},
		{
			"value": total_expenses,
			"indicator": "Red" if total_expenses > 0 else "Green",
			"label": _("Expenses"),
			"datatype": "Currency",
			"currency": currency,
		},
		{
			"value": total_net_profit,
			"indicator": "Green" if total_net_profit >= 0 else "Red",
			"label": _("Profit"),
			"datatype": "Currency",
			"currency": currency,
		},
	]
