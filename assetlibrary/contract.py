"""OpenAPI contract for the local catalog."""
from . import __version__, catalog


def contract():
    string={"type":"string"}
    integer={"type":"integer"}
    nullable={"type":["string","null"]}
    def obj(props,required=()):
        return {"type":"object","properties":props,"required":list(required)}
    def array(items):
        return {"type":"array","items":items}
    def ref(name):
        return {"$ref":"#/components/schemas/"+name}
    def json_body(schema):
        return {"required":True,"content":{"application/json":{"schema":schema}}}
    meta=obj({"name":string,"folder":nullable,"description":string,"kind":{"enum":list(catalog.MEDIA)},"tags":array(string),"paths":array(string),"note":string})
    file=obj({"preview_mode":string,"ordinal":integer,"version":string,"name":string,"type":string,"size":integer,"digest":string,"path":string,"source":nullable})
    version=obj({"entry_ordinal":{"type":["integer","null"]},"id":string,"num":integer,"note":string,"created":string,"files":array(ref("File"))})
    fields={"id":string,"rev":integer,"name":string,"description":string,"folder":nullable,"kind":string,"number":integer,"version":nullable,"preview":nullable,
            "filename":nullable,"version_date":nullable,"tags":array(string),"deleted":nullable,"modified":string}
    base=obj(fields,fields)
    summary={"allOf":[ref("AssetFields"),obj({"bytes":{"type":["integer","null"],"description":"列表中当前版本的可见文件大小，按内容去重，含场景引用的模型。旧场景清单离线时为 null。"}},["bytes"])]}
    asset={"allOf":[ref("AssetFields"),obj({"versions":array(ref("Version"))},["versions"])]}
    revision=obj({"rev":integer},["rev"])
    color={"type":["string","null"],"pattern":"^#[0-9a-fA-F]{6}$"}
    folder=obj({"id":string,"name":string,"parent":nullable,"color":color})
    asset["allOf"][1]["properties"]["ingest_notes"]=array(string)
    visible_folder=obj({**folder["properties"],"path":array(string),"color_order":integer,"automatic_color":color})
    info=obj({"version":string,"revision":string,"build_number":{"type":"integer"},"build_commit":string,"ingest_guide":string,"ingest_summary":string,"root":nullable,"local":{"type":"boolean"},"empty_folders":array(string),"folders":array(visible_folder),
              "tags":array(obj({"id":string,"name":string,"count":integer})),"saved":array(obj({"id":string,"name":string,"query":string})),"types":{"type":"object"},"counts":{"type":"object"},"trash":integer,
              "unassigned":integer,"scene_limit":integer,"scene_counts":{"type":"object","additionalProperties":integer},"features":array(string)})
    for name in ("local","development_checkout","desktop_settings","local_directories","access_key","restricted_folders","can_download","can_create","can_group","can_upload","can_manage","guest"):
        info["properties"][name]={"type":"boolean"}
    info["properties"].update(instance_id=string,library_name=nullable,member_name=string,
        counts={"type":"object","additionalProperties":integer},types={"type":"object","additionalProperties":string})
    runner=obj({"installed":{"type":"boolean"},"version":string,"cwd":string,"argv":array(string)},
               ["installed","version","cwd","argv"])
    info["properties"]["modeling"]=obj({"guide":string,"submit":string,
        "local_runner":{"oneOf":[runner,{"type":"null"}],
                        "description":"仅供可信的本机主账号发现本地工具，不接受远程执行。"}},
        ["guide","submit","local_runner"])
    info["required"]=list(info["properties"])
    version["properties"].update(transfer_origin=string,transfer_files=array(obj({"name":string,"digest":string,"size":integer,"ordinal":integer},["name","digest","size","ordinal"])))
    file["required"]=["preview_mode","ordinal","version","name","type","size","digest"]
    version["required"]=["entry_ordinal","id","num","note","created","files"]
    schemas={"AssetFields":base,"Summary":summary,"Asset":asset,"File":file,"Version":version,"Folder":folder,"Revision":revision,"Metadata":meta,
             "Page":obj({"items":array(ref("Summary")),"total":integer,"offset":integer,"limit":integer}),"Info":info,"Id":obj({"id":string})}
    paths={}
    def endpoint(path,method,desc,out="Id",*,body=None,code=200,query=None,media=None):
        import re
        pars=[{"name":n,"in":"path","required":True,"schema":integer if n=="ordinal" else string} for n in re.findall(r"\{(\w+)\}",path)]
        pars.extend({"in":"query","name":n,"schema":s,"explode":True,"style":"form"} for n,s in (query or {}).items())
        if method!="get":
            pars.extend([{"in":"header","name":"X-Library-Request","required":True,"schema":{"type":"string","enum":["1"]}},
                         {"in":"header","name":"Idempotency-Key","schema":string}])
        response={"description":desc}
        if media: response["content"]={media:{"schema":{"type":"string","format":"binary"}}}
        elif code!=302: response["content"]={"application/json":{"schema":ref(out)}}
        else: response["headers"]={"Location":{"schema":string}}
        op={"summary":desc,"parameters":pars,"responses":{str(code):response,"default":{"description":"输入、权限、并发或存储错误",
             "content":{"application/json":{"schema":obj({"error":string})}}}}}
        if body:op["requestBody"]=body
        paths.setdefault(path,{})[method]=op
    def upload(schema):
        return {"required":True,"content":{"application/json":{"schema":schema},"multipart/form-data":{"schema":obj(
            {"meta":{"type":"string","description":"JSON 编码的元数据"},"files":array({"type":"string","format":"binary"})},["meta"])}}}
    endpoint("/info","get","资料库、目录、类型与标签","Info")
    endpoint("/versions/{version}/scene-package","get","按固定版本打包场景、模型、附件和离线预览",media="application/zip",query={"check":{"enum":["1"]}})
    paths["/versions/{version}/scene-package"]["get"]["responses"]["200"]["content"]["application/json"]={"schema":obj({"models":integer})}
    schemas["SceneUsage"]=obj({"items":array(obj({"id":string,"name":string,"version":integer,"count":integer})),"unreadable":integer})
    endpoint("/assets/{id}/scene-usage","get","管理员查看引用此素材的场景版本","SceneUsage")
    endpoint("/folders","post","新建资产组","Folder",body=json_body(obj({"name":string,"parent":nullable,"color":color},["name"])),code=201)
    endpoint("/folders/{id}","delete","删除空组")
    endpoint("/folders/{id}","patch","编辑资产组名称、上级或颜色","Folder",body=json_body(obj({"name":string,"parent":nullable,"color":color,"previous":obj({"name":string,"parent":nullable,"color":color},["name","parent"])},["previous"])))
    endpoint("/filters","post","保存常用筛选",body=json_body(obj({"name":string,"query":string},["name","query"])),code=201)
    endpoint("/filters/{id}","delete","移除常用筛选")
    endpoint("/tags/{id}","patch","全库重命名标签",body=json_body(obj({"name":string},["name"])))
    endpoint("/tags/{id}","delete","移除标签及其关联")
    endpoint("/assets","get","查询素材","Page",query={"q":string,"extension":string,"folder":{"type":"string","description":"资产组 ID，或 unassigned 查未分组素材"},
             "include_children":{"enum":["0","1"],"default":"1","description":"0 只查所选组，1 同时查子组"},"kind":{"enum":list(catalog.MEDIA)},"tag":array(string),"sort":{"enum":["new","name","old","size-desc","size-asc"]},"trash":{"enum":["0","1"]},"limit":{"type":"integer","minimum":1,"maximum":100},"offset":integer})
    move_items=array(obj({"id":string,"rev":integer},["id","rev"]))|{"minItems":1,"maxItems":100}
    trash_items = {**move_items, "maxItems":1000}
    target = obj({"folder":string, "items":trash_items})
    target["oneOf"] = [{"required":["folder"]}, {"required":["items"]}]
    schemas["TrashPlan"] = obj({**schemas["SceneUsage"]["properties"], "token":string,
        "groups":integer, "count":integer, "scenes":integer, "grants":integer, "subgroups":array(string), "names":array(string)})
    schemas["TrashReceipt"] = obj({"count":integer, "archive":nullable})
    schemas["RecycledGroups"] = obj({"items":array(obj({"id":string,"name":string,"deleted":string,"count":integer,"can_forget":{"type":"boolean"}}))})
    endpoint("/trash/preview","post","核对删除范围及场景引用","TrashPlan", body=json_body(target))
    endpoint("/trash","post","按已核对的范围移入回收站","TrashReceipt", body=json_body({
        **target,"properties":{**target["properties"],"token":string},"required":["token"]}))
    schemas["PurgeReceipt"] = obj({"count":integer},["count"])
    purge = obj({"items":{**trash_items,"maxItems":500},"archive":string,
                 "confirm":{"const":True,"type":"boolean"}}, ["confirm"])
    purge["oneOf"] = [{"required":["items"]}, {"required":["archive"]}]
    endpoint("/trash/purge","post","彻底删除回收站资产及所有版本，或单独清除空组","PurgeReceipt",body=json_body(purge))
    endpoint("/trash/folders","get","查看已删除的资产组","RecycledGroups")
    endpoint("/trash/folders/{id}/restore","post","恢复资产组和随组删除的资产")
    schemas["MoveResult"]=obj({"folder":nullable,"moved":integer,"unchanged":integer},["folder","moved","unchanged"])
    endpoint("/assets/move","post","一次移动所选素材，任一修订冲突时全部撤回","MoveResult",
             body=json_body(obj({"folder":nullable,"items":move_items},["folder","items"])))
    endpoint("/assets","post","创建素材，可同时导入首版","Asset",body=upload({"allOf":[ref("Metadata"),{"required":["name"]}]}),code=201)
    endpoint("/assets/{id}","get","素材及全部固定版本","Asset")
    endpoint("/assets/{id}","patch","编辑素材名称、资产组、类型或标签","Asset",body=json_body(obj({k:v for k,v in (meta["properties"]|revision["properties"]).items() if k not in ("paths","note")},["rev"])))
    endpoint("/assets/{id}","delete","将素材移入回收站","Asset",body=json_body(revision))
    endpoint("/assets/{id}/restore","post","从回收站恢复素材","Asset",body=json_body(revision))
    endpoint("/assets/{id}/versions","post","添加一版完整文件集","Asset",body=upload(obj({"rev":integer,"note":string,"paths":array(string),"scene_base":string,"omit_files":array(integer)},["rev"])),code=201)
    endpoint("/assets/{id}/versions/{version}/restore","post","用历史文件创建新版本","Asset",body=json_body(revision),code=201)
    endpoint("/versions/{version}/files/{ordinal}","get","固定版本的文件字节",query={"inline":{"enum":["0","1"]}},media="application/octet-stream")
    schemas["Copy"]=obj({"path":string,"digest":string})
    endpoint("/versions/{version}/files/{ordinal}/export","post","生成独立的原名文件副本","Copy",body=json_body(obj({"reveal":{"type":"boolean"}})))
    endpoint("/versions/{version}/cover","get","版本预览图",media="image/*")
    endpoint("/versions/{version}/open/{ordinal}","get","打开隔离的网站预览",code=302)
    schemas["Opened"]=obj({"opened":{"type":"boolean"}},["opened"])
    lang={"enum":["en","zh-CN"]}
    schemas["Language"]=obj({"language":{"enum":["en","zh-CN",None]}},["language"])
    endpoint("/desktop/settings","post","打开本机桌面设置","Opened")
    directory_item = obj({"id":string,"name":string,"folder":nullable,"folder_id":nullable,"kind":string,
                          "filename":nullable,"version":nullable,"number":{"type":["integer","null"]},
                          "preview":nullable,"bytes":{"type":["integer","null"]},"modified":string,"tags":array(string),"filenames":array(string)},["id","name"])
    directory = obj({"key":nullable, "name":string, "root":string, "current":{"type":"boolean"},
                     "asset_count":integer, "scene_count":integer, "trash":integer, "empty_folders":array(string), "has_dependencies":{"type":"boolean"}, "folders":array(visible_folder),
                     "items":array(directory_item)},["key","name","current"])
    schemas["Directories"] = obj({"directories":array(directory)},["directories"])
    schemas["LocalAddress"] = obj({"url":string,"dependencies":obj({"items":array({"type":"object"}),"next":{"type":["array","null"],"items":string}}),"asset":obj({"id":string,"name":string,"versions":array(version)})},["url"])
    endpoint("/shared-directories","get","查看访客可访问的共享目录和资产","Directories",query={"items":{"enum":["assets","scenes"]}})
    endpoint("/desktop/directories","get","查看本机文件目录和可用内容","Directories",query={"items":{"enum":["assets","scenes"]}})
    endpoint("/desktop/directories/{id}/open","post","在本机打开已登记目录","LocalAddress",body=json_body(obj({"asset":string,"dependencies":array(string)})))
    endpoint("/desktop/directories/{id}/covers/{version}","get","读取已登记目录的版本预览图",media="image/*")
    endpoint("/desktop/language","get","读取桌面语言偏好","Language")
    endpoint("/desktop/language","post","保存桌面语言偏好","Language",body=json_body(obj({"language":lang},["language"])))
    checked_file=obj({"name":string,"hash":string,"size":integer},["name","hash","size"])
    match_file=obj({"key":string,"originKey":string,"hash":string,"size":integer,"files":array(checked_file)},["key"])
    match_file["anyOf"]=[{"required":["hash","size"]},{"required":["files"]}]
    schemas["Matches"]=obj({"matches":{"type":"object","additionalProperties":obj({"folder":nullable,"extend":{"type":"boolean"}})}},["matches"])
    endpoint("/scene-import/matches","post","预览已有场景依赖和独立资产","Matches",body=json_body(obj({"models":array(match_file)},["models"])))
    dest=obj({"mode":{"enum":["folder","new","original"]},"id":nullable,"parent":nullable,"name":string},["mode"])
    plan=obj({"sceneIndices":array(integer),"extraModelKeys":array(string),"sceneDestination":dest,"assetDestination":dest},["sceneIndices","extraModelKeys"])
    schemas["ImportPlan"]=plan
    location={"id":string,"folder":nullable}
    places=obj(location,location)
    scene_place=obj(location|{"sourceIndex":integer},["id","folder","sourceIndex"])
    schemas["ImportReceipt"]=obj({"assets":array(places),"reused":array(places),"scenes":array(scene_place),"reusedScenes":array(scene_place),
                                  "completedAssets":array(string),"newFileBytes":integer},["assets","reused","scenes","reusedScenes","newFileBytes"])
    endpoint("/scene-import","post","将所选场景和资产加入当前资料库","ImportReceipt",code=201,
             body={"required":True,"content":{"multipart/form-data":{"schema":obj({"file":{"type":"string","format":"binary"},
                 "plan":{"type":"string","contentMediaType":"application/json","contentSchema":ref("ImportPlan")}},["file","plan"])}}})
    endpoint("/view/{version}/{ordinal}/{relative}","get","读取隔离预览中的相对资源",media="application/octet-stream")
    paths["/versions/{version}/files/{ordinal}"]["get"]["parameters"].append({"in":"query","name":"original","schema":{"enum":["0","1"]},"description":"1 reads the verified external original."})
    schemas["OpenAPI"]={"type":"object","required":["openapi","info","paths"],"properties":{"openapi":string,"info":{"type":"object"},"paths":{"type":"object"}}}
    endpoint("/openapi.json","get","读取接口定义","OpenAPI")
    from .catalog_reference import describe_operations, SECURITY_SCHEMES
    describe_operations(paths,schemas)
    return {"openapi":"3.1.1","info":{"title":"LAN-COVE API · 览库","version":__version__},"externalDocs":{"description":"LAN-COVE agent guide","url":"/llms.txt"},"servers":[{"url":"/api/v1"}],"paths":paths,"components":{"schemas":schemas,"securitySchemes":SECURITY_SCHEMES}}
