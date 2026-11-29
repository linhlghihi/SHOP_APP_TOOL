import unittest
from datetime import date
from decimal import Decimal

from report_data import BALANCE, CAMPAIGNS, ORDERS, public_error, report
from shopify_tool import ToolError


def order(
    key, paid, *, refunded=0, financial="PAID", cancelled=False, owing=0, test=False
):
    def money(amount):
        return {"shopMoney": {"amount": str(amount), "currencyCode": "USD"}}

    return {
        "id": "order/" + key,
        "name": "#" + key,
        "createdAt": "2026-11-10T22:00:00Z",
        "test": test,
        "cancelledAt": "2026-11-12" if cancelled else None,
        "cancelReason": None,
        "displayFinancialStatus": financial,
        "displayFulfillmentStatus": "UNFULFILLED",
        "sourceName": "web",
        "totalPriceSet": money(paid + owing),
        "totalReceivedSet": money(paid),
        "totalRefundedSet": money(refunded),
        "totalOutstandingSet": money(owing),
        "transactions": [{"id": "tx/" + key}],
    }


def amounts(gross, net):
    return {
        k: {"amount": str(v), "currencyCode": "USD"}
        for k, v in (("amount", gross), ("net", net))
    }


def movement(key, kind, gross, net, parts=()):
    return dict(
        amounts(gross, net),
        associatedOrder={"id": "order/" + key},
        test=False,
        type=kind,
        adjustmentsOrders=parts,
        sourceOrderTransactionId=key,
    )


class Dataset:
    def __init__(self, orders, ledger):
        self.orders, self.ledger = orders, ledger

    def access_token(self):
        return "local-fixture"

    def graphql(self, query, variables):
        def conn(nodes):
            return {"nodes": nodes, "pageInfo": {"hasNextPage": False}}

        if query == ORDERS:
            return {"data": {"orders": conn(self.orders)}}
        if query == BALANCE:
            return {
                "data": {
                    "shopifyPaymentsAccount": {"balanceTransactions": conn(self.ledger)}
                }
            }
        if query == CAMPAIGNS:
            row = {"shop_campaign_ad_spend": "10", "shop_campaign_orders": "2"}
            return {
                "data": {
                    k: {
                        "parseErrors": [],
                        "tableData": {"rows": [dict(row, shop_campaign_name="Camp")]},
                    }
                    for k in ("total", "detail")
                }
            }
        raise AssertionError("Unexpected query")


class RevenueTests(unittest.TestCase):
    def test_missing_campaign_spend_is_not_reported_as_proxy_failure(self):
        message = "Báo cáo thiếu số tiền chiến dịch."
        self.assertEqual(public_error(ToolError(message)), message)

    def run_report(self, orders, ledger):
        return report(
            Dataset(orders, ledger),
            {"allOrders": True},
            date(2026, 11, 1),
            date(2026, 11, 30),
            "Asia/Ho_Chi_Minh",
        )

    def test_brief_totals_and_statuses(self):
        rows = [
            order("a", 100),
            order("b", 50, cancelled=True),
            order("c", 0, owing=40, financial="PENDING"),
            order("d", 80, refunded=20, financial="PARTIALLY_REFUNDED"),
            order("e", 25, refunded=25, financial="REFUNDED"),
            order("f", 60, test=True),
            order("g", 20, owing=20, financial="PARTIALLY_PAID"),
        ]
        data = self.run_report(
            rows,
            [
                movement("a", "CHARGE", 100, 97),
                movement("d", "CHARGE", 80, 78),
                movement("d", "REFUND", -20, -20),
            ],
        )
        self.assertEqual(
            [Decimal(o["revenue"]) for o in data["orders"]], [97, 0, 0, 58, 0, 0, 0]
        )
        total = sum(Decimal(o["revenue"]) for o in data["orders"])
        self.assertEqual(total, 155)
        self.assertEqual(total - Decimal(data["campaigns"]["spend"]), 145)
        self.assertEqual(data["orders"][0]["day"], "2026-11-11")

    def test_shared_shop_cash_credit_and_tax_are_not_double_counted(self):
        parts = [
            dict(amounts(10, 9), orderTransactionId="a"),
            dict(amounts(15, 14), orderTransactionId="b"),
        ]
        data = self.run_report(
            [order("a", 100), order("b", 50), order("c", 40)],
            [
                movement("a", "CHARGE", 90, 88),
                movement("b", "CHARGE", 35, 34),
                movement("a", "SHOP_CASH_CREDIT", 25, 23, parts),
                movement("a", "TAX_ADJUSTMENT_DEBIT", -4, -4),
                movement("c", "CHARGE", 30, 29),
            ],
        )
        a, b, c = data["orders"]
        self.assertEqual((Decimal(a["revenue"]), Decimal(b["revenue"])), (97, 48))
        self.assertEqual(Decimal(a["taxAdjustment"]), -4)
        self.assertIsNone(c["fee"])
        self.assertIsNone(c["revenue"])


if __name__ == "__main__":
    unittest.main()
