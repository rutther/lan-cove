"""OpenAPI reference for the production, handoff and local storage blueprints."""

import re

from . import __version__, catalog


def obj(required="", **fields):
    schema = {"type": "object", "properties": fields}
    if required:
        schema["required"] = required.split()
    return schema


def array(item, **options):
    return {"type": "array", "items": item, **options}


def text(example, **options):
    return {"type": "string", "example": example, **options}


def integer(example=1, **options):
    return {"type": "integer", "example": example, **options}


def choices(*values):
    return text(values[0], enum=list(values))


def ref(name):
    return {"$ref": "#/components/schemas/" + name}


def nullable(schema):
    return {"anyOf": [schema, {"type": "null"}]}


ID = text("replace-with-id")
WORK = text("work-01")
SHOT = text("shot-01")
SNAP = text("snapshot-01")
ASSET = text("asset-01")
VERSION = text("asset-version-01")
PROJECT = text("project-01")
LIBRARY = text("library-01")
NAME = text("CIP cleaning station")
MOUNT = text("models/pump.glb", description="Relative member path. Keep all directory components.")
PART = text("pump.glb", description="Member name inside the pinned asset version.")
DIGEST = text("0" * 64, pattern="^[0-9a-f]{64}$", description="Lowercase hexadecimal SHA-256.")
BYTES = integer(1024, minimum=0, description="Byte count.")
REV = integer(1, minimum=1, description="Revision returned by the latest read of this record.")
TIME = text("2026-12-07T09:00:00Z", format="date-time")
BOOL = {"type": "boolean", "example": True}
ABS = text("D:/LAN-COVE/receiving", description="Absolute path on the service computer.")
OFFSET = integer(0, minimum=0, description="Zero-based byte offset.")
READINESS = choices("playback", "editing", "distribution")
OBJ = {"type": "object", "additionalProperties": True}
FREE = {}
BIN = {"type": "string", "format": "binary"}
EMPTY = {"type": "object", "properties": {}}
AUDIENCE = choices("internal", "public", "unknown")
SHOT_FIELDS = obj("id work_id name position", id=SHOT, work_id=WORK, name=NAME, position=integer(0))
WORK_FIELDS = {"id": WORK, "project_id": PROJECT, "name": NAME, "rev": REV, "created": TIME}
MEMBER_FIELDS = {
    "mount": MOUNT,
    "asset_id": ASSET,
    "version_id": VERSION,
    "part_key": PART,
    "role": text("model"),
    "required_for": array(READINESS, minItems=1),
}
SHOT_BINDING = obj(
    "shot_id",
    shot_id=SHOT,
    mounts=array(MOUNT),
    timebase=obj("num den", num=integer(25, minimum=1), den=integer(1, minimum=1)),
    in_tick=integer(0, minimum=0),
    out_tick=integer(25, minimum=1),
    overrides=FREE,
    coverage=FREE,
    evidence=FREE,
)
FROZEN_SHOT = obj("shot_id name order mounts", **(SHOT_BINDING["properties"] | {"name": NAME, "order": integer(0)}))
ROOT_FIELDS = {
    "id": ID,
    "name": NAME,
    "purpose": choices("managed", "external", "cache", "backup", "workspace"),
    "location": nullable(ABS),
    "enabled": integer(1),
    "created": TIME,
}
QUALITIES = {
    "aliases": text("pump"),
    "purpose": text("assembly"),
    "locale": text("en"),
    "role": text("model"),
    "availability": text("managed"),
}
RIGHTS = {
    "version_id": VERSION,
    "audience": AUDIENCE,
    "source_download": choices("team", "owner"),
    "basis": text("Supplier permission"),
}
IMPORT_MODES = choices("managed", "referenced", "source_only")
IMPORT_FILES = obj("name size sha256", name=PART, size=BYTES, sha256=DIGEST)
IMPORT_INPUT = {
    "source_mode": IMPORT_MODES,
    "name": NAME,
    "kind": choices(*catalog.MEDIA),
    "files": array(IMPORT_FILES),
    "root_id": ID,
    "asset_id": ASSET,
    "rev": REV,
    "folder": nullable(ID),
    "tags": array(text("CIP")),
    "description": text("Equipment model"),
    "note": text("Initial ingest"),
    "source": text("Supplier catalogue"),
    "role": text("model"),
    "locale": text("en"),
    "range": text("whole"),
}
OP_KIND = choices("inventory", "verify", "migrate", "backup", "restore", "cleanup")
RESOLVED = {
    "source_kind": choices("managed", "referenced"),
    "version_id": VERSION,
    "part_key": PART,
    "bytes": BYTES,
    "sha256": DIGEST,
}
DELIVERY_OPTIONS = {
    "locale": text("en"),
    "channel": text("review"),
    "scope": choices("playable", "editable"),
    "audience": choices("internal", "public"),
}
USAGE = {
    k: BYTES
    for k in (
        "files_logical",
        "work_logical",
        "trash_logical",
        "managed_bytes",
        "cache_bytes",
        "backup_bytes",
        "workspace_bytes",
        "staged_bytes",
    )
}
USAGE["offline"] = array(NAME, example=[])
SCHEMAS = {
    "Info": obj(
        "library_id instance_id name version schema_version capabilities local ingest_guide",
        library_id=LIBRARY,
        instance_id=ID,
        name=NAME,
        version=text(__version__),
        schema_version=integer(3),
        capabilities=array(text("works")),
        local=BOOL,
        ingest_guide=text("/llms.txt"),
    ),
    "WorkSummary": obj("id project_id name rev created", **WORK_FIELDS),
    "Work": obj("id project_id name rev created shots", **WORK_FIELDS, shots=array(ref("Shot"))),
    "Shot": SHOT_FIELDS,
    "ShotChange": obj("id work", id=SHOT, work=ref("Work")),
    "FrozenFile": obj(
        "mount asset_id version_id part_key role required_for source_kind bytes sha256 ordinal",
        **MEMBER_FIELDS,
        source_kind=choices("managed", "referenced"),
        bytes=BYTES,
        sha256=DIGEST,
        ordinal=integer(0),
    ),
    "Manifest": obj(
        "schema library_id work_id snapshot_id label entry files shots",
        schema=choices("asset-team.work/1"),
        library_id=LIBRARY,
        work_id=WORK,
        snapshot_id=SNAP,
        label=NAME,
        entry=MOUNT,
        files=array(ref("FrozenFile")),
        shots=array(FROZEN_SHOT),
        parent_snapshot_id=SNAP,
        host=FREE,
        coverage=FREE,
        render_settings=FREE,
        source_rights_ref=FREE,
    ),
    "Availability": obj(
        "playable editable missing verified_at",
        playable=BOOL,
        editable=BOOL,
        missing=array(obj("mount required_for", mount=MOUNT, required_for=array(READINESS)), example=[]),
        verified_at=TIME,
    ),
    "Review": obj(
        "seq snapshot_id decision note actor created",
        seq=integer(),
        snapshot_id=SNAP,
        decision=choices("approve", "return"),
        note=text("Checked"),
        actor=ID,
        created=TIME,
    ),
    "Snapshot": obj(
        "id work_id seq parent_id note digest actor created manifest review availability",
        id=SNAP,
        work_id=WORK,
        seq=integer(),
        parent_id=nullable(SNAP),
        note=text("Review build"),
        digest=DIGEST,
        actor=ID,
        created=TIME,
        manifest=ref("Manifest"),
        review=nullable(ref("Review")),
        availability=ref("Availability"),
    ),
    "SnapshotListItem": obj(
        "id seq note created parent_id decision",
        id=SNAP,
        seq=integer(),
        note=text("Review build"),
        created=TIME,
        parent_id=nullable(SNAP),
        decision=nullable(choices("approve", "return")),
    ),
    "Delivery": obj(
        "id seq snapshot_id locale channel recipient scope audience delivered_at recorded_at actor version_number withdrawn",
        id=ID,
        seq=integer(),
        snapshot_id=SNAP,
        **DELIVERY_OPTIONS,
        recipient=text("Maintenance team"),
        delivered_at=TIME,
        recorded_at=TIME,
        actor=ID,
        version_number=integer(),
        withdrawn=nullable(text("Superseded")),
    ),
    "Asset": obj(
        "id name kind folder rev version bytes tags traits",
        id=ASSET,
        name=NAME,
        kind=choices(*catalog.MEDIA),
        description=text("Pump model"),
        folder=nullable(ID),
        rev=REV,
        version=nullable(VERSION),
        number=integer(),
        bytes=nullable(BYTES),
        preview=nullable(DIGEST),
        filename=nullable(PART),
        deleted=nullable(TIME),
        modified=TIME,
        version_date=nullable(TIME),
        tags=array(text("CIP")),
        traits=obj(**QUALITIES, asset_id=ASSET),
        audience=AUDIENCE,
        source_download=choices("team", "owner"),
    ),
    "Rights": obj(
        "version_id audience source_download basis", **RIGHTS, seq=integer(), created=TIME, actor=ID, id=VERSION
    ),
    "Receipt": obj(
        "id work_id shot_id snapshot_id revision evidence coverage actor created payload",
        id=ID,
        work_id=WORK,
        shot_id=SHOT,
        snapshot_id=nullable(SNAP),
        revision=REV,
        evidence=choices("observed", "declared", "planned"),
        coverage=text("Pump layer"),
        actor=ID,
        created=TIME,
        payload=OBJ,
    ),
    "Root": obj("id name purpose location enabled created", **ROOT_FIELDS),
    "Import": obj(
        "id actor mode state options write_root source_root asset_id version_id created files",
        id=ID,
        actor=ID,
        mode=IMPORT_MODES,
        state=choices("running", "paused", "committed", "cancelled"),
        options=obj(
            **{
                k: IMPORT_INPUT[k]
                for k in (
                    "name",
                    "kind",
                    "folder",
                    "tags",
                    "description",
                    "note",
                    "source",
                    "asset_id",
                    "rev",
                    "role",
                    "locale",
                    "range",
                )
            }
        ),
        write_root=nullable(ID),
        source_root=nullable(ID),
        asset_id=nullable(ASSET),
        version_id=nullable(VERSION),
        created=TIME,
        files=array(
            obj("idx name size digest offset", idx=integer(0), name=PART, size=BYTES, digest=DIGEST, offset=OFFSET)
        ),
    ),
    "Operation": obj(
        "id kind state stage options result actor created",
        id=ID,
        kind=OP_KIND,
        state=choices("preflight", "running", "pausing", "paused", "cancelled", "failed_recoverable", "committed"),
        stage=choices("prepared", "copying", "copied", "restored", "switching", "active", "done"),
        options=obj(
            target=ABS,
            archive=ABS,
            root=nullable(ID),
            files=array(
                obj(
                    "name size mtime",
                    name=PART,
                    size=BYTES,
                    mtime=integer(0, description="File modification timestamp in nanoseconds."),
                )
            ),
            reclaimable=BYTES,
            estimated_peak_bytes=BYTES,
        ),
        result=obj(
            **USAGE,
            bytes_processed=BYTES,
            objects_verified=integer(),
            snapshots=integer(),
            external_members=integer(),
            archive=ABS,
            active_root=ABS,
            old_read_only=BOOL,
            freed=BYTES,
            changed=array(PART),
            message=text("The backup volume is offline."),
            recovery=text("Reconnect the volume and resume."),
        ),
        actor=ID,
        created=TIME,
    ),
    "ProductionError": obj(
        "code message detail request_id recoverable",
        code=text("REQUEST_REJECTED"),
        message=text("Request rejected."),
        detail=OBJ,
        request_id=ID,
        recoverable=BOOL,
    ),
    "HttpError": obj("error", error=text("The request could not be processed."), request_id=ID),
}


def sample(schema):
    if "example" in schema:
        return schema["example"]
    if "$ref" in schema:
        return sample(SCHEMAS[schema["$ref"].split("/")[-1]])
    if "anyOf" in schema and "properties" not in schema:
        return None if any(s.get("type") == "null" for s in schema["anyOf"]) else sample(schema["anyOf"][0])
    if schema.get("type") == "array":
        return [sample(schema["items"])]
    properties = schema.get("properties", {})
    return {name: sample(properties[name]) for name in schema.get("required", [])}


def items(schema):
    return obj("items", items=array(schema))


ACCESS = {
    "owner": ("本机库负责人或共享库负责人。", "Local library owner or authenticated shared-library owner."),
    "local": (
        "仅单机模式的本机负责人。共享服务禁用此操作。",
        "Local-mode owner only. This operation is disabled in shared-server mode.",
    ),
    "member": ("本机负责人或已登录的团队成员。", "Local owner or authenticated team member."),
    "project": (
        "本机负责人、团队成员，或该项目的代理凭据。",
        "Local owner, authenticated team member, or bearer grant for the work's project.",
    ),
    "agent": (
        "本机或共享库负责人，或该项目的代理凭据。",
        "Local or shared-library owner, or a grant scoped to the project.",
    ),
    "assigned": (
        "负责人或该项目已分配作业的负责人。",
        "Library owner or team member assigned as a job owner on the project.",
    ),
    "reviewer": (
        "负责人或该项目已分配作业的审看人。",
        "Library owner or team member assigned as a reviewer on the project.",
    ),
    "receipt": (
        "负责人、该项目已分配作业的负责人，或允许提交回执的项目代理。",
        "Library owner, project-assigned job owner, or a project grant with receipt permission.",
    ),
    "info": (
        "本机负责人、已登录团队成员或有效的项目代理凭据。",
        "Local owner, authenticated team member, or active project grant.",
    ),
}
ERRORS = {
    400: ("输入字段、枚举值或 JSON 格式无效。", "Invalid input fields, enumeration value or JSON."),
    401: ("需要有效会话，或项目代理凭据过期。", "A valid session is required or the supplied grant expired."),
    403: (
        "当前身份、服务模式、来源或请求标头不允许此操作。",
        "The identity, server mode, Origin or request headers do not permit the operation.",
    ),
    404: (
        "记录或文件不存在，或不属于授权项目。",
        "The record or member is missing or outside the granted project.",
    ),
    409: (
        "库身份、修订、重试标识、文件内容或当前状态与请求冲突。",
        "Conflicting library identity, revision, retry key, content or state.",
    ),
    413: ("文件块或请求超过允许范围。", "The file chunk or request exceeds the accepted limit."),
    415: ("需要 application/json 请求体。", "The endpoint expects application/json."),
    416: ("所请求的字节范围无法满足。", "The requested byte range is unsatisfiable."),
    422: (
        "依赖、交付校验或目录条件未满足。",
        "A dependency, delivery prerequisite or filesystem requirement was not met.",
    ),
    500: ("服务电脑读写文件失败。", "Server filesystem I/O failed."),
    503: (
        "存储库不可用，或登记的磁盘离线。",
        "The library is unavailable or a registered storage volume is offline.",
    ),
    507: ("可用磁盘空间不足。", "Insufficient free disk space."),
}
CHUNK = 8 * 1024 * 1024
REQUEST_ID_HEADER = {"description": "Correlation ID generated by the server.", "schema": ID}
ERROR_STATUS = {
    "WRONG_LIBRARY": 409,
    "KEY_REUSED": 409,
    "REV_CONFLICT": 409,
    "PREFLIGHT_EXPIRED": 409,
    "SOURCE_CHANGED": 409,
    "OFFSET_MISMATCH": 409,
    "REVIEW_REQUIRED": 422,
    "DEPENDENCY_MISSING": 422,
    "RIGHTS_UNKNOWN": 422,
    "ROOT_OFFLINE": 503,
    "SPACE_INSUFFICIENT": 507,
}


def document():
    paths = {}

    def add(
        method,
        path,
        operation,
        tag,
        zh,
        en,
        result,
        *,
        access="owner",
        body=None,
        query=None,
        required_query=(),
        retry=False,
        status=200,
        errors=(),
        note="",
        codes=(),
        raw=False,
        media=None,
        extra_headers=(),
        request_example=None,
        success_example=None,
        access_note=None,
    ):
        az, ae = ACCESS[access]
        if access_note:
            az += " " + access_note[0]
            ae += " " + access_note[1]
        parameters = []
        for name in re.findall(r"{(\w+)}", path):
            schema = {"idx": integer(0, minimum=0), "offset": OFFSET, "mount": MOUNT, "part": PART}.get(name, ID)
            if name == "key" and path.startswith("/storage/zip-input"):
                schema = text("c0a80101-0000-4000-8000-000000000001", format="uuid")
            parameters.append(
                {"name": name, "in": "path", "required": True, "schema": schema, "example": sample(schema)}
            )
        for name, schema in (query or {}).items():
            parameters.append(
                {
                    "name": name,
                    "in": "query",
                    "required": name in required_query,
                    "schema": schema,
                    "style": "form",
                    "explode": True,
                    "example": sample(schema),
                }
            )

        def header(name, schema, required=False):
            parameters.append({"name": name, "in": "header", "required": required, "schema": schema})

        header("X-Library-ID", text("library-01", description="Optional logical library check against GET /info."))
        header(
            "X-Library-Instance",
            text("instance-01", description="Optional instance guard; a restored copy has a new instance ID."),
        )
        if method != "GET":
            header("X-Library-Request", choices("1"), True)
        if retry:
            header(
                "Idempotency-Key",
                text(
                    "work-order-0001",
                    maxLength=160,
                    description="Reuse the key only for the same actor, method, path and canonical JSON body.",
                ),
            )
        for name, schema in extra_headers:
            header(name, schema, True)
        security = [{}, {"OwnerSession": []}, {"TeamSession": []}]
        if access in ("project", "agent", "receipt", "info"):
            security.append({"ProjectGrant": []})
        if access == "local":
            security = [{}]
        response = {"description": zh, "x-description-en": en}
        if media:
            response["content"] = {media: {"schema": BIN}}
        else:
            response["content"] = {
                "application/json": {
                    "schema": result,
                    "example": success_example if success_example is not None else sample(result),
                }
            }
        responses = {str(status): response}
        if media:
            responses["206"] = {
                "description": "Range request: partial file content.",
                "content": response["content"],
            }
            responses["304"] = {"description": "Matching cache validator; no response body."}
            header("Range", text("bytes=0-1023"))
            header("If-None-Match", text('"cached-etag"'))
        statuses = {401, 403, 409, 500, 503, *errors}
        if media:
            statuses.add(416)
        if body is not None and not raw:
            statuses.update([400, 415])
        for err in sorted(statuses):
            ez, ee = ERRORS[err]
            code = next((c for c in codes if ERROR_STATUS.get(c) == err), None)
            if not code and err in (415, 416, 500, 503):
                example = {"error": ez, "request_id": "request-01"}
            else:
                code = code or {409: "WRONG_LIBRARY", 507: "SPACE_INSUFFICIENT"}.get(err, "REQUEST_REJECTED")
                example = {
                    "code": code,
                    "message": ez,
                    "detail": {},
                    "request_id": "request-01",
                    "recoverable": True,
                }
            responses[str(err)] = {
                "description": ez,
                "x-description-en": ee,
                "content": {
                    "application/json": {
                        "schema": {"oneOf": [ref("ProductionError"), ref("HttpError")]},
                        "example": example,
                    }
                },
            }
        for response_doc in responses.values():
            response_doc["headers"] = {"X-Request-ID": REQUEST_ID_HEADER}
        if media or operation == "manifest":
            responses[str(status)]["headers"]["ETag"] = {
                "description": "Validator for this version.",
                "schema": text('"digest"'),
            }
        if media:
            responses["206"]["headers"].update(ETag=responses[str(status)]["headers"]["ETag"])
            responses["206"]["headers"]["Content-Range"] = {
                "description": "Inclusive returned range and total bytes.",
                "schema": text("bytes 0-1023/2048"),
            }
        op = {
            "operationId": operation,
            "summary": zh,
            "x-summary-en": en,
            "description": note or en,
            "tags": [tag],
            "x-access-zh": az,
            "x-access-en": ae,
            "security": security,
            "parameters": parameters,
            "responses": responses,
            "x-idempotency-key": retry,
        }
        op["x-error-codes"] = list(dict.fromkeys((*codes, "WRONG_LIBRARY", *(("KEY_REUSED",) if retry else ()))))
        if retry:
            op["x-idempotency-zh"] = (
                "可选 Idempotency-Key。同一身份、方法、路径及相同 JSON 内容重试返回原结果。更改内容后复用该键返回 409。"
            )
            op["x-idempotency-en"] = (
                "An optional Idempotency-Key replays the saved result for the same actor, method, path and JSON content. Changed content with the same key returns 409."
            )
        elif method == "GET":
            op["x-idempotency-zh"] = "读取操作可重试。"
            op["x-idempotency-en"] = "Read requests can be repeated."
        elif operation == "chunk":
            op["x-idempotency-zh"] = "以作业、文件、偏移和字节内容识别重复块。重试前可查询已接收偏移。"
            op["x-idempotency-en"] = (
                "The job, file, offset and original bytes identify a repeated chunk. Read the confirmed offset before resuming."
            )
        else:
            op["x-idempotency-zh"] = "此操作不使用 Idempotency-Key。"
            op["x-idempotency-en"] = "This operation does not use Idempotency-Key."
        if body is not None:
            content = {"schema": body}
            if not raw:
                content["example"] = request_example if request_example is not None else sample(body)
            op["requestBody"] = {
                "required": True,
                "content": {"application/octet-stream" if raw else "application/json": content},
            }
        paths.setdefault(path, {})[method.lower()] = op

    add(
        "GET",
        "/info",
        "info",
        "Discovery",
        "读取存储库身份、版本和制作能力",
        "Read library identity, version and capabilities",
        ref("Info"),
        access="info",
        note="Use library_id in X-Library-ID and instance_id in X-Library-Instance when a subsequent request must reach the same active library.",
    )
    add(
        "GET",
        "/openapi.json",
        "spec",
        "Discovery",
        "读取制作与存储接口契约",
        "Read the production and storage OpenAPI contract",
        obj(
            "openapi info servers paths components",
            openapi=text("3.1.0"),
            info=OBJ,
            servers=array(OBJ),
            paths=OBJ,
            components=OBJ,
        ),
    )
    add(
        "GET",
        "/works",
        "works",
        "Works",
        "按项目和名称分页列出作品",
        "List works by project or name",
        obj("items next_cursor", items=array(ref("WorkSummary")), next_cursor=nullable(ID)),
        access="member",
        query={"project": PROJECT, "q": text("CIP"), "cursor": WORK, "limit": integer(30, default=30)},
        errors=(400,),
        note="Rows are ordered by ID. Pass next_cursor as cursor; null ends the list. The server clamps integer limits to 1–100.",
    )
    add(
        "POST",
        "/works",
        "new_work",
        "Works",
        "在已有项目中新建作品",
        "Create a work in an existing project",
        ref("Work"),
        body=obj("project_id name", project_id=PROJECT, name=text("CIP cleaning station", maxLength=180)),
        retry=True,
        status=201,
        errors=(404,),
    )
    add(
        "GET",
        "/works/{key}",
        "get_work",
        "Works",
        "读取作品、修订号和有序镜头",
        "Read a work, its revision and ordered shots",
        ref("Work"),
        access="project",
        errors=(404,),
    )
    add(
        "PATCH",
        "/works/{key}",
        "edit_work",
        "Works",
        "按当前修订重命名作品",
        "Rename a work at its current revision",
        ref("Work"),
        body=obj("name expected_rev", name=NAME, expected_rev=REV),
        retry=True,
        errors=(404,),
        codes=("REV_CONFLICT", "KEY_REUSED"),
    )
    add(
        "GET",
        "/works/{key}/shots",
        "shots",
        "Works",
        "列出作品的镜头顺序",
        "List the work's shots in order",
        items(ref("Shot")),
        access="project",
        errors=(404,),
    )
    for method, path, op, zh, en, required, status in [
        (
            "POST",
            "/works/{key}/shots",
            "new_shot",
            "在指定顺序插入镜头",
            "Insert a shot at a position",
            "name expected_rev",
            201,
        ),
        (
            "PATCH",
            "/works/{key}/shots/{shot}",
            "edit_shot",
            "改名或调整镜头顺序",
            "Rename or reorder a shot",
            "expected_rev",
            200,
        ),
    ]:
        add(
            method,
            path,
            op,
            "Works",
            zh,
            en,
            ref("ShotChange"),
            body=obj(required, expected_rev=REV, name=NAME, position=integer(0, minimum=0)),
            retry=True,
            status=status,
            errors=(404,),
            codes=("REV_CONFLICT", "KEY_REUSED"),
            note="Position is zero-based. Use the rev in the returned work for the next change.",
        )

    frozen_input = obj(
        "expected_rev",
        expected_rev=REV,
        parent_snapshot_id=SNAP,
        label=NAME,
        note=text("Review build"),
        entry=MOUNT,
        files=array(obj("mount asset_id version_id part_key role required_for", **MEMBER_FIELDS), minItems=1),
        shots=array(SHOT_BINDING),
        host=FREE,
        coverage=FREE,
        render_settings=FREE,
        source_rights_ref=FREE,
    )
    frozen_input["anyOf"] = [{"required": ["entry", "files"]}, {"required": ["parent_snapshot_id"]}]
    add(
        "POST",
        "/works/{key}/snapshots",
        "freeze",
        "Snapshots",
        "冻结作品版本和固定文件清单",
        "Freeze a work revision and its pinned files",
        obj("id seq digest rev", id=SNAP, seq=integer(), digest=DIGEST, rev=REV),
        body=frozen_input,
        status=201,
        retry=True,
        access="assigned",
        errors=(404, 422),
        codes=("REV_CONFLICT", "KEY_REUSED"),
        request_example={
            "expected_rev": 1,
            "entry": "models/pump.glb",
            "files": [sample(frozen_input["properties"]["files"]["items"])],
        },
        note="Include entry and files unless inheriting a parent snapshot of this work. Entry must be a playback member. For timecoded shots supply timebase, in_tick and out_tick together.",
    )
    add(
        "GET",
        "/works/{key}/snapshots",
        "versions",
        "Snapshots",
        "列出固定版本及审看结论",
        "List frozen versions and review decisions",
        items(ref("SnapshotListItem")),
        access="project",
        errors=(404,),
    )
    add(
        "GET",
        "/snapshots/{sid}",
        "snapshot",
        "Snapshots",
        "读取固定版本、清单和文件可用性",
        "Read snapshot, manifest and file availability",
        ref("Snapshot"),
        access="project",
        errors=(404,),
    )
    add(
        "GET",
        "/snapshots/{sid}/manifest",
        "manifest",
        "Snapshots",
        "读取规范化 JSON 清单及 ETag",
        "Read the canonical manifest and ETag",
        ref("Manifest"),
        access="agent",
        errors=(404,),
    )
    add(
        "POST",
        "/snapshots/{sid}/reviews",
        "review",
        "Snapshots",
        "记录通过或退回的审看结论",
        "Approve or return a snapshot",
        obj("id decision", id=SNAP, decision=choices("approve", "return")),
        access="reviewer",
        retry=True,
        status=201,
        errors=(404,),
        body=obj(
            "expected_rev decision",
            expected_rev=REV,
            decision=choices("approve", "return"),
            note=text("Updated audio required", maxLength=1500),
        ),
        note="A return requires a note. Each candidate accepts one review decision.",
        codes=("REV_CONFLICT",),
    )
    add(
        "GET",
        "/view/{sid}/{mount}",
        "view",
        "Snapshots",
        "打开快照中指定挂载路径的文件",
        "Open a mounted snapshot file",
        BIN,
        media="*/*",
        access="member",
        errors=(
            404,
            422,
        ),
        codes=("DEPENDENCY_MISSING", "SOURCE_CHANGED", "ROOT_OFFLINE"),
        access_note=(
            "非负责人仅能打开允许取源的播放成员。",
            "Non-owners may open only playback members whose source rights permit access.",
        ),
    )
    add(
        "GET",
        "/works/{key}/compare",
        "compare",
        "Snapshots",
        "比较两个快照的挂载文件与镜头",
        "Compare mounts and shots between two snapshots",
        obj(
            "changes shots entries",
            changes=array(
                obj(
                    "mount left right",
                    mount=MOUNT,
                    left=nullable(ref("FrozenFile")),
                    right=nullable(ref("FrozenFile")),
                )
            ),
            shots=array(array(FROZEN_SHOT)),
            entries=array(MOUNT),
        ),
        access="agent",
        query={"left": SNAP, "right": SNAP},
        required_query=("left", "right"),
        errors=(404,),
    )
    add(
        "POST",
        "/checkouts",
        "checkout",
        "Snapshots",
        "恢复完整快照到新工作目录",
        "Restore a snapshot into a new working directory",
        obj("id entry", id=SNAP, entry=ABS),
        access="local",
        body=obj("library_id snapshot_id target", library_id=LIBRARY, snapshot_id=SNAP, target=ABS),
        retry=True,
        status=201,
        errors=(404, 422),
        codes=("WRONG_LIBRARY", "DEPENDENCY_MISSING"),
        note="The parent must exist and target must be new, outside the active library. The returned entry is an absolute local path.",
    )
    add(
        "POST",
        "/deliveries/preflight",
        "preflight",
        "Deliveries",
        "预检固定版本的交付条件",
        "Preflight a frozen version for delivery",
        obj("id rev availability", id=ID, rev=REV, availability=ref("Availability")),
        body=obj("snapshot_id locale channel scope audience", snapshot_id=SNAP, **DELIVERY_OPTIONS),
        retry=True,
        status=201,
        errors=(404, 422),
        codes=("REVIEW_REQUIRED", "DEPENDENCY_MISSING", "RIGHTS_UNKNOWN"),
        note="Requires approval and intact files. Public delivery also requires public rights. The actor-bound preflight expires after five minutes.",
    )
    add(
        "POST",
        "/deliveries",
        "deliver",
        "Deliveries",
        "登记实际交付对象和时间",
        "Record the actual recipient and delivery time",
        obj("id snapshot_id rev", id=ID, snapshot_id=SNAP, rev=REV),
        body=obj(
            "preflight_id expected_rev recipient delivered_at",
            preflight_id=ID,
            expected_rev=REV,
            recipient=text("Maintenance team"),
            delivered_at=TIME,
        ),
        retry=True,
        status=201,
        errors=(404, 422),
        codes=("PREFLIGHT_EXPIRED", "REV_CONFLICT", "RIGHTS_UNKNOWN", "DEPENDENCY_MISSING"),
        note="Use the rev from preflight and an ISO timestamp including a time zone. The service rechecks the delivery constraints.",
    )
    add(
        "GET",
        "/works/{key}/deliveries",
        "history",
        "Deliveries",
        "查询交付历史或最近有效交付",
        "Read delivery history or the last valid delivery",
        items(ref("Delivery")),
        access="project",
        query={"locale": text("en"), "channel": text("review"), "last_valid": choices("true", "false")},
        errors=(404,),
        note="last_valid=true returns at most one non-withdrawn delivery. History sorts by actual delivery time and sequence, descending.",
    )
    add(
        "POST",
        "/deliveries/{key}/withdraw",
        "withdraw",
        "Deliveries",
        "记录交付撤回原因",
        "Withdraw a delivery and record the reason",
        obj("id rev", id=ID, rev=REV),
        body=obj("expected_rev reason", expected_rev=REV, reason=text("Superseded by V002", maxLength=600)),
        retry=True,
        errors=(404,),
        codes=("REV_CONFLICT",),
    )

    dependency = obj(
        "work_id work_name snapshot_id seq asset version_id num ordinal mount external_part",
        work_id=WORK,
        work_name=NAME,
        snapshot_id=SNAP,
        seq=integer(),
        asset=ASSET,
        version_id=VERSION,
        num=integer(),
        ordinal=integer(0),
        mount=MOUNT,
        external_part=nullable(PART),
    )
    add(
        "GET",
        "/dependency-tree",
        "dependency_tree",
        "Files",
        "分页读取快照中的固定文件引用",
        "Page through pinned snapshot members",
        obj("items next", items=array(dependency), next=nullable(array(ID, minItems=2, maxItems=2))),
        query={"snapshot": SNAP, "mount": MOUNT},
        note="Up to 500 rows per page. Pass both elements of next as snapshot and mount. A null next cursor means the scan is complete.",
    )
    impact = obj(
        "work_id work_name seq snapshot_id shot_id shot mount role",
        work_id=WORK,
        work_name=NAME,
        seq=integer(),
        snapshot_id=SNAP,
        shot_id=nullable(SHOT),
        shot=NAME,
        mount=MOUNT,
        role=text("model"),
    )
    evidence = obj(
        "receipt_id work_id shot_id snapshot_id evidence coverage member role",
        receipt_id=ID,
        work_id=WORK,
        shot_id=SHOT,
        snapshot_id=nullable(SNAP),
        evidence=text("observed"),
        coverage=text("Pump layer"),
        member=PART,
        role=text("model"),
    )
    add(
        "GET",
        "/impact",
        "impact",
        "Files",
        "查询固定资产版本的使用位置与回执",
        "Find snapshot uses and receipt evidence for an asset version",
        obj(
            "items receipts coverage",
            items=array(impact),
            receipts=array(evidence),
            coverage=text("Frozen declarations and recorded host evidence."),
        ),
        query={"version_id": VERSION, "role": text("model")},
        note="Supply version_id to find references. Omitting it produces no matches. Results cover registered snapshots and receipts only.",
    )
    add(
        "GET",
        "/assets",
        "agent_assets",
        "Assets",
        "检索资产及制作属性",
        "Search assets and production traits",
        obj(
            "items total limit offset", items=array(ref("Asset")), total=integer(), limit=integer(48), offset=OFFSET
        ),
        access="agent",
        query={
            "q": text("pump"),
            "extension": text("glb"),
            "folder": text("unassigned"),
            "include_children": choices("1", "0"),
            "kind": choices(*catalog.MEDIA),
            "tag": array(text("CIP")),
            "sort": choices("new", "old", "name", "size-asc", "size-desc"),
            "trash": choices("0", "1"),
            "limit": integer(48, minimum=1, maximum=100, default=48),
            "offset": integer(0, minimum=0, default=0),
            "rights": AUDIENCE,
            **{k: v for k, v in QUALITIES.items() if k != "aliases"},
        },
        errors=(400, 404),
        note="Repeat tag for multiple labels. bytes is the stored-member size in bytes including known scene references. For project grants the result is limited to asset versions pinned in project snapshots.",
    )
    add(
        "PATCH",
        "/assets/{asset}/traits",
        "set_traits",
        "Assets",
        "按修订替换资产制作属性",
        "Replace production traits at an asset revision",
        obj("id", id=ASSET),
        body=obj("expected_rev", expected_rev=REV, **QUALITIES),
        retry=True,
        errors=(404,),
        note="All five text traits are replaced; omitted fields become empty strings. Read the asset again to obtain its incremented rev.",
    )
    add(
        "GET",
        "/assets/{asset}/versions/{vid}/rights",
        "rights",
        "Rights",
        "读取固定版本的当前授权规则",
        "Read the effective rights for an asset version",
        ref("Rights"),
        errors=(404,),
    )
    add(
        "POST",
        "/assets/{asset}/versions/{vid}/rights",
        "update_rights",
        "Rights",
        "追加版本授权依据",
        "Append a version rights decision",
        ref("Rights"),
        body=obj(
            "audience source_download basis",
            audience=AUDIENCE,
            source_download=choices("team", "owner"),
            basis=text("Written supplier permission", maxLength=1500),
        ),
        status=201,
        retry=True,
        errors=(404,),
    )
    add(
        "POST",
        "/agent-grants",
        "issue",
        "Access",
        "签发限时项目代理凭据",
        "Issue a time-limited project grant",
        obj("id token expires_in", id=ID, token=text("<issued-token>"), expires_in=integer(3600)),
        body=obj(
            "project_id",
            project_id=PROJECT,
            seconds=integer(3600, minimum=1, maximum=86400, default=3600),
            allow_receipts=BOOL,
        ),
        status=201,
        errors=(404,),
        note="Only this creation response returns the bearer secret. Issue once and retain securely; retrying issues a separate grant.",
    )
    add(
        "DELETE",
        "/agent-grants/{key}",
        "revoke",
        "Access",
        "吊销指定项目代理凭据",
        "Revoke a project grant",
        obj("id", id=ID),
        body=EMPTY,
        retry=True,
        errors=(404,),
    )
    add(
        "POST",
        "/resolve",
        "resolve",
        "Files",
        "解析固定版本成员为可下载地址",
        "Resolve pinned file members to download URLs",
        items(
            obj(
                "source_kind version_id part_key bytes sha256 file_kind preview_mode url",
                **RESOLVED,
                file_kind=text("model"),
                preview_mode=text("model"),
                url=text("/api/v2/content/asset-version-01/pump.glb"),
            )
        ),
        access="project",
        body=obj(
            "library_id members",
            library_id=LIBRARY,
            members=array(obj("version_id part_key", version_id=VERSION, part_key=PART), maxItems=2000),
        ),
        errors=(404, 422),
        codes=("WRONG_LIBRARY", "DEPENDENCY_MISSING", "SOURCE_CHANGED"),
        access_note=(
            "需要该版本的取源权限；项目代理限快照中固定的版本。",
            "Source rights apply. A project grant can resolve only versions pinned in its project.",
        ),
    )
    add(
        "GET",
        "/content/{vid}/{part}",
        "read_content",
        "Files",
        "下载已解析成员的固定字节",
        "Download a resolved member at its pinned version",
        BIN,
        media="*/*",
        access="project",
        errors=(404, 422),
        codes=("SOURCE_CHANGED", "DEPENDENCY_MISSING", "ROOT_OFFLINE"),
        access_note=("受固定版本的取源权限约束。", "Subject to the version's source-download rights."),
    )
    receipt_members = obj(
        "version_id part_key role", version_id=VERSION, part_key=PART, role=text("model"), sha256=DIGEST
    )
    receipt = obj(
        "work_id shot_id evidence coverage members",
        work_id=WORK,
        shot_id=SHOT,
        snapshot_id=SNAP,
        expected_rev=REV,
        evidence=choices("declared", "observed", "planned"),
        coverage=text("Pump layer of shot 01"),
        members=array(receipt_members, minItems=1),
    )
    receipt["anyOf"] = [{"required": ["snapshot_id"]}, {"required": ["expected_rev"]}]
    add(
        "POST",
        "/receipts",
        "submit_receipt",
        "Handoff",
        "登记宿主应用的镜头使用证据",
        "Record host-application usage evidence for a shot",
        obj("id work_id coverage", id=ID, work_id=WORK, coverage=text("Pump layer of shot 01")),
        access="receipt",
        status=201,
        retry=True,
        body=receipt,
        request_example=sample(receipt) | {"expected_rev": 1},
        errors=(404, 422),
        codes=("REV_CONFLICT", "SOURCE_CHANGED"),
        note="Without a snapshot, expected_rev must match the work. observed evidence requires each member's SHA-256 to match the pinned file.",
    )
    add(
        "GET",
        "/uses",
        "uses",
        "Handoff",
        "读取最近一百条宿主回执",
        "Read the latest 100 host receipts",
        items(ref("Receipt")),
        query={"work_id": WORK},
    )
    add(
        "GET",
        "/audit",
        "audit",
        "Access",
        "读取最近一百条制作审计记录",
        "Read the latest 100 production audit events",
        items(
            obj(
                "seq actor action object_id created",
                seq=integer(),
                actor=ID,
                action=text("POST /api/v2/works"),
                object_id=WORK,
                created=TIME,
            )
        ),
        note="Newest first. For a recorded rejected write, object_id can hold its request identifier.",
    )

    add(
        "GET",
        "/assets/{asset}/versions/{version}/members",
        "members",
        "Files",
        "列出托管成员、外部成员和来源模式",
        "List managed and external files and the source mode",
        obj(
            "members external source_mode",
            members=array(
                obj("part_key sha256 bytes ordinal", part_key=PART, sha256=DIGEST, bytes=BYTES, ordinal=integer(0))
            ),
            external=array(
                obj("part_key bytes sha256 role", part_key=PART, bytes=BYTES, sha256=DIGEST, role=text("original"))
            ),
            source_mode=IMPORT_MODES,
        ),
        access="member",
        errors=(404,),
        note="A referenced or source-only version can contain a managed locator file. Use external for the original registered members.",
    )
    add(
        "GET",
        "/external/{version}/{part}",
        "external",
        "Files",
        "校验并下载已登记的外部原件",
        "Verify and download a registered external file",
        BIN,
        media="*/*",
        errors=(404, 422),
        codes=("ROOT_OFFLINE", "SOURCE_CHANGED", "DEPENDENCY_MISSING"),
    )
    imp = ref("Import")
    import_request = obj("source_mode", **IMPORT_INPUT)
    import_request["allOf"] = [
        {"anyOf": [{"required": ["name"]}, {"required": ["asset_id", "rev"]}]},
        {
            "if": {"properties": {"source_mode": {"const": "source_only"}}},
            "then": {"required": ["source"]},
            "else": {"required": ["files"], "properties": {"files": {"minItems": 1}}},
        },
        {"if": {"properties": {"source_mode": {"const": "referenced"}}}, "then": {"required": ["root_id"]}},
    ]
    add(
        "POST",
        "/imports",
        "start",
        "Imports",
        "登记可续传的资产导入作业",
        "Create a resumable asset import",
        imp,
        body=import_request,
        status=201,
        retry=True,
        request_example={
            "source_mode": "managed",
            "name": "Pump",
            "kind": "model",
            "files": [sample(IMPORT_FILES)],
        },
        errors=(404, 422, 507),
        codes=("SPACE_INSUFFICIENT", "ROOT_OFFLINE"),
        note="Managed uploads use chunks unless importing from a local root. A referenced import requires a registered external root. source_only requires source. Set asset_id and rev to append a version instead of creating an asset.",
        access_note=(
            "共享服务不允许指定服务器 root_id。",
            "A shared server does not accept a caller-specified host root_id.",
        ),
    )
    add(
        "GET",
        "/imports/{key}",
        "inspect",
        "Imports",
        "读取本人导入作业和已确认偏移",
        "Read your import job and confirmed byte offsets",
        imp,
        errors=(404,),
    )
    add(
        "PUT",
        "/imports/{key}/files/{idx}/chunks/{offset}",
        "chunk",
        "Imports",
        "提交校验过的原件字节块",
        "Upload a checksummed byte chunk",
        obj("offset", offset=OFFSET),
        body=BIN,
        raw=True,
        extra_headers=[("X-Chunk-SHA256", DIGEST), ("Content-Length", integer(1024, minimum=1, maximum=CHUNK))],
        errors=(404, 413, 507),
        codes=("OFFSET_MISMATCH", "SOURCE_CHANGED", "SPACE_INSUFFICIENT"),
        note="Send 1 byte through 8 MiB per chunk. An identical already-acknowledged range returns the saved offset. On conflict inspect the job before resuming.",
    )
    add(
        "POST",
        "/imports/{key}/commit",
        "commit",
        "Imports",
        "验证全部原件并提交导入",
        "Verify all originals and commit the import",
        imp,
        body=EMPTY,
        retry=True,
        errors=(404, 422, 507),
        codes=("SOURCE_CHANGED", "DEPENDENCY_MISSING", "ROOT_OFFLINE"),
        note="Returns the committed asset_id and version_id. Repeating a completed job returns its saved state.",
    )
    add(
        "DELETE",
        "/imports/{key}",
        "cancel",
        "Imports",
        "取消本人尚未提交的导入作业",
        "Cancel your uncommitted import",
        imp,
        body=EMPTY,
        retry=True,
        errors=(404,),
    )
    add(
        "GET",
        "/roots",
        "roots",
        "Storage",
        "读取本机存储位置和可用空间",
        "List local storage roots and available disk space",
        obj(
            "items library_root free total",
            items=array(
                obj(
                    "id name purpose location enabled created online free",
                    **ROOT_FIELDS,
                    online=BOOL,
                    free=nullable(BYTES),
                )
            ),
            library_root=ABS,
            free=BYTES,
            total=BYTES,
        ),
        access="local",
    )
    add(
        "POST",
        "/roots",
        "add_root",
        "Storage",
        "登记本机存储位置及用途",
        "Register a local storage root",
        ref("Root"),
        access="local",
        status=201,
        retry=True,
        body=obj("purpose path", purpose=ROOT_FIELDS["purpose"], path=ABS, name=NAME),
        errors=(422,),
        note="The directory must already exist outside the library. Non-external roots must be empty. Registering an external root writes an identity marker.",
    )
    write_location = obj("root_id path online", root_id=nullable(ID), path=nullable(ABS), online=BOOL)
    add(
        "GET",
        "/storage/write-location",
        "write_location",
        "Storage",
        "查看新文件默认写入位置",
        "Read the default destination for new files",
        write_location,
        access="local",
    )
    add(
        "POST",
        "/storage/write-location",
        "select_write_location",
        "Storage",
        "切换后续文件的默认写入位置",
        "Select the default destination for future files",
        write_location,
        access="local",
        body=obj("root_id", root_id=nullable(ID)),
        retry=True,
        errors=(404, 422, 503),
        codes=("ROOT_OFFLINE",),
        note="Use null for the library's own objects folder. Existing originals and in-progress imports retain their locations.",
    )
    add(
        "POST",
        "/roots/{rid}/relink",
        "relink",
        "Storage",
        "按标记重新连接原磁盘目录",
        "Reconnect a root using its on-disk identity marker",
        obj("id location", id=ID, location=ABS),
        access="local",
        body=obj("path", path=ABS),
        retry=True,
        errors=(404,),
        codes=("ROOT_OFFLINE",),
    )
    add(
        "POST",
        "/roots/{rid}/inventory",
        "scan",
        "Storage",
        "扫描已登记外部目录的文件摘要",
        "Inventory and hash files under a registered external root",
        obj("files bytes", files=array(IMPORT_FILES), bytes=BYTES),
        access="local",
        body=obj(relative=text("equipment/pump")),
        errors=(404,),
        codes=("ROOT_OFFLINE",),
        note="relative may name a file or subdirectory. Send {} to scan the whole root. Returned names remain relative to that root.",
    )
    add(
        "GET",
        "/storage/usage",
        "usage",
        "Storage",
        "读取逻辑用量、原件占用和离线位置",
        "Read logical usage, physical storage and offline roots",
        obj(" ".join(USAGE), **USAGE),
        access="local",
    )
    add(
        "GET",
        "/storage/folders",
        "storage_folders",
        "Storage",
        "在服务电脑列出磁盘和子目录",
        "Browse drives and folders on the server computer",
        obj("path parent drives folders", path=ABS, parent=ABS, drives=array(ABS), folders=array(NAME)),
        access="local",
        query={"path": ABS},
        errors=(400,),
    )
    op = ref("Operation")
    maintenance_body = obj("type", type=OP_KIND, target=ABS, archive=text("D:/Backups/library.zip"))
    maintenance_body["allOf"] = [
        {
            "if": {"properties": {"type": {"enum": ["migrate", "restore", "backup"]}}},
            "then": {"required": ["target"]},
        },
        {"if": {"properties": {"type": {"const": "restore"}}}, "then": {"required": ["archive"]}},
    ]
    add(
        "POST",
        "/operations",
        "prepare",
        "Maintenance",
        "预检并创建维护作业",
        "Preflight and create a maintenance operation",
        op,
        access="local",
        status=201,
        retry=True,
        body=maintenance_body,
        errors=(507,),
        codes=("SPACE_INSUFFICIENT",),
        note="Migrate, restore and backup require a new absolute target. Restore also needs an existing backup archive. Preflight alone does not start the job.",
    )
    add(
        "GET",
        "/operations/{key}",
        "operation",
        "Maintenance",
        "查询维护作业的状态、阶段和回执",
        "Read maintenance status, stage and outcome",
        op,
        access="local",
        errors=(404,),
    )
    add(
        "POST",
        "/operations/{key}/actions",
        "operate",
        "Maintenance",
        "执行、暂停、恢复或取消维护作业",
        "Execute, pause, resume or cancel maintenance",
        op,
        access="local",
        body=obj("action", action=choices("execute", "pause", "resume", "cancel")),
        errors=(404,),
        note="Execute and resume return 202: poll the job until it finishes. Pause applies to running backup or migration operations in prepared/copying stages. Cancel only when the current stage allows it.",
    )
    action_responses = paths["/operations/{key}/actions"]["post"]["responses"]
    action_responses["200"]["description"] = "已申请暂停或取消。"
    action_responses["202"] = {
        "description": "已接受执行或恢复。",
        "x-description-en": "Execution or resumption accepted.",
        "headers": {"X-Request-ID": REQUEST_ID_HEADER},
        "content": {
            "application/json": {
                "schema": {"anyOf": [op, obj("id state", id=ID, state=text("running"))]},
                "example": {"id": "operation-01", "state": "running"},
            }
        },
    }
    zip_meta = obj(
        "target size", target=ABS, size=integer(1048576, minimum=1, description="Full ZIP length in bytes.")
    )
    add(
        "POST",
        "/storage/zip-input",
        "new_zip_input",
        "Maintenance",
        "创建临时备份 ZIP 上传",
        "Allocate a temporary backup ZIP upload",
        obj("id chunk", id=text("c0a80101-0000-4000-8000-000000000001", format="uuid"), chunk=integer(CHUNK)),
        access="local",
        status=201,
        body=zip_meta,
        errors=(507,),
        codes=("SPACE_INSUFFICIENT",),
    )
    add(
        "PUT",
        "/storage/zip-input/{key}/{offset}",
        "add_zip_chunk",
        "Maintenance",
        "向临时备份输入追加字节",
        "Append a chunk to a temporary backup upload",
        obj("offset", offset=OFFSET),
        access="local",
        body=BIN,
        raw=True,
        extra_headers=[("Content-Length", integer(1024, minimum=1, maximum=CHUNK))],
        errors=(400,),
        note="Use exactly the returned offset; duplicate chunks are rejected. The largest single chunk is 8 MiB. Restart the upload if the acknowledged offset is unknown.",
    )
    add(
        "DELETE",
        "/storage/zip-input/{key}",
        "discard_zip",
        "Maintenance",
        "丢弃未恢复的临时 ZIP 输入",
        "Discard a temporary ZIP upload",
        EMPTY,
        access="local",
        note="Does not require a JSON body. Discarding an already absent temporary part succeeds.",
    )
    add(
        "POST",
        "/storage/zip-input/{key}/restore",
        "restore_zip_input",
        "Maintenance",
        "从上传的整库 ZIP 恢复到新目录",
        "Restore the uploaded library backup into a new directory",
        obj("target", target=ABS),
        access="local",
        status=201,
        body=zip_meta,
        errors=(507,),
        codes=("SPACE_INSUFFICIENT",),
        note="The uploaded byte count must equal size. On processing the staged archive is consumed. Restore creates a separate library; it does not switch the active one.",
    )
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "LAN-COVE Production API",
            "version": __version__,
            "description": "Use GET /info to identify the library. Local mode accepts only loopback requests. In shared mode folder access keys and anonymous browse access do not grant v2 capabilities. Write-method requests require X-Library-Request: 1 and any browser Origin must match the service.",
        },
        "servers": [{"url": "/api/v2"}],
        "paths": paths,
        "tags": [
            {"name": name}
            for name in dict.fromkeys(op["tags"][0] for path in paths.values() for op in path.values())
        ],
        "components": {
            "schemas": SCHEMAS,
            "securitySchemes": {
                "TeamSession": {
                    "type": "apiKey",
                    "in": "cookie",
                    "name": "asset_team_session",
                    "description": "A signed-in team session; the required role is given for each operation.",
                },
                "OwnerSession": {
                    "type": "apiKey",
                    "in": "cookie",
                    "name": "lancove_owner",
                    "description": "Authenticated remote library owner.",
                },
                "ProjectGrant": {
                    "type": "http",
                    "scheme": "bearer",
                    "description": "Short-lived v2 project grant. Receipt submission needs an explicit grant flag.",
                },
            },
        },
    }
