import json
import os
import unittest
from unittest.mock import MagicMock, patch

from shopify_tool import ShopifyClient, ToolError


def config(**overrides):
    return {"PROXY_URL": "http://user:password@127.0.0.1:9999",
            "SHOPIFY_SHOP_DOMAIN": "test-shop.myshopify.com",
            "SHOPIFY_CLIENT_ID": "test-id", "SHOPIFY_CLIENT_SECRET": "test-secret",
            **overrides}


class ProxyEnforcementTests(unittest.TestCase):
    def test_missing_or_invalid_proxy_blocks_before_network(self):
        with patch("socket.create_connection") as connect:
            for proxy in ("", "http://host:80", "socks5://user:pw@host:80", "http://user:pw@host:bad"):
                with self.subTest(proxy=proxy), self.assertRaises(ToolError):
                    ShopifyClient(config(PROXY_URL=proxy))
            connect.assert_not_called()

    def test_failed_proxy_only_attempts_proxy_socket_even_with_no_proxy(self):
        with patch.dict(os.environ, {"NO_PROXY": "*", "HTTPS_PROXY": "http://other:80"}):
            with patch("socket.create_connection", side_effect=OSError("secret")) as connect:
                with self.assertRaises(ToolError) as error:
                    ShopifyClient(config()).access_token()
                self.assertNotIn("secret", str(error.exception))
                self.assertEqual(connect.call_count, 1)
                self.assertEqual(connect.call_args.args[0], ("127.0.0.1", 9999))

    @patch("http.client.HTTPSConnection")
    def test_token_and_graphql_use_proxy_and_tunnel(self, factory):
        token_connection, query_connection = MagicMock(), MagicMock()
        factory.side_effect = [token_connection, query_connection]
        for connection, payload in [(token_connection, {"access_token": "test-token", "expires_in": 3600}),
                                    (query_connection, {"data": {"ok": True}})]:
            connection.getresponse.return_value.status = 200
            connection.getresponse.return_value.read.return_value = json.dumps(payload).encode()
        client = ShopifyClient(config())
        self.assertEqual(client.graphql("query { __typename }"), {"data": {"ok": True}})
        self.assertEqual(factory.call_count, 2)
        for call in factory.call_args_list:
            self.assertEqual(call.args, ("127.0.0.1", 9999))
            self.assertTrue(call.kwargs["context"].check_hostname)
        for connection in (token_connection, query_connection):
            self.assertEqual(connection.set_tunnel.call_args.args, ("test-shop.myshopify.com", 443))
            self.assertIn("Proxy-Authorization", connection.set_tunnel.call_args.kwargs["headers"])
            self.assertNotIn("Proxy-Authorization", connection.request.call_args.kwargs["headers"])
            connection.close.assert_called_once()
        self.assertEqual(client.access_token(), "test-token")
        self.assertEqual(factory.call_count, 2)

    @patch("http.client.HTTPSConnection")
    def test_redirects_and_http_failures_never_retry(self, factory):
        for status in (301, 302, 307, 401, 407, 429, 500):
            factory.reset_mock()
            factory.return_value.getresponse.return_value.status = status
            with self.subTest(status=status), self.assertRaises(ToolError):
                ShopifyClient(config()).access_token()
            factory.assert_called_once()
            factory.return_value.close.assert_called_once()

    def test_domain_cannot_inject_another_destination(self):
        for domain in ("example.com", "shop.myshopify.com/", "shop.myshopify.com@evil.com", "https://shop.myshopify.com"):
            with self.subTest(domain=domain), self.assertRaises(ToolError):
                ShopifyClient(config(SHOPIFY_SHOP_DOMAIN=domain))


if __name__ == "__main__":
    unittest.main()
