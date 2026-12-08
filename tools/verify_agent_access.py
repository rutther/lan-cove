"""Exercise discovery, scoped access, a lost HTTP response and two concurrent editors in a disposable library."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPConnection
from http.cookiejar import CookieJar
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "assetlibrary/catalogui/manual/agent-client-v1.py"
QUERY = "光电传感器"


class Home(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link":
            self.links[a.get("rel"), a.get("type")] = a.get("href")


class Client:
    def __init__(self, url):
        self.url = url.rstrip("/")
        self.http = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
        self.history = []

    def call(self, path, data=None, headers=None, expected=200, method=None):
        payload = None
        hdr = dict(headers or {})
        if data is not None:
            payload = json.dumps(data).encode()
            hdr.update({"Content-Type":"application/json","X-Library-Request":"1"})
        try:
            response = self.http.open(Request(self.url+path,payload,hdr,method=method), timeout=15)
        except HTTPError as error:
            response = error
        with response:
            content = response.read()
            self.history.append({"verb":method or ("POST" if data is not None else "GET"), "path":path.split("?")[0],
                                 "status":response.status, "response_bytes":len(content)})
            assert response.status == expected, (response.status, path, content[:180])
            if response.headers.get_content_type() == "application/json":
                value = json.loads(content)
                if expected >= 400:
                    assert value["request_id"] == response.headers["X-Request-ID"]
            else:
                value = content
            return value, response.headers


async def mcp_probe(python, adapter, url):
    from mcp import ClientSession, StdioServerParameters, stdio_client
    from importlib.metadata import version
    params = StdioServerParameters(command=python, args=[adapter,"--server",url,"mcp"])
    async with stdio_client(params) as (reader,writer), ClientSession(reader,writer) as session:
        init = await session.initialize()
        tools = await session.list_tools()
        assert [t.name for t in tools.tools] == ["search_assets"]
        result = await session.call_tool("search_assets",{"query":QUERY,"limit":10})
        assert not result.isError
        data = result.structuredContent or json.loads(result.content[0].text)
        assert data["items"][0]["name"] == QUERY
        return {"protocol":init.protocolVersion,"sdk":version("mcp"),"tools":[t.name for t in tools.tools],
                "result_total":data["total"]}


def exercise(args, root):
    sys.path.insert(0,str(ROOT))
    from assetlibrary.catalog_examples import media_examples
    from assetlibrary.cli import make_server
    from assetlibrary.desktop_service import retire
    srv,lib,lan_url = make_server(root,args.lan_ip,0,True)
    media_examples(lib)
    transfers = []
    def counted(application):
        def serve(environ, start_response):
            def capture(status, headers, exc_info=None):
                length = dict(headers).get("Content-Length", 0)
                transfers.append((environ["PATH_INFO"], int(length)))
                return start_response(status, headers, exc_info)
            return application(environ, capture)
        return serve
    for listener in (srv, srv.console):
        listener.application = counted(listener.application)

    thread = threading.Thread(target=srv.run,daemon=True)
    thread.start()
    try:
        owner = Client(srv.admin_url)
        metrics = {}
        def measure(label, action):
            start = time.perf_counter()
            idx = len(transfers)
            value = action()
            trace = transfers[idx:]
            metrics[label] = {"http_requests":len(trace),"http_response_body_bytes":sum(size for path,size in trace),
                              "elapsed_ms":round((time.perf_counter()-start)*1000,1),"routes":[p for p,size in trace]}
            return value

        def discover():
            raw,headers = owner.call("/")
            links = Home()
            links.feed(raw.decode())
            path = links.links["describedby","application/json"]
            assert "<"+path+">" in headers["Link"]
            manifest,_ = owner.call(path)
            assert headers["X-LAN-COVE-Version"] == manifest["version"]
            guide,_ = owner.call(manifest["guide"])
            assert "镜头套件" in guide.decode()
            info,_ = owner.call(manifest["session_info"])
            query = urlencode({"q":QUERY,"limit":10,"offset":0})
            rows,_ = owner.call(manifest["operations"]["search"]+"?"+query)
            assert rows["items"][0]["name"] == QUERY
            return manifest, info, rows["items"][0]
        manifest,info,item = measure("A_home_discovery",discover)
        if args.mcp_python:
            run = lambda: subprocess.check_output(
                [args.mcp_python,__file__,"--probe-mcp",args.mcp_python,str(ADAPTER),owner.url],
                encoding="utf-8",timeout=45)
            mcp = json.loads(measure("B_mcp_cold",run))
        else:
            mcp = None
        cli_call = lambda: subprocess.check_output([sys.executable,str(ADAPTER),"--server",owner.url,
                                                    "search",QUERY],timeout=30)
        cli = json.loads(measure("C_cli_cold",cli_call))
        assert cli["items"][0]["id"] == item["id"]
        detail,_ = owner.call(manifest["operations"]["search"]+"/"+item["id"])
        version = detail["versions"][0]
        f = version["files"][0]
        path = f"/api/v1/versions/{version['id']}/files/{f['ordinal']}"
        content,_ = owner.call(path)
        assert sha256(content).hexdigest() == f["digest"]

        groups = manifest["operations"]["groups"]
        instance = {"X-Library-Instance":info["instance_id"]}
        marker = str(uuid4())
        data = {"name":"断线回执验证","parent":None}
        endpoint = urlsplit(owner.url)
        conn = HTTPConnection(endpoint.hostname,endpoint.port,timeout=5)
        conn.request("POST",groups,json.dumps(data).encode(),
                     {"Content-Type":"application/json","X-Library-Request":"1","Idempotency-Key":marker,**instance})
        conn.close()  # Discard the response before reading any bytes.
        first = None
        for _ in range(25):
            state,_ = owner.call(manifest["session_info"])
            first = next((g["id"] for g in state["folders"] if g["name"] == data["name"]),None)
            if first:
                break
            time.sleep(.04)
        assert first, "The interrupted request did not commit"
        created,_ = owner.call(groups,data,{"Idempotency-Key":marker,**instance},201)
        assert first == created["id"]
        altered,err_headers = owner.call(groups,{"name":"不同意图"},{"Idempotency-Key":marker,**instance},409)

        current,_ = owner.call("/api/v1/assets",{"name":"并发设备"},instance,201)
        relative = "/api/v1/assets/"+current["id"]
        def edit(label):
            client = Client(owner.url)
            # The first writer wins; read both responses for independent request IDs.
            body = json.dumps({"name":label,"rev":current["rev"]}).encode()
            headers = {"X-Library-Request":"1","Content-Type":"application/json","Idempotency-Key":str(uuid4()),**instance}
            try:
                res = client.http.open(Request(owner.url+relative,body,headers,method="PATCH"),timeout=10)
            except HTTPError as error:
                res = error
            with res:
                return res.status,json.load(res),res.headers["X-Request-ID"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(edit,["设备-A","设备-B"]))
        assert sorted(r[0] for r in replies) == [200,409]
        final,_ = owner.call(relative)
        winner = next(r[1] for r in replies if r[0] == 200)
        assert final["name"] == winner["name"] and final["rev"] == current["rev"]+1
        # Both editors pin the same model revision and offer a complete new file set.
        def save_version(note):
            boundary = uuid4().hex
            chunks = []
            for part, value in [('name="meta"',json.dumps({"rev":detail["rev"],"note":note}).encode()),
                                ('name="files"; filename="sensor.glb"',content),
                                ('name="files"; filename="revision.txt"',note.encode())]:
                chunks.extend([("--"+boundary+"\r\nContent-Disposition: form-data; "+part+"\r\n\r\n").encode(),
                               value,b"\r\n"])
            chunks.append(("--"+boundary+"--\r\n").encode())
            target = owner.url+manifest["operations"]["search"]+"/"+item["id"]+"/versions"
            headers = {"Content-Type":"multipart/form-data; boundary="+boundary,"X-Library-Request":"1",
                       "Idempotency-Key":str(uuid4()),**instance}
            try:
                response = Client(owner.url).http.open(Request(target,b"".join(chunks),headers),timeout=15)
            except HTTPError as error:
                response = error
            with response:
                return response.status, json.load(response)
        with ThreadPoolExecutor(max_workers=2) as pool:
            saved_versions = list(pool.map(save_version, ["editor A", "editor B"]))
        assert sorted(status for status,data in saved_versions) == [201,409]
        saved,_ = owner.call(manifest["operations"]["search"]+"/"+item["id"])
        assert len(saved["versions"]) == len(detail["versions"])+1
        assert saved["versions"][1]["id"] == version["id"]
        assert saved["versions"][1]["files"][0]["digest"] == f["digest"]
        public = Client(lan_url)
        public.call(manifest["catalog_schema"])
        public.call(manifest["session_info"],expected=401)
        flags = {"name":"scope trial","duration":1,"unit":"hour","all_folders":False,
                 "folders":[item["folder"]],"can_upload":False,"can_create":False,"can_group":False,"can_download":False}
        key,_ = owner.call("/api/access/keys",flags,expected=201)
        public.call(manifest["authentication"]["access_key_login"],{"code":key["code"]})
        scoped,_ = public.call(manifest["session_info"])
        assert not scoped["can_download"] and not scoped["can_group"] and not scoped["can_create"]
        hits,_ = public.call(manifest["operations"]["search"]+"?"+urlencode({"q":QUERY}))
        assert any(row["id"] == item["id"] for row in hits["items"])
        public.call(path,expected=403)
        public.call(groups,{"name":"forbidden"},expected=403)
        public.call(relative,expected=403)
        public.call(manifest["session_info"],headers={"X-Library-Instance":"different-instance"},expected=409)
        writer = Client(lan_url)
        write_key,_ = owner.call("/api/access/keys",dict(flags,name="write scope trial",can_group=True),expected=201)
        writer.call(manifest["authentication"]["access_key_login"],{"code":write_key["code"]})
        branch,_ = writer.call(groups,{"name":"局域网验收组","parent":item["folder"]},instance,201)
        writer.call(groups,{"name":"范围外","parent":None},instance,403)
        after,_ = writer.call(manifest["session_info"])
        assert any(g["id"] == branch["id"] for g in after["folders"])
        task_guide,_ = public.call(manifest["guides"]["manual"])
        assert all(t in task_guide.decode() for t in ("接收同事的场景","Receive a colleague","select its version"))
        return {"version":info["version"],"network":{"same_machine":True,"visitor_address":args.lan_ip,
                "public_schema":200,"anonymous_catalog":401,"key_scoped_search":200,
                "restricted_download":403,"restricted_write":403,"outside_group":403,"wrong_instance":409,
                "scoped_group_create":201,"out_of_scope_create":403},
                "search":{"name":item["name"],"file":f["name"],"sha256":f["digest"],"bytes":len(content)},
                "lost_reply":{"recovered_id":first,"changed_payload_status":409,"request_id":err_headers["X-Request-ID"]},
                "concurrent_edit":{"http_statuses":sorted(r[0] for r in replies),"before_rev":current["rev"],
                                   "after_rev":final["rev"],"recorded_winner":final["name"]},
                "concurrent_version":{"http_statuses":sorted(status for status,data in saved_versions),
                                      "versions_before":len(detail["versions"]),"versions_after":len(saved["versions"]),
                                      "original_digest_preserved":True},
                "metrics":metrics,"mcp":mcp}
    finally:
        retire(srv,thread)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lan-ip", default="127.0.0.1",help="This machine's LAN IPv4 for the separate visitor listener")
    parser.add_argument("--mcp-python",help="Python with the optional MCP 1.x SDK installed")
    parser.add_argument("--probe-mcp",nargs=3,metavar=("PYTHON","ADAPTER","HOME"))
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    if args.probe_mcp:
        print(json.dumps(asyncio.run(mcp_probe(*args.probe_mcp))))
        return
    with tempfile.TemporaryDirectory(prefix="lancove-agent-qa-") as temp:
        result = exercise(args,Path(temp))
    report = json.dumps(result,ensure_ascii=False,indent=2)
    if args.out:
        args.out.write_text(report+"\n",encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
