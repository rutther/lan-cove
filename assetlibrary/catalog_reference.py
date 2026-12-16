"""Bilingual operation titles and access requirements for the asset catalog."""
import hashlib
import json

from . import __version__, BUILD, REVISION, catalog, scenes

# Route identities are shared by the reference, search index and deep links.
TITLES = {
    ("GET", "/info"): "Inspect the library and current permissions",
    ("GET", "/versions/{version}/scene-package"): "Download a pinned scene with its dependencies",
    ("GET", "/assets/{id}/scene-usage"): "List scene versions that reference an asset",
    ("POST", "/folders"): "Create an asset group",
    ("DELETE", "/folders/{id}"): "Delete an empty asset group",
    ("PATCH", "/folders/{id}"): "Edit a group’s name, parent or color",
    ("POST", "/filters"): "Save a catalog filter",
    ("DELETE", "/filters/{id}"): "Remove a saved filter",
    ("PATCH", "/tags/{id}"): "Rename a library tag",
    ("DELETE", "/tags/{id}"): "Remove a tag and its associations",
    ("GET", "/assets"): "Search assets",
    ("POST", "/trash/preview"): "Review the selection and affected scenes",
    ("POST", "/trash/purge"): "Permanently delete recycled assets and all versions, or an empty group",
    ("POST", "/trash"): "Move the reviewed selection to the recycle bin",
    ("GET", "/trash/folders"): "List recycled asset groups",
    ("POST", "/trash/folders/{id}/restore"): "Restore a group and its recycled assets",
    ("POST", "/assets/move"): "Move a batch of assets to a group",
    ("POST", "/assets"): "Create an asset and optionally upload its first version",
    ("GET", "/assets/{id}"): "Read an asset and its versions",
    ("PATCH", "/assets/{id}"): "Update asset metadata",
    ("DELETE", "/assets/{id}"): "Move an asset to the recycle bin",
    ("POST", "/assets/{id}/restore"): "Restore an asset from the recycle bin",
    ("POST", "/assets/{id}/versions"): "Upload a complete file set as a new version",
    ("POST", "/assets/{id}/versions/{version}/restore"): "Create a version from historical files",
    ("GET", "/versions/{version}/files/{ordinal}"): "Download a pinned file",
    ("POST", "/versions/{version}/files/{ordinal}/export"): "Create a local working copy",
    ("GET", "/versions/{version}/cover"): "Read a version’s preview image",
    ("GET", "/versions/{version}/open/{ordinal}"): "Open an isolated web preview",
    ("GET", "/view/{version}/{ordinal}/{relative}"): "Read a relative resource in an isolated preview",
    ("POST", "/desktop/settings"): "Open settings on the host computer",
    ("GET", "/shared-directories"): "List folders and assets shared with LAN guests",
    ("GET", "/desktop/directories"): "List registered folders on the host computer",
    ("GET", "/desktop/directories/{id}/covers/{version}"): "Read a version cover from a registered folder",
    ("POST", "/desktop/directories/{id}/open"): "Open a registered folder on a loopback address",
    ("GET", "/desktop/language"): "Read the desktop language preference",
    ("POST", "/desktop/language"): "Save the desktop language preference",
    ("POST", "/scene-import/matches"): "Check which imported assets can be reused",
    ("POST", "/scene-import"): "Import selected scenes and assets",
    ("GET", "/openapi.json"): "Read the catalog API contract",
}

READ = ("限当前可见范围。目录密钥只可读取授权组内的有效资产；开启局域网浏览后，访客可读取有效资产。",
        "Reads visible records. Folder keys are limited to live assets in their allowed groups. LAN guests may read live assets when browsing is enabled.")
DOWNLOAD = ("目录密钥需有 can_download 且可访问目标组。共享库同时校验固定版本的取源权限。",
            "Folder keys require can_download and access to the target group. Version source rights also apply in a shared library.")
OWNER = ("需要资料库管理权限。", "Requires library management access.")
DESKTOP = ("需要服务电脑的桌面管理入口。", "Requires the desktop management endpoint on the host.")
PUBLIC = ("公开接口定义。", "Public API description.")
SCOPES = {
    ("POST", "/assets"): ("负责人或具备 can_create 的目录密钥。密钥限授权组，携带文件时还需 can_upload。",
                          "Library owner or a folder key with can_create in the target group. Uploading files also requires can_upload."),
    ("POST", "/folders"): ("管理员或具有建组权限的目录密钥。", "Administrator or a folder key with group creation access."),
    ("POST", "/assets/{id}/versions"): ("管理员或具有上传权限的目录密钥。", "Administrator or a folder key with upload access."),
    ("GET", "/trash/folders"): OWNER,
    ("GET", "/assets/{id}/scene-usage"): OWNER,
    ("GET", "/versions/{version}/scene-package"): (DOWNLOAD[0]+" 场景内每个模型也必须可下载。",
                                                  DOWNLOAD[1]+" Each referenced model must also be downloadable."),
    ("GET", "/versions/{version}/cover"): ("可见版本的封面。使用原件作为封面时，目录密钥须具备 can_download；共享库也检查版本取源权。",
                                         "Read the visible version’s cover. Original-file covers require can_download for folder keys. Shared-library version rights apply."),
    ("GET", "/versions/{version}/files/{ordinal}"): DOWNLOAD,
    ("GET", "/versions/{version}/open/{ordinal}"): DOWNLOAD,
    ("GET", "/view/{version}/{ordinal}/{relative}"): DOWNLOAD,
    ("POST", "/versions/{version}/files/{ordinal}/export"): ("仅在单机资料库模式可用。", "Available in single-computer library mode."),
    ("POST", "/desktop/settings"): DESKTOP,
    ("GET", "/shared-directories"): ("仅限已开启跨目录共享的免密访客。读取详情、封面和下载时原样使用返回的资产和版本 ID。",
                                     "LAN guests only, with folder sharing enabled. Use the returned asset and version IDs unchanged for details, covers and downloads."),
    ("GET", "/desktop/directories"): DESKTOP,
    ("GET", "/desktop/directories/{id}/covers/{version}"): DESKTOP,
    ("POST", "/desktop/directories/{id}/open"): DESKTOP,
    ("GET", "/desktop/language"): ("本机负责人或已登录团队成员。仅桌面管理入口返回已设置的值，其他可读会话返回 null。",
                                    "Local owner or signed-in team member. Only the desktop management endpoint can return the saved preference; other readable sessions return null."),
    ("POST", "/desktop/language"): DESKTOP,
    ("GET", "/openapi.json"): PUBLIC,
}
# These handlers perform a direct action or read-only preflight.
UNKEYED_WRITES = {
    "/trash/preview", "/desktop/language", "/desktop/settings", "/desktop/directories/{id}/open", "/scene-import/matches",
    "/versions/{version}/files/{ordinal}/export",
}

SECURITY_SCHEMES = {
    key: {"type":"apiKey","in":"cookie","name":cookie,"description":label}
    for key,cookie,label in (
        ("OwnerSession","lancove_owner","Authenticated shared-library owner."),
        ("TeamSession","asset_team_session","Signed-in team member. Management actions require the lead role."),
        ("FolderSession","lancove_access","Session issued after a folder access code is exchanged at /api/access/login."),
    )
}

ASSET = "a"*32
VERSION = "b"*32
FOLDER = "c"*32
STAMP = "2026-01-02T12:00:00+00:00"
CONTENT = "demo\n"
DIGEST = hashlib.sha256(CONTENT.encode()).hexdigest()
SOURCE_KEY = json.dumps([ASSET,VERSION,"asset"],separators=(",",":"))
GROUP = {"id":FOLDER,"parent":None,"name":"Studio","color":"#396ba7"}
META = {"name":"Studio notes","kind":"text","folder":FOLDER,"tags":["studio"]}
FIELDS = {**META,"id":ASSET,"rev":2,"description":"","number":1,"version":VERSION,"preview":None,
          "filename":"notes.txt","version_date":STAMP,"deleted":None,"modified":STAMP}
FILE = {"name":"notes.txt","size":len(CONTENT),"digest":DIGEST,"ordinal":0,"type":"text","preview_mode":"text","version":VERSION}
ITEM = {**FIELDS,"versions":[{"id":VERSION,"num":1,"note":"","created":STAMP,"entry_ordinal":None,"files":[FILE]}]}
PLAN = {"sceneIndices":[0],"extraModelKeys":[],"sceneDestination":{"mode":"original"},"assetDestination":{"mode":"original"}}
OWNER_INFO = {
    "modeling":{"guide":"/library-ui/manual/modeling/SKILL.md","submit":"/api/v1/scene-import","local_runner":None},
    "version":__version__,"revision":REVISION,"build_number":BUILD,"build_commit":"a"*40,"local":True,"root":"D:/Example/Library","desktop_settings":True,"local_directories":True,
    "development_checkout":False,"instance_id":"d"*32,"library_name":"Studio library","member_name":"Studio owner",
    "access_key":False,"restricted_folders":False,"guest":False,"can_manage":True,"can_create":True,
    "can_group":True,"can_upload":True,"can_download":True,"ingest_guide":"/llms.txt",
    "ingest_summary":"系列归入资产组，每个可独立复用的条目建一件素材，运行依赖随版本保存。",
    "empty_folders":[], "folders":[{**GROUP,"color_order":1,"automatic_color":catalog.automatic_folder_color(1),"path":["Studio"]}],
    "tags":[{"id":"e"*32,"name":"studio","count":1}],"saved":[],"types":{k:v[0] for k,v in catalog.MEDIA.items()},
    "scene_limit":scenes.MAX_INSTANCES,"scene_counts":{},"counts":{"text":1},"trash":0,"unassigned":0,
    "features":["folder_scopes","batch_move","folder_colors","batch_trash","dependency_tree"],
}
KEY_INFO = {**OWNER_INFO,"local":False,"root":None,"desktop_settings":False,"local_directories":False,"library_name":None,
            "member_name":"Studio viewer","access_key":True,"restricted_folders":True,"can_manage":False,
            "can_create":False,"can_group":False,"can_upload":False,"can_download":False,
            "features":["folder_scopes","batch_move","folder_colors"]}
REQUESTS = {
    ("POST","/desktop/directories/{id}/open"): {},
    ("POST","/folders"):{"name":"Studio","parent":None,"color":GROUP["color"]},
    ("PATCH","/folders/{id}"):{"previous":{"name":"Studio","parent":None,"color":GROUP["color"]},"name":"Studio A"},
    ("POST","/filters"):{"name":"Studio texts","query":"kind=text&tag=studio"},
    ("PATCH","/tags/{id}"):{"name":"studio-notes"}, ("POST","/assets"):META,
    ("POST","/trash/preview"):{"folder":FOLDER},
    ("POST","/trash/purge"):{"items":[{"id":ASSET,"rev":3}],"confirm":True},
    ("POST","/trash"):{"folder":FOLDER,"token":"e"*64},
    ("POST","/assets/move"):{"folder":FOLDER,"items":[{"id":ASSET,"rev":2}]},
    ("PATCH","/assets/{id}"):{"rev":2,"name":"Edited notes"},
    ("DELETE","/assets/{id}"):{"rev":2}, ("POST","/assets/{id}/restore"):{"rev":3},
    ("POST","/assets/{id}/versions"):{"rev":2,"note":"Updated notes","paths":["D:/Example/notes.txt"]},
    ("POST","/assets/{id}/versions/{version}/restore"):{"rev":3},
    ("POST","/versions/{version}/files/{ordinal}/export"):{"reveal":False},
    ("POST","/desktop/language"):{"language":"en"},
    ("POST","/scene-import/matches"):{"models":[{"key":SOURCE_KEY,"files":[{"name":"notes.txt","hash":DIGEST,"size":len(CONTENT)}]}]},
    ("POST","/scene-import"):{"file":"studio-scene.zip","plan":json.dumps(PLAN,separators=(",",":"))},
}

def describe(zh,en):
    return {"description":zh,"x-description-en":en}

PAYLOADS = {
    "/assets":("JSON 可只创建资产记录，paths 只接受本机单机模式的文件。上传文件时用 multipart/form-data，meta 是 JSON 字符串，files 可重复。",
               "Send JSON to create metadata, or use local filesystem paths in single-computer mode. For uploads send a JSON-encoded meta field and repeat files in multipart/form-data."),
    "/assets/{id}/versions":("提交当前 rev 和此版完整文件集。共享服务使用 multipart/form-data 上传文件；单机也可用 JSON paths。每版最多 128 个文件、共 256 MiB。",
               "Supply the current rev and complete file set. Use multipart files on a shared server, or JSON paths in local mode. Each version accepts up to 128 files and 256 MiB total."),
    "/folders/{id}":("previous 取自上次读取的组信息；改颜色时也带上原颜色。","Copy previous from the last group read, including the old color when changing it."),
    "/trash/purge":("传入 items 或可清除的空组 archive，二选一。须确认 confirm 为 true。","Send items or one archive with can_forget=true. Requires confirm=true."),
    "/trash/preview":("传入 folder 或 items，二选一。返回受影响的场景和确认令牌。","Supply either folder or items for a preview and confirmation token."),
    "/trash":("原样提交预览参数和 token。范围变化后须重新核对。","Resubmit the preview parameters with token. Review again if the scope changes."),
    "/assets/move":("每项附上当前 rev。任一资产冲突会撤销整批移动。","Send each asset's current rev. A conflict cancels the entire move."),
    "/scene-import":("file 是览库 ZIP；plan 是 JSON 字符串。选择任一场景或独立资产，并指定新建条目的存放位置。",
                      "Send a LAN-COVE ZIP as file and the selection as JSON text in plan. Select a scene or independent asset and give destinations for new records."),
    "/scene-import/matches":("使用包中固定身份、成员名、大小及 SHA-256 查找可复用版本。","Use the pinned package identity, member names, lengths and SHA-256 digests to check for reuse."),
}
RESPONSES = {
    "Directories":{"directories":[{"key":"d"*64,"name":"Studio","current":True,"asset_count":1,"scene_count":0}]},
    "LocalAddress":{"url":"http://127.0.0.1:49152/"},
    "Info":OWNER_INFO,"Id":{"id":FOLDER},"Folder":GROUP,"Asset":ITEM,
    "Page":{"items":[{**FIELDS,"bytes":len(CONTENT)}],"total":1,"offset":0,"limit":48},
    "SceneUsage":{"items":[{"id":"f"*32,"name":"Studio scene","version":1,"count":2}],"unreadable":0},
    "TrashPlan":{"groups":1,"count":1,"subgroups":[],"names":["Notes"],"grants":0,"items":[],"unreadable":0,"scenes":0,"token":"e"*64},
    "PurgeReceipt":{"count":1},
    "TrashReceipt":{"count":1,"archive":FOLDER},
    "RecycledGroups":{"items":[{"id":FOLDER,"name":"Studio","deleted":"2026-12-14T08:00:00Z","count":1}]},
    "MoveResult":{"folder":FOLDER,"moved":1,"unchanged":0},"Copy":{"path":"D:/Example/Library/exports/notes.txt","digest":DIGEST},
    "Language":{"language":"en"},"Opened":{"opened":True},"Matches":{"matches":{SOURCE_KEY:{"folder":FOLDER}}},
    "ImportReceipt":{"scenes":[{"id":"f"*32,"folder":FOLDER,"sourceIndex":0}],"reusedScenes":[],
                     "assets":[],"reused":[{"id":ASSET,"folder":FOLDER}],"newFileBytes":0},
    "OpenAPI":{"openapi":"3.1.1","info":{"title":"LAN-COVE API · 览库","version":__version__},"paths":{}},
}
ERRORS = {
    400:("请求字段、格式或路径无效。","Invalid field, format or path."),
    401:("需要有效会话。","A valid session is required."),
    403:("当前身份、请求来源或写入标头不允许此操作。","The session, request origin or write header does not permit this operation."),
    404:("找不到请求的资产、版本、组或文件。","The requested record or file was not found."),
    409:("库实例、修订、内容或当前状态有冲突。","The library instance, revision, content or current state conflicts with the request."),
    413:("文件或请求超过大小限制。","The transfer exceeds the accepted size."),
    415:("请求或封面的媒体类型不受支持。","The request or cover has an unsupported media type."),
    416:("无法满足该字节范围。","The requested byte range is unsatisfiable."),
    422:("登记的原件或目录条件未满足。","A registered original or filesystem prerequisite is missing."),
    428:("请提供读取素材时返回的 rev。","Supply the rev from the last asset read."),
    503:("登记的磁盘离线，或暂时无法读取资料库。","The registered disk is offline or the database is unavailable."),
}

def describe_operations(paths,schemas):
    error_schema={"type":"object","properties":{"error":{"type":"string"},"request_id":{"type":"string"}},"required":["error","request_id"]}
    schemas["CatalogError"]=error_schema
    schemas["Info"]["examples"]=[OWNER_INFO,KEY_INFO]
    for path, methods in paths.items():
        for method, operation in methods.items():
            identity = (method.upper(), path)
            title = TITLES[identity]
            operation["x-summary-en"] = title
            operation["summary"] = operation["summary"].replace("素材", "资产")
            operation["x-access-zh"], operation["x-access-en"] = SCOPES.get(
                identity, READ if method == "get" else OWNER
            )
            if path in UNKEYED_WRITES:
                operation["parameters"] = [
                    p for p in operation["parameters"] if p["name"] != "Idempotency-Key"
                ]
            describe_details(identity,operation)

def describe_details(identity,op):
    method,path=identity
    scoped = path in ("/info","/assets","/assets/{id}","/versions/{version}/scene-package",
                      "/versions/{version}/files/{ordinal}","/versions/{version}/cover","/versions/{version}/open/{ordinal}",
                      "/view/{version}/{ordinal}/{relative}") if method=="GET" else identity in {
                          ("POST","/assets"),("POST","/folders"),("POST","/assets/{id}/versions")}
    op["security"]=[{},{"OwnerSession":[]},{"TeamSession":[]}]
    if scoped:
        op["security"].append({"FolderSession":[]})
    if path in ("/openapi.json","/shared-directories") or path.startswith("/desktop/directories") or path in ("/desktop/settings","/versions/{version}/files/{ordinal}/export") or identity==("POST","/desktop/language"):
        op["security"]=[{}]
    is_public=path=="/openapi.json"
    if not is_public:
        op["parameters"].append({"in":"header","name":"X-Library-Instance","schema":{"type":"string"},
            **describe("可选。传入 /info 的 instance_id 以检查连接的库实例。","Optional. Send instance_id from /info to guard against connecting to another library instance.")})
        op["parameters"].append({"in":"header","name":"Accept-Language","schema":{"type":"string"},"example":"en",
            **describe("可选。按 zh-CN 或 en 返回错误信息。已保存的语言 Cookie 优先。","Optional. Request errors in zh-CN or en. A saved language cookie takes precedence.")})
    op["x-idempotency-key"]=any(p["name"]=="Idempotency-Key" for p in op["parameters"])
    for p in op["parameters"]:
        if p["in"]=="path":
            p["example"]={"id":FOLDER if path.startswith("/folders") else ASSET,"version":VERSION,"ordinal":0,"relative":"index.html"}[p["name"]]
        if p["in"]=="query":
            examples={"q":"studio","folder":FOLDER,"extension":"txt","include_children":"1","kind":"text","tag":["studio"],
                      "sort":"new","trash":"0","limit":48,"offset":0,"original":"1","inline":"0","check":"1","items":"scenes"}
            p["example"]=examples[p["name"]]
            notes={
                "original":("1 使用 Version.transfer_files 的 ordinal 读取已登记的外部原件；服务器核验大小及 SHA-256。默认读取 Version.files。",
                            "Use 1 with an ordinal from Version.transfer_files to download a registered external original after size and SHA-256 verification. The default reads Version.files."),
                "inline":("1 请求浏览器内查看；活动内容仍按附件下载。","Use 1 for inline display. Active content is sent as an attachment."),
                "check":("1 验证场景及依赖，返回 JSON 模型计数。省略以下载 ZIP。","Use 1 to validate the scene and dependencies and return a JSON model count. Omit to download the ZIP."),
                "folder":("使用组 ID；unassigned 表示未分组。","Use a folder ID, or unassigned for ungrouped assets."),
                "include_children":("0 仅当前组，默认 1 包括子组。","0 searches the exact group. The default 1 includes descendants."),
                "tag":("可重复传参，资产须包含每个指定标签。","Repeat to require every specified tag."),
                "trash":("1 读取回收站。目录密钥与局域网访客不能读取回收站。","Use 1 for recycled assets. Folder keys and LAN guests cannot browse the recycle bin."),
            }
            if p["name"] in notes: p.update(describe(*notes[p["name"]]))
        if p["name"]=="Idempotency-Key":
            p["schema"]={"type":"string","maxLength":180}
            p.update(describe("仅对同一请求重试复用；改用不同内容会返回 409。","Reuse only for retries of the same request. Changed content returns 409."))
    request_body=op.get("requestBody")
    if request_body:
        request_body.update(describe(*PAYLOADS.get(path,("使用以下字段"+op["summary"]+"。",op["x-summary-en"]+" using the fields below."))))
        for media,rep in request_body["content"].items():
            example=REQUESTS[identity]
            if media=="multipart/form-data" and path!="/scene-import":
                example={"meta":json.dumps({k:v for k,v in example.items() if k!="paths"},separators=(",",":")),"files":["notes.txt"]}
            rep["example"]=example
    responses=op["responses"]
    success=next(r for code,r in responses.items() if code!="default")
    success["x-description-en"]=op["x-summary-en"]
    for media,rep in success.get("content",{}).items():
        if media=="application/json":
            key=rep["schema"].get("$ref","").split("/")[-1]
            rep["example"]=RESPONSES[key] if key else {"models":2}
    if path=="/folders/{id}" and method=="PATCH":
        success["content"]["application/json"]["example"]={**GROUP,"name":"Studio A"}
    if path=="/assets/{id}" and method in ("PATCH","DELETE"):
        success["content"]["application/json"]["example"]={**ITEM,"rev":3,**({"name":"Edited notes"} if method=="PATCH" else {"deleted":STAMP})}
    if path=="/versions/{version}/scene-package":
        success.update(describe("默认返回附件 ZIP。check=1 返回包内模型数量。","Returns a ZIP attachment by default. check=1 returns the number of packaged models."))
    if is_public:
        success.update(describe("返回完整 OpenAPI 文档。下方示例仅展示顶层结构。","Returns the complete OpenAPI document. The example shows the top-level structure."))
    if path=="/versions/{version}/open/{ordinal}":
        success["headers"]["Location"]["example"]="/api/v1/view/"+VERSION+"/0/index.html"
    if path in ("/versions/{version}/files/{ordinal}","/view/{version}/{ordinal}/{relative}"):
        content=success["content"]
        content["*/*"]=content.pop("application/octet-stream")
        content["text/plain"]={"schema":{"type":"string"},"example":CONTENT}
        responses["206"]={**describe("返回请求范围内的文件字节。","Returns the requested range of file bytes."),"content":{"*/*":content["*/*"]}}
        responses["304"]=describe("缓存校验一致。","The cache validator matches.")
    codes=set() if is_public else {401,403,409,503}
    if method!="GET" or path=="/assets": codes.add(400)
    if "{" in path: codes.add(404)
    if request_body and "application/json" in request_body["content"] and path!="/desktop/language": codes.add(415)
    if path in ("/assets","/assets/{id}/versions","/scene-import","/scene-import/matches") and method=="POST": codes.add(413)
    if method!="GET" and (path.startswith("/assets/{id}") or path in ("/assets/move","/trash","/trash/preview","/trash/purge")): codes.add(428)
    if path in ("/versions/{version}/files/{ordinal}","/view/{version}/{ordinal}/{relative}"): codes.add(416)
    if path=="/versions/{version}/files/{ordinal}": codes.add(422)
    if path=="/versions/{version}/cover": codes.add(415)
    for code in ["default",*sorted(codes)]:
        zh,en=ERRORS.get(code,("请求未完成。请使用请求编号查询原因。","The request failed. Use the request ID to find the cause."))
        responses[str(code)]={**describe(zh,en),"content":{"application/json":{"schema":{"$ref":"#/components/schemas/CatalogError"},
            "example":{"error":zh,"request_id":"1"*32}}}}
    for response in responses.values():
        response.setdefault("headers",{})["X-Request-ID"]={"schema":{"type":"string"},"description":"服务生成的请求编号 / Server-generated request identifier."}
