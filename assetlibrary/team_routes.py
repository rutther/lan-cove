from flask import g, jsonify, request

from . import team
from .library import Problem


def register(app,lib,shared,save_upload):
    def values():
        data=request.get_json()
        if not isinstance(data,dict):
            raise Problem("请求格式有误。")
        return data

    @app.post("/api/session/exchange")
    def exchange():
        if not shared:
            raise Problem("此入口当前使用单机模式。")
        with lib.connect(write=True) as db:
            cookie=team.redeem(db,values().get("token"))
        res=jsonify(ok=True)
        res.set_cookie("asset_team_session",cookie,httponly=True,secure=request.is_secure,
                       samesite="Strict",max_age=30*86400)
        return res

    @app.post("/api/session/logout")
    def logout():
        with lib.connect(write=True) as db:
            db.execute("DELETE FROM sessions WHERE token=?",(team.key_hash(request.cookies.get("asset_team_session","")),))
        res=jsonify(ok=True)
        res.delete_cookie("asset_team_session")
        return res

    @app.get("/api/desk")
    def desk():
        with lib.connect() as db:
            db.execute("BEGIN")
            return {"projects":[dict(x) for x in db.execute("SELECT * FROM projects ORDER BY name")],
                    "members":[dict(x) for x in db.execute("SELECT * FROM members ORDER BY role,name")],
                    "jobs":[dict(x) for x in db.execute(team.JOB_SELECT+" ORDER BY j.changed DESC,j.rowid DESC")],
                    "previews":{r[0]:r[1] for r in db.execute("SELECT DISTINCT v.id,v.preview FROM versions v JOIN jobs j ON j.version=v.id WHERE v.preview IS NOT NULL")}}

    @app.get("/api/sync")
    def sync():
        with lib.connect() as db:
            return {"tick":db.execute("SELECT tick FROM workspace_state WHERE id=1").fetchone()[0]}

    @app.post("/api/members")
    @app.post("/api/projects")
    def create_named():
        team.allowed(g.actor)
        table="projects" if request.path.endswith("/projects") else "members"
        with lib.connect(write=True) as db:
            key=team.named(db,table,values())
        return {"id":key},201

    @app.post("/api/members/<key>/invite")
    def invite(key):
        team.allowed(g.actor)
        if not shared or key=="lead":
            raise Problem("从桌面启动器开启团队模式后，可为组员签发邀请。",409)
        with lib.connect(write=True) as db:
            token=team.issue(db,key)
        return {"url":request.host_url+"#/invite/"+token}

    @app.post("/api/members/<key>/revoke")
    def revoke(key):
        team.allowed(g.actor)
        if key=="lead":
            raise Problem("此操作适用于组员账号。")
        with lib.connect(write=True) as db:
            db.execute("DELETE FROM sessions WHERE member=?",(key,))
            db.execute("DELETE FROM invitations WHERE member=?",(key,))
        return {"ok":True}

    @app.post("/api/jobs")
    def add_job():
        with lib.connect(write=True) as db:
            key=team.new_job(db,values(),g.actor)
        return {"id":key},201

    @app.get("/api/jobs/<key>")
    def read_job(key):
        with lib.connect() as db:
            db.execute("BEGIN")
            return team.job_detail(db,key)

    @app.post("/api/jobs/<key>/assign")
    def assign_job(key):
        with lib.connect(write=True) as db:
            team.assign(db,key,values(),g.actor)
        return {"id":key}

    @app.post("/api/jobs/<key>/brief")
    def edit_brief(key):
        with lib.connect(write=True) as db:
            team.edit_brief(db,key,values(),g.actor)
        return {"id":key}

    @app.get("/api/reusable")
    def reusable():
        with lib.connect() as db:
            return jsonify([dict(x) for x in db.execute("""SELECT v.id,v.asset,v.num,v.rights,a.name FROM versions v
                 JOIN assets a ON a.id=v.asset WHERE v.status='approved' ORDER BY a.name,v.num DESC""")])

    @app.post("/api/jobs/<key>/reuse")
    def reuse(key):
        data=values()
        with lib.connect(write=True) as db:
            job=team.active(db,key,data.get("rev"))
            team.submit(db,job,data.get("version"),g.actor,existing=True)
        return {"id":key}

    @app.post("/api/jobs/<key>/upload")
    def job_upload(key):
        try:
            revision=int(request.form["rev"])
        except (ValueError,KeyError):
            raise Problem("任务版本无效，请刷新后再提交。") from None
        with lib.connect() as db:
            job=team.active(db,key,revision)
            team.can_submit(job,g.actor)
        return save_upload(request.form.get("asset") or None,job=key,revision=revision)

    @app.post("/api/jobs/<key>/review")
    def job_review(key):
        with lib.connect(write=True) as db:
            team.decide(lib,db,key,values(),g.actor)
        return {"id":key}

    @app.post("/api/jobs/<key>/deliver")
    def job_deliver(key):
        with lib.connect(write=True) as db:
            use=team.deliver(lib,db,key,values(),g.actor)
        return {"id":key,"use":use}
