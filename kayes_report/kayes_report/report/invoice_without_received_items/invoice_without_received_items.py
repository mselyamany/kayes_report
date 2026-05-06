# Copyright (c) 2025, Mohamed Elyamany and contributors
# For license information, please see license.txt

# import frappe


import frappe
from frappe import _

def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    return [
        {"fieldname": "name", "label": _("Purchase Order"), "fieldtype": "Data", "width": 360},

        {"fieldname": "transaction_date", "label": _("Date"), "fieldtype": "Date", "width": 110},
        {"fieldname": "supplier_name", "label": _("Supplier"), "fieldtype": "Data", "width": 240},
        {"fieldname": "project", "label": _("Project"), "fieldtype": "Link", "options": "Project", "width": 160},

        {"fieldname": "ordered_qty", "label": _("Ordered"), "fieldtype": "Float", "width": 95},
        {"fieldname": "billed_qty", "label": _("Billed"), "fieldtype": "Float", "width": 110},
        {"fieldname": "received_qty", "label": _("Received"), "fieldtype": "Float", "width": 95},
        {"fieldname": "pending_received_qty", "label": _("Pending"), "fieldtype": "Float", "width": 95},
    ]


def get_data(filters):
    company = filters.get("company")
    supplier = filters.get("supplier")
    project = filters.get("project")
    from_date = filters.get("from_date") or filters.get("dt_from")
    to_date = filters.get("to_date") or filters.get("dt_to")

    conditions = ["po.docstatus = 1"]
    values = {}

    if company:
        conditions.append("po.company = %(company)s")
        values["company"] = company

    if supplier:
        conditions.append("po.supplier = %(supplier)s")
        values["supplier"] = supplier

    if project:
        conditions.append("po.project = %(project)s")
        values["project"] = project

    if from_date and to_date:
        conditions.append("po.transaction_date BETWEEN %(from_date)s AND %(to_date)s")
        values["from_date"] = from_date
        values["to_date"] = to_date
    elif from_date:
        conditions.append("po.transaction_date >= %(from_date)s")
        values["from_date"] = from_date
    elif to_date:
        conditions.append("po.transaction_date <= %(to_date)s")
        values["to_date"] = to_date

    # تسريع: لازم يكون فيه فوترة على الأقل (قد لا يكون دقيق بسبب المرتجع)
    conditions.append("IFNULL(po.per_billed, 0) > 0")

    where_clause = " AND ".join(conditions)

    # ✅ Net billed per PO Item = Invoice - Return
    billed_subquery = """
        SELECT
            COALESCE(pii.po_detail, orig_pii.po_detail) AS po_item,
            SUM(
                CASE
                    WHEN IFNULL(pi.is_return, 0) = 1 THEN -ABS(pii.qty)
                    ELSE ABS(pii.qty)
                END
            ) AS billed_qty
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        LEFT JOIN `tabPurchase Invoice Item` orig_pii ON orig_pii.name = pii.purchase_invoice_item
        WHERE
            pi.docstatus = 1
            AND ABS(pii.qty) > 0
            AND COALESCE(pii.po_detail, orig_pii.po_detail) IS NOT NULL
            AND COALESCE(pii.po_detail, orig_pii.po_detail) != ''
        GROUP BY COALESCE(pii.po_detail, orig_pii.po_detail)
    """

    # ✅ Item-wise rows (Stock items only)
    rows = frappe.db.sql(f"""
        SELECT
            po.name AS po_name,
            po.supplier_name,
            po.transaction_date,
            po.project,

            poi.idx,
            poi.item_code,
            poi.item_name,
            poi.qty AS ordered_qty,
            IFNULL(poi.received_qty, 0) AS received_qty,
            IFNULL(inv.billed_qty, 0) AS billed_qty
        FROM `tabPurchase Order` po
        INNER JOIN `tabPurchase Order Item` poi ON poi.parent = po.name
        INNER JOIN `tabItem` it ON it.name = poi.item_code
        LEFT JOIN ({billed_subquery}) inv ON inv.po_item = poi.name
        WHERE
            {where_clause}
            AND IFNULL(it.is_stock_item, 0) = 1
        ORDER BY po.name, poi.idx
    """, values, as_dict=True)

    grouped = {}
    for r in rows:
        grouped.setdefault(r["po_name"], []).append(r)

    data = []

    # Totals (parents only)
    total_ordered = 0.0
    total_billed = 0.0
    total_received = 0.0
    total_pending = 0.0

    for po, items in grouped.items():
        ordered_total = sum((i["ordered_qty"] or 0) for i in items)
        received_total = sum((i["received_qty"] or 0) for i in items)
        billed_total = sum((i["billed_qty"] or 0) for i in items)
        pending_total = ordered_total - received_total

        # لازم صافي الفوترة > 0
        if billed_total <= 0:
            continue

        # لو استلم كله لا يظهر
        if received_total >= ordered_total:
            continue

        first = items[0]

        # Parent row
        data.append({
            "name": po,
            "po": po,
            "supplier_name": first["supplier_name"],
            "transaction_date": first["transaction_date"],
            "project": first["project"],

            "ordered_qty": float(ordered_total or 0),
            "billed_qty": float(billed_total or 0),
            "received_qty": float(received_total or 0),
            "pending_received_qty": float(pending_total or 0),

            "indent": 0,
            "is_group": 1,
        })

        total_ordered += float(ordered_total or 0)
        total_billed += float(billed_total or 0)
        total_received += float(received_total or 0)
        total_pending += float(pending_total or 0)

        # Children rows
        for i in items:
            item_pending = (i["ordered_qty"] or 0) - (i["received_qty"] or 0)

            data.append({
                "name": f"{i['item_code']}: {i['item_name']}",

                "po": "",
                "supplier_name": "",
                "transaction_date": "",
                "project": "",

                "ordered_qty": float(i["ordered_qty"] or 0),
                "billed_qty": float(i["billed_qty"] or 0),
                "received_qty": float(i["received_qty"] or 0),
                "pending_received_qty": float(item_pending or 0),

                "indent": 1,
                "is_group": 0,
                "is_child": 1,
            })

    # Total row (manual)
    data.append({
        "name": _("Total"),
        "po": "",
        "supplier_name": "",
        "transaction_date": "",
        "project": "",

        "ordered_qty": float(total_ordered),
        "billed_qty": float(total_billed),
        "received_qty": float(total_received),
        "pending_received_qty": float(total_pending),

        "indent": 0,
        "is_group": 0,
        "is_total": 1,
    })

    return data

