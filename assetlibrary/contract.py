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
    summary=obj({"id":string,"rev":integer,"name":string,"description":string,"folder":nullable,"kind":string,"number":integer,"version":nullable,"preview":nullable,
                 "tags":array(string),"deleted":nullable,"modified":string})
    asset={"allOf":[ref("Summary"),obj({"versions":array(ref("Version"))},["versions"])]}
    revision=obj({"rev":integer},["rev"])
    color={"type":["string","null"],"pattern":"^#[0-9a-fA-F]{6}$"}
    folder=obj({"id":string,"name":string,"parent":nullable,"color":color})
    asset["allOf"][1]["properties"]["ingest_notes"]=array(string)
    visible_folder=obj({**folder["properties"],"path":array(string)})
    info=obj({"version":string,"ingest_guide":string,"ingest_summary":string,"root":nullable,"local":{"type":"boolean"},"folders":array(visible_folder),
              "tags":array(obj({"id":string,"name":string,"count":integer})),"saved":array(obj({"id":string,"name":string,"query":string})),"types":{"type":"object"},"counts":{"type":"object"},"trash":integer,
              "unassigned":integer,"scene_limit":integer,"scene_counts":{"type":"object","additionalProperties":integer},"features":array(string)})
    schemas={"Summary":summary,"Asset":asset,"File":file,"Version":version,"Folder":folder,"Revision":revision,"Metadata":meta,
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
             "include_children":{"enum":["0","1"],"default":"1","description":"0 只查所选组，1 同时查子组"},"kind":{"enum":list(catalog.MEDIA)},"tag":array(string),"sort":{"enum":["new","name","old"]},"trash":{"enum":["0","1"]},"limit":{"type":"integer","minimum":1,"maximum":100},"offset":integer})
    schemas["MoveResult"]=obj({"folder":nullable,"moved":integer,"unchanged":integer},["folder","moved","unchanged"])
    move_items=array(obj({"id":string,"rev":integer},["id","rev"]))|{"minItems":1,"maxItems":100}
    endpoint("/assets/move","post","一次移动所选素材，任一修订冲突时全部撤回","MoveResult",
             body=json_body(obj({"folder":nullable,"items":move_items},["folder","items"])))
    endpoint("/assets","post","创建素材，可同时导入首版","Asset",body=upload({"allOf":[ref("Metadata"),{"required":["name"]}]}),code=201)
    endpoint("/assets/{id}","get","素材及全部固定版本","Asset")
    endpoint("/assets/{id}","patch","编辑素材名称、资产组、类型或标签","Asset",body=json_body({"allOf":[ref("Metadata"),ref("Revision")]}))
    endpoint("/assets/{id}","delete","将素材移入回收站","Asset",body=json_body(revision))
    endpoint("/assets/{id}/restore","post","从回收站恢复素材","Asset",body=json_body(revision))
    endpoint("/assets/{id}/versions","post","添加一版完整文件集","Asset",body=upload(obj({"rev":integer,"note":string,"paths":array(string),"scene_base":string,"omit_files":array(integer)},["rev"])),code=201)
    endpoint("/assets/{id}/versions/{version}/restore","post","用历史文件创建新版本","Asset",body=json_body(revision),code=201)
    endpoint("/versions/{version}/files/{ordinal}","get","固定版本的文件字节",query={"inline":{"enum":["0","1"]}},media="application/octet-stream")
    schemas["Copy"]=obj({"path":string,"digest":string})
    endpoint("/versions/{version}/files/{ordinal}/export","post","生成独立的原名文件副本","Copy",body=json_body(obj({"reveal":{"type":"boolean"}})))
    endpoint("/versions/{version}/cover","get","版本预览图",media="image/*")
    endpoint("/versions/{version}/open/{ordinal}","get","打开隔离的网站预览",code=302)
    return {"openapi":"3.1.1","info":{"title":"本地素材库 API","version":__version__},"externalDocs":{"description":"素材入库与系列组织指南","url":"/llms.txt"},"servers":[{"url":"/api/v1"}],"paths":paths,"components":{"schemas":schemas}}
