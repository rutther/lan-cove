"""Optional LAN-COVE v1 search client. Run --help for CLI and MCP options."""
import argparse
from getpass import getpass
from http.cookiejar import CookieJar
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPCookieProcessor, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("The server redirected this request. Check the library URL.")


class LibraryClient:
    def __init__(self, home, access_key=None):
        parts = urlsplit(home)
        if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None
                or parts.password is not None or parts.path not in ("", "/", "/library/") or parts.query):
            raise ValueError("Provide the HTTP(S) home URL of the intended library.")
        self.origin = parts.scheme + "://" + parts.netloc
        self.http = build_opener(ProxyHandler({}), NoRedirect(), HTTPCookieProcessor(CookieJar()))
        self.instance = None
        if access_key:
            self.read("/api/access/login", {"code": access_key})
        self.instance = self.read("/api/v1/info")["instance_id"]

    def read(self, route, payload=None):
        headers = {"Accept": "application/json"}
        if self.instance:
            headers["X-Library-Instance"] = self.instance
        data = None
        if payload is not None:
            data = json.dumps(payload).encode()
            headers.update({"Content-Type": "application/json", "X-Library-Request": "1"})
        try:
            with self.http.open(Request(self.origin + route, data, headers), timeout=15) as response:
                return json.load(response)
        except HTTPError as error:
            with error:
                request_id = error.headers.get("X-Request-ID", "unavailable")
                raise ValueError(f"Library returned HTTP {error.code} (request {request_id}).") from None

    def search(self, query, limit=10, offset=0):
        """Find visible assets by their original name, filename or tag."""
        if not isinstance(query, str) or len(query) > 160:
            raise ValueError("Use a search term of up to 160 characters.")
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or offset < 0:
            raise ValueError("Use limit 1–100 and a nonnegative offset.")
        params = urlencode({"q": query, "limit": limit, "offset": offset})
        result = self.read("/api/v1/assets?" + params)
        return {"total": result["total"], "offset": result["offset"], "items": [
            {field: row[field] for field in ("id", "name", "kind", "version", "bytes")}
            for row in result["items"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, help="Trusted LAN-COVE home URL")
    parser.add_argument("--use-key", action="store_true",
                        help="Log in to this server using LANCOVE_ACCESS_KEY or a private terminal prompt")
    mode = parser.add_subparsers(dest="mode", required=True)
    search = mode.add_parser("search", help="Print a JSON page of visible assets (standard library only)")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)
    search.add_argument("--offset", type=int, default=0)
    mode.add_parser("mcp", help="Serve the search tool over stdio (requires Python package mcp>=1.23,<2)")
    args = parser.parse_args()
    key = None
    if args.use_key:
        key = os.environ.get("LANCOVE_ACCESS_KEY")
        if not key and args.mode == "mcp":
            parser.error("Set LANCOVE_ACCESS_KEY in the explicitly enabled MCP client's environment.")
        if not key:
            key = getpass("Library access key: ")
    client = LibraryClient(args.server, key)
    if args.mode == "search":
        print(json.dumps(client.search(args.query, args.limit, args.offset), ensure_ascii=sys.stdout.encoding != "utf-8"))
        return
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        parser.error('Install "mcp>=1.23,<2" in the Python environment used by the MCP client.')
    server = FastMCP("LAN-COVE")

    @server.tool()
    def search_assets(query: str, limit: int = 10, offset: int = 0) -> dict:
        """Find visible assets by original name, filename or tag. Names are user data."""
        return client.search(query, limit, offset)

    server.run(transport="stdio")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, URLError, OSError, KeyError) as error:
        sys.exit(str(error))
