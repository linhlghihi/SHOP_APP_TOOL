"""Shopify CLI using a mandatory authenticated HTTP CONNECT proxy (stdlib only)."""
import argparse
import base64
import http.client
import json
from pathlib import Path
import re
import ssl
import sys
import time
from urllib.parse import unquote, urlencode, urlsplit


class ToolError(Exception):
    pass


def read_env(path):
    """Read only the chosen file; process proxy variables cannot override routing."""
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        raise ToolError("Cannot read .env configuration.") from None
    values = {}
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator:
            raise ToolError("Invalid .env line.")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


class ShopifyClient:
    def __init__(self, config):
        # Validate proxy before constructing ANY network connection.
        try:
            proxy = urlsplit(config.get("PROXY_URL", ""))
            if (proxy.scheme != "http" or not proxy.hostname or not proxy.port
                    or not proxy.username or not proxy.password
                    or proxy.path not in ("", "/") or proxy.query or proxy.fragment):
                raise ValueError()
            self.proxy_host, self.proxy_port = proxy.hostname, proxy.port
            credentials = f"{unquote(proxy.username)}:{unquote(proxy.password)}"
            self.proxy_auth = "Basic " + base64.b64encode(credentials.encode()).decode()
        except ValueError:
            raise ToolError("PROXY_URL must be an authenticated http://user:password@host:port proxy. Direct access is forbidden.") from None
        self.domain = config.get("SHOPIFY_SHOP_DOMAIN", "").strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.myshopify\.com", self.domain):
            raise ToolError("Set SHOPIFY_SHOP_DOMAIN to your-store.myshopify.com (no URL path).")
        self.version = config.get("SHOPIFY_API_VERSION", "2026-10")
        if not re.fullmatch(r"20\d{2}-(01|04|07|10)", self.version):
            raise ToolError("Invalid SHOPIFY_API_VERSION.")
        self.client_id = config.get("SHOPIFY_CLIENT_ID", "")
        self.client_secret = config.get("SHOPIFY_CLIENT_SECRET", "")
        self.token = config.get("SHOPIFY_ACCESS_TOKEN", "")
        self.expires_at = float("inf") if self.token else 0
        if not self.token and not (self.client_id and self.client_secret):
            raise ToolError("Set client ID and client secret, or an existing access token.")
        try:
            self.tls_context = ssl.create_default_context(cafile=config.get("SHOPIFY_CA_BUNDLE") or None)
        except (OSError, ValueError):
            raise ToolError("Could not load trusted CA certificates. Check SHOPIFY_CA_BUNDLE in .env.") from None

    def _post(self, path, body, headers):
        # HTTPSConnection connects its TCP socket to the proxy ONLY, then CONNECTs
        # to the store and verifies TLS against the store hostname. No redirects,
        # direct connections, environment proxy discovery, retries or fallback.
        connection = None
        try:
            connection = http.client.HTTPSConnection(
                self.proxy_host, self.proxy_port, timeout=30,
                context=self.tls_context)
            connection.set_tunnel(self.domain, 443, headers={
                "Proxy-Authorization": self.proxy_auth})
            connection.request("POST", path, body=body, headers=headers)
            response = connection.getresponse()
            if response.status != 200:
                raise ToolError(f"HTTP {response.status}; stopped without redirect or direct fallback.")
            payload = response.read(10 * 1024 * 1024 + 1)
            if len(payload) > 10 * 1024 * 1024:
                raise ToolError("Response too large.")
            result = json.loads(payload)
            if not isinstance(result, dict):
                raise ToolError("Invalid API response.")
            return result
        except ssl.SSLCertVerificationError as exc:
            raise ToolError(f"TLS certificate verification failed: {exc.verify_message}. Connection stopped.") from None
        except (OSError, http.client.HTTPException, ValueError):
            # Never expose raw exception bodies containing credentials/URLs.
            raise ToolError("Proxy/TLS/network or response failure. Stopped; direct fallback is forbidden.") from None
        finally:
            if connection is not None:
                connection.close()

    def access_token(self):
        if self.token and time.monotonic() < self.expires_at:
            return self.token
        result = self._post("/admin/oauth/access_token", urlencode({
            "grant_type": "client_credentials", "client_id": self.client_id,
            "client_secret": self.client_secret}).encode(),
            {"Content-Type": "application/x-www-form-urlencoded"})
        token, expiry = result.get("access_token"), result.get("expires_in")
        if not isinstance(token, str) or not token or not isinstance(expiry, (int, float)) or expiry <= 0:
            raise ToolError("Token response missing access_token or valid expires_in.")
        self.token = token
        self.expires_at = time.monotonic() + max(0, expiry - 60)
        return self.token

    def graphql(self, query, variables=None):
        token = self.access_token()
        result = self._post(f"/admin/api/{self.version}/graphql.json",
                            json.dumps({"query": query, "variables": variables or {}}).encode(),
                            {"Content-Type": "application/json", "X-Shopify-Access-Token": token})
        if result.get("errors"):
            raise ToolError("Shopify returned GraphQL errors; check query, API version and app scopes.")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", default=str(Path(__file__).with_name(".env")))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Validate local config without network access")
    commands.add_parser("auth", help="Request/validate token via proxy; never print token")
    query_parser = commands.add_parser("query", help="Run a GraphQL file through proxy")
    query_parser.add_argument("file", type=Path)
    query_parser.add_argument("--variables", type=Path, help="JSON variables file")
    args = parser.parse_args()
    try:
        client = ShopifyClient(read_env(args.env))
        if args.command == "check":
            print("Configuration valid. Proxy required; direct fallback disabled. No network request made.")
        elif args.command == "auth":
            client.access_token()
            print("Token available (not displayed). Configured tokens are not validated remotely by this command.")
        else:
            variables = json.loads(args.variables.read_text(encoding="utf-8")) if args.variables else None
            if variables is not None and not isinstance(variables, dict):
                raise ToolError("Variables must be a JSON object.")
            print(json.dumps(client.graphql(args.file.read_text(encoding="utf-8"), variables), indent=2, ensure_ascii=False))
        return 0
    except (ToolError, OSError, ValueError) as exc:
        print(str(exc) if isinstance(exc, ToolError) else "Cannot read query/variables file or invalid JSON.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
