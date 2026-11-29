"""Read-only Shopify reports. All remote requests use the configured tunnel."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from shopify_tool import ToolError


META = """{shop{name currencyCode ianaTimezone} currentAppInstallation{accessScopes{handle}}}"""
ORDERS = """query DashboardOrders($filter:String!,$cursor:String) {
 orders(first:35,after:$cursor,query:$filter,sortKey:CREATED_AT){
 pageInfo{hasNextPage endCursor} nodes{
 id name createdAt test cancelledAt cancelReason displayFinancialStatus displayFulfillmentStatus
 sourceName attribution{displayName}
 customerJourneySummary{ready lastVisit{source referrerUrl utmParameters{source medium campaign}}}
 totalPriceSet{shopMoney{amount currencyCode}} totalReceivedSet{shopMoney{amount}}
 totalRefundedSet{shopMoney{amount}} totalOutstandingSet{shopMoney{amount}}
 transactions(first:100){id}
 }}}"""
BALANCE = """query DashboardFees($filter:String!,$cursor:String) {
 shopifyPaymentsAccount{balanceTransactions(first:150,after:$cursor,query:$filter,hideTransfers:true){
 pageInfo{hasNextPage endCursor} nodes{id type test associatedOrder{id} sourceOrderTransactionId
 adjustmentsOrders{orderTransactionId amount{amount currencyCode} net{amount currencyCode}}
 amount{amount currencyCode} net{amount currencyCode}
 }}}}"""
CAMPAIGNS = """query DashboardCampaigns($total:String!,$detail:String!){
 total:shopifyqlQuery(query:$total){tableData{rows} parseErrors}
 detail:shopifyqlQuery(query:$detail){tableData{rows} parseErrors}
}"""
UTC = timezone.utc
ZERO = Decimal(0)
INCOME = {"CHARGE", "SHOP_CASH_CREDIT"}
REFUNDS = {"REFUND", "SHOP_CASH_REFUND_DEBIT"}
TAX_ADJUSTMENTS = {
    "TAX_ADJUSTMENT_DEBIT",
    "TAX_ADJUSTMENT_CREDIT",
    "TAX_ADJUSTMENT_DEBIT_REVERSAL",
    "TAX_ADJUSTMENT_CREDIT_REVERSAL",
}


def metadata(client):
    data = client.graphql(META)["data"]
    shop = data["shop"]
    return {
        "name": shop["name"],
        "currency": shop["currencyCode"],
        "zone": shop["ianaTimezone"],
        "allOrders": any(
            x["handle"] == "read_all_orders"
            for x in data["currentAppInstallation"]["accessScopes"]
        ),
    }


def pages(client, query, path, search):
    cursor = None
    while True:
        node = client.graphql(query, {"filter": search, "cursor": cursor})["data"]
        for key in path:
            if node is None:
                raise ToolError("Không có tài khoản Shopify Payments cho cửa hàng này.")
            node = node[key]
        yield from node["nodes"]
        info = node["pageInfo"]
        if not info["hasNextPage"]:
            break
        if not info["endCursor"] or info["endCursor"] == cursor:
            raise ToolError("Không thể đọc tiếp trang dữ liệu.")
        cursor = info["endCursor"]


def fetch_campaigns(client, start, end, zone):
    base = (
        "FROM shop_campaign_insights SHOW shop_campaign_ad_spend, shop_campaign_orders "
    )
    period = f"WITH TIMEZONE '{zone}' SINCE {start} UNTIL {end}"
    result = client.graphql(
        CAMPAIGNS,
        {
            "total": base + period,
            "detail": base + "GROUP BY shop_campaign_name " + period,
        },
    )["data"]
    for table in result.values():
        if table["parseErrors"] or table["tableData"] is None:
            raise ToolError("ShopifyQL chưa trả được báo cáo chiến dịch.")
    rows = result["total"]["tableData"]["rows"]
    row = (
        rows[0] if rows else {"shop_campaign_ad_spend": "0", "shop_campaign_orders": 0}
    )
    if row["shop_campaign_ad_spend"] is None:
        raise ToolError("Báo cáo thiếu số tiền chiến dịch.")
    return {
        "spend": row["shop_campaign_ad_spend"],
        "count": int(row["shop_campaign_orders"] or 0),
        "rows": [
            {
                "name": x["shop_campaign_name"] or "Không xác định",
                "spend": x["shop_campaign_ad_spend"],
                "count": int(x["shop_campaign_orders"] or 0),
            }
            for x in result["detail"]["tableData"]["rows"]
        ],
    }


def normalize_order(o, rows, ledger_available, zone):
    price = o["totalPriceSet"]["shopMoney"]
    paid, refunded, owing = (
        Decimal(o[k]["shopMoney"]["amount"])
        for k in ("totalReceivedSet", "totalRefundedSet", "totalOutstandingSet")
    )
    gross_in = gross_out = net = tax_adjustment = ZERO
    complete = ledger_available and any(row["type"] in INCOME | REFUNDS for row in rows)
    for row in rows:
        if row["type"] in TAX_ADJUSTMENTS:
            if row.get("net") and row["net"]["currencyCode"] == price["currencyCode"]:
                tax_adjustment += Decimal(row["net"]["amount"])
            continue
        if row["type"].startswith("SHOP_CASH_CAMPAIGN_BILLING_"):
            continue
        if row["type"] not in INCOME | REFUNDS or any(
            not row.get(k) or row[k]["currencyCode"] != price["currencyCode"]
            for k in ("amount", "net")
        ):
            complete = False
            continue
        amt = Decimal(row["amount"]["amount"])
        if row["type"] in INCOME:
            gross_in += amt
        else:
            gross_out -= amt
        net += Decimal(row["net"]["amount"])
    complete = complete and gross_in == paid and gross_out == refunded
    eligible = (
        not o["test"]
        and not o["cancelledAt"]
        and owing <= 0
        and o["displayFinancialStatus"] in ("PAID", "PARTIALLY_REFUNDED")
        and paid > refunded
    )
    visit = (o.get("customerJourneySummary") or {}).get("lastVisit") or {}
    utm = visit.get("utmParameters") or {}
    ref = urlsplit(visit.get("referrerUrl") or "").hostname or ""
    source = utm.get("source") or visit.get("source") or ref or "Không xác định"
    # Only label AI traffic when the visit actually identifies that service.
    known = {
        "chatgpt.com": "ChatGPT",
        "chat.openai.com": "ChatGPT",
        "gemini.google.com": "Gemini",
    }
    source = known.get(ref, known.get(str(source).lower(), source))
    return {
        "id": o["id"].split("/")[-1],
        "name": o["name"],
        "created": o["createdAt"],
        "day": datetime.fromisoformat(o["createdAt"])
        .astimezone(zone)
        .date()
        .isoformat(),
        "test": o["test"],
        "cancelled": bool(o["cancelledAt"]),
        "reason": o["cancelReason"],
        "financial": o["displayFinancialStatus"],
        "fulfillment": o["displayFulfillmentStatus"],
        "channel": (o.get("attribution") or {}).get("displayName")
        or o["sourceName"]
        or "Không xác định",
        "source": source,
        "referrer": ref,
        "utm": utm,
        "total": price["amount"],
        "currency": price["currencyCode"],
        "paid": str(paid),
        "refunded": str(refunded),
        "eligible": eligible,
        "taxAdjustment": str(tax_adjustment) if ledger_available else None,
        "fee": str(paid - refunded - net) if complete else None,
        "revenue": (str(net) if complete else None) if eligible else "0",
    }


def report(client, meta, start, end, zone_name):
    zone = ZoneInfo(zone_name)
    left = datetime.combine(start, time.min, zone).astimezone(UTC)
    right = datetime.combine(end + timedelta(days=1), time.min, zone).astimezone(UTC)

    def stamp(dt):
        return dt.isoformat().replace("+00:00", "Z")

    search = f"created_at:>='{stamp(left)}' created_at:<'{stamp(right)}'"
    # Later refunds can belong to an order created in the selected period.
    ledger_filter = f"processed_at:>='{stamp(left)}'"
    issues = {}
    client.access_token()
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {
            "orders": pool.submit(list, pages(client, ORDERS, ("orders",), search)),
            "payments": pool.submit(
                list,
                pages(
                    client,
                    BALANCE,
                    ("shopifyPaymentsAccount", "balanceTransactions"),
                    ledger_filter,
                ),
            ),
            "campaigns": pool.submit(fetch_campaigns, client, start, end, zone_name),
        }
        out = {}
        for key, task in jobs.items():
            try:
                out[key] = task.result()
            except ToolError as exc:
                issues[key] = public_error(exc)
    raw_orders = out.get("orders", [])
    by_tx = {
        tx["id"].split("/")[-1]: o["id"] for o in raw_orders for tx in o["transactions"]
    }
    ledger = defaultdict(list)
    for row in out.get("payments", []):
        if row["test"]:
            continue
        if row["adjustmentsOrders"]:
            # One Shop Cash credit can settle several different orders. Use only
            # the item matching the order transaction, never the group header.
            for part in row["adjustmentsOrders"]:
                oid = by_tx.get(str(part["orderTransactionId"]))
                if oid:
                    ledger[oid].append(
                        {
                            "type": row["type"],
                            "amount": part["amount"],
                            "net": part["net"],
                        }
                    )
        else:
            oid = (row["associatedOrder"] or {}).get("id") or by_tx.get(
                str(row["sourceOrderTransactionId"])
            )
            if oid:
                ledger[oid].append(row)
    rows = [
        normalize_order(o, ledger[o["id"]], "payments" in out, zone) for o in raw_orders
    ]
    cutoff = datetime.now(UTC) - timedelta(days=60)
    return {
        "meta": meta,
        "orders": rows,
        "campaigns": out.get("campaigns"),
        "issues": issues,
        "historyFrom": cutoff.astimezone(zone).date().isoformat()
        if not meta["allOrders"] and left < cutoff
        else None,
        "syncedAt": datetime.now(UTC).isoformat(),
    }


def public_error(exc):
    msg = str(exc)
    if "PROXY_URL" in msg:
        return "Proxy phải có đủ địa chỉ, cổng, username và password, hỗ trợ HTTP CONNECT."
    if "SHOPIFY_SHOP_DOMAIN" in msg:
        return "Nhập tên miền cửa hàng dạng ten-shop.myshopify.com."
    if "HTTP 429" in msg:
        return "Shopify đang giới hạn tần suất truy cập. Có thể đồng bộ lại sau."
    if "GraphQL" in msg:
        return "Shopify từ chối truy vấn. Kiểm tra quyền đọc của app."
    if "HTTP 4" in msg:
        return "Shopify từ chối xác thực hoặc quyền truy cập."
    if "ShopifyQL" in msg or "Shopify Payments" in msg or msg == "Báo cáo thiếu số tiền chiến dịch.":
        return msg
    return "Không thể kết nối qua proxy. Kiểm tra cấu hình, chứng chỉ TLS và trạng thái proxy."
