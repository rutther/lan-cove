// Every example uses the origin of the installation serving this manual.
export function guides(english, origin) {
  const t = (zh, en) => english ? en : zh;
  const base = origin + "/api/v1";
  const readInfo = 'Invoke-RestMethod "' + base + '/info"';
  const listModels = 'curl --get "' + base + '/assets" --data-urlencode "kind=model" --data-urlencode "q=输送"';
  const download = [
    '$base = "' + base + '"',
    '$items = (Invoke-RestMethod "$base/assets?kind=model&limit=1").items',
    'if (!$items) { throw "No visible models" }',
    '$asset = Invoke-RestMethod "$base/assets/$($items[0].id)"',
    '$version = $asset.versions | Where-Object id -eq $asset.version',
    '$file = $version.files | Where-Object name -like "*.glb" | Select-Object -First 1',
    'if (!$file) { throw "This version has no GLB file" }',
    '$out = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString() + ".glb")',
    'Invoke-WebRequest "$base/versions/$($version.id)/files/$($file.ordinal)" -OutFile $out',
    '$sha = [System.Security.Cryptography.SHA256]::Create()',
    '$stream = [IO.File]::OpenRead($out)',
    'try { $digest = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace("-", "") }',
    'finally { $stream.Dispose(); $sha.Dispose() }',
    'if ($digest -ne $file.digest) { throw "Digest mismatch" }',
    '$out'
  ].join("\n");
  const write = [
    '$base = "' + base + '"',
    '$retryKey = [guid]::NewGuid().ToString()',
    '$headers = @{"X-Library-Request"="1"; "Idempotency-Key"=$retryKey}',
    '$asset = Invoke-RestMethod -Method Post -Uri "$base/assets" -Headers $headers -ContentType "application/json" -Body \'{"name":"Conveyor A","kind":"model"}\'',
    'Invoke-RestMethod "$base/assets/$($asset.id)"'
  ].join("\n");
  return [
    {id:"start", title:t("快速开始","Quick start"), heading:t("览库 API","LAN-COVE API"), blocks:[
      t("从当前资料库读取设备模型、场景和固定版本，或使用获准的账号写入数据。先在运行览库的电脑上检查连接。","Read equipment models, scenes and pinned versions from this library. Start on the computer running LAN-COVE and inspect your session before writing."),
      {code:readInfo, label:"PowerShell"}, {code:'curl "' + base + '/info"', label:"curl"},
      t("检查返回的 library_name、instance_id 和 can_create。相同端口在另一台电脑上可能对应另一份库。资产目录使用 /api/v1，作品、快照、交付与存储使用 /api/v2。","Check library_name, instance_id and can_create in the result. The same port on another computer can point to a different library. The asset catalog uses /api/v1. Works, snapshots, deliveries and storage use /api/v2."),
      {to:"files", text:t("查找并下载模型原件","Find and download an original model")},{to:"access",text:t("连接局域网和项目代理","LAN sessions and project agents")}]},
    {id:"access", title:t("身份与权限","Authentication and access"), blocks:[
      t("本机管理地址使用服务电脑身份。局域网访客使用自己的访问密钥或已登录会话，能看到哪些组、能否下载和写入由该会话决定。浏览器同源请求沿用当前会话。终端或 Agent 必须建立自己的授权会话。","The loopback management address uses the host computer’s identity. LAN visitors use their own key or session. That identity determines visible groups, downloads and writes. Same-origin browser requests use the signed-in session. A terminal or agent needs its own authorized session."),
      t("写请求带 X-Library-Request: 1。项目代理使用授予该项目的 Bearer 令牌调用指定 v2 接口。先读 /api/v2/info 核对 library_id，把密钥和会话凭据留在所属服务。","Send X-Library-Request: 1 on writes. A project agent uses its scoped bearer token on permitted v2 endpoints. Check library_id using /api/v2/info and keep credentials on their originating service."),
      {href:"/llms.txt",text:t("从首页链接发现 Agent 操作指南","Agent discovery and operating guide")}]},
    {id:"files", title:t("查询与下载","Query and download"), blocks:[
      t("按设备名称和类型搜索。列表使用 offset、limit 和 total 翻页；重复传入 tag 取交集。size-desc 按当前版本文件大小降序排列。名称供人查找，引用和下载使用 ID。","Search by equipment name and kind. Paginate using offset, limit and total. Repeat tag to intersect filters. Use sort=size-desc to order by current version bytes. Search by name and use IDs for references and downloads."),{code:listModels,label:"curl"},
      t("在含有 GLB 模型的测试库中运行下例。它读取详情，锁定列表所指的版本，将该版第一个 GLB 写入临时路径，并核对 SHA-256。","Run this in a test library containing a GLB model. It reads the detail, pins the listed version, writes its first GLB to a temporary file and verifies SHA-256."),{code:download,label:"PowerShell"},{to:"scene",text:t("定位引用此版本的场景","Trace a version into a scene")}]},
    {id:"import",title:t("创建资产与版本","Create assets and versions"),blocks:[
      t("在有创建权限的测试库运行此例，新增一条设备记录并读回。重试同一次写入时复用原请求键和请求体。上传首版文件时使用 multipart/form-data，meta 为 JSON 字符串，同一版本的每个文件各传一次 files。","Run this in a writable test library to create an equipment record and read it back. Retry the same write with the original key and body. To attach files, use multipart/form-data with a JSON string in meta and repeat files once per file."),{code:write,label:"PowerShell"},
      t("修改资产时带刚读取的 rev。新增版本使用 POST /assets/{id}/versions，并提交该版本需要的完整文件集。收到 409 时先读取最新修订并比较变更。","Send the last read rev when editing. POST /assets/{id}/versions takes a complete file set for the new version. On a 409 read the latest revision and compare changes.") ]},
    {id:"groups",title:t("资产分组","Asset groups"),blocks:[
      t("在 /info 返回的 folders 中按完整祖先路径找到组 ID。GET /assets?folder=unassigned 返回未分组记录；include_children=0 只返回所选组直接包含的资产。不同分支可有同名组。","Find the folder ID by its full ancestor path in /info. GET /assets?folder=unassigned lists ungrouped records. include_children=0 restricts a query to direct members. Different branches can share a name."),
      t("POST /assets/move 每次最多接收 100 项，items 包含每项的 id 和 rev，folder 为目标组 ID 或 null。任一项冲突时整批撤回。移动归属后仍用原版本定位文件。","POST /assets/move accepts up to 100 items, each with id and rev, plus a destination folder ID or null. A conflicting revision rolls back the batch. Files keep their pinned version after a move.")]},
    {id:"component",title:t("Web 组件","Web components"),blocks:[
      t("查询 kind=component，使用同一版本的 files[].name 还原相对路径，按 digest 校验内容。entry_ordinal 指向 HTML 入口，null 表示入口尚未确定。源组件可能需要项目自己的构建工具。","Search kind=component. Restore relative paths from files[].name within one version and verify each digest. entry_ordinal identifies the HTML entry point. A null value means it is undetermined. Source components may need their project’s build tools.") ]},
    {id:"scene",title:t("场景与依赖","Scenes and dependencies"),blocks:[
      t("GET /assets?kind=scene 列出场景。读取固定版本第 0 个文件 scene.json，可核查每个实例的 id、version、ordinal、systemPath 和变换。position 使用米，Y 轴向上；rotation 使用 XYZ 局部欧拉角，以度为单位。","GET /assets?kind=scene lists scenes. Read file 0 (scene.json) from a pinned version to inspect instance id, version, ordinal, systemPath and transforms. Positions use meters with Y up. Rotations use XYZ local Euler angles in degrees."),
      t("管理员用 GET /assets/{id}/scene-usage 查模型在哪些场景被使用。用 GET /versions/{version}/scene-package?check=1 预检依赖，再去掉 check 下载 ZIP。一个模型摆放多次会保留每个实例及其坐标。","Administrators can use GET /assets/{id}/scene-usage to locate a model’s scene references. Check dependencies with GET /versions/{version}/scene-package?check=1, then omit check to download the ZIP. Repeated placements retain individual instance IDs and transforms.") ]},
    {id:"errors",title:t("错误与重试","Errors and retries"),blocks:[
      t("400 检查输入。401 检查会话。403 核对当前身份、目录范围、下载权限和写请求头。404 核对对象和版本是否在当前可见范围。","400: inspect the input. 401: check the session. 403: verify the identity, folder scope, download rights and write header. 404: verify that the object and version are visible."),
      t("409 核对修订号、名称和幂等键。413 表示超过请求大小限制。428 表示需要当前修订号。保留原请求键，仅在接口支持幂等时重试同一次写入。","409: check revisions, names and idempotency keys. 413: the request exceeds the size limit. 428: supply the current revision. Retry an identical write with its original key only on endpoints that support idempotency.") ]}
  ];
}
