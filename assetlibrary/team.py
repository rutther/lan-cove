"""Projects, people, assignments and task-specific review and delivery."""
import hashlib
import re
import secrets
import time
from datetime import date

from .library import KINDS, Problem, choice, field, ident, lookup, now

TEAM_TABLES = """
CREATE TABLE IF NOT EXISTS workspace_state(id INTEGER PRIMARY KEY,tick INTEGER NOT NULL);
INSERT OR IGNORE INTO workspace_state VALUES(1,0);
CREATE TABLE IF NOT EXISTS members(id TEXT PRIMARY KEY,name TEXT NOT NULL UNIQUE,role TEXT NOT NULL);
INSERT OR IGNORE INTO members VALUES('lead','资产组负责人','lead');
CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT NOT NULL UNIQUE,brief TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY,project TEXT NOT NULL REFERENCES projects(id), title TEXT NOT NULL,
 brief TEXT NOT NULL,place TEXT NOT NULL,kind TEXT NOT NULL,scope TEXT NOT NULL,
 priority TEXT NOT NULL,due TEXT NOT NULL,owner TEXT REFERENCES members(id),
 reviewer TEXT REFERENCES members(id),status TEXT NOT NULL,asset TEXT REFERENCES assets(id),
 version TEXT REFERENCES versions(id),use_id TEXT REFERENCES uses(id),rev INTEGER NOT NULL,
 created TEXT NOT NULL,changed TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS job_log(seq INTEGER PRIMARY KEY,job TEXT NOT NULL REFERENCES jobs(id),
 actor TEXT NOT NULL REFERENCES members(id),action TEXT NOT NULL,detail TEXT NOT NULL,
 version TEXT REFERENCES versions(id),created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS job_project ON jobs(project,status);
CREATE TABLE IF NOT EXISTS invitations(member TEXT PRIMARY KEY REFERENCES members(id),token TEXT NOT NULL UNIQUE,expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,member TEXT NOT NULL REFERENCES members(id),expires INTEGER NOT NULL);
"""
JOB_SELECT = """SELECT j.*,p.name AS project_name,o.name AS owner_name,r.name AS reviewer_name,
 a.name AS asset_name,v.num AS version_num FROM jobs j JOIN projects p ON p.id=j.project
 LEFT JOIN members o ON o.id=j.owner LEFT JOIN members r ON r.id=j.reviewer
 LEFT JOIN assets a ON a.id=j.asset LEFT JOIN versions v ON v.id=j.version"""


def key_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, member):
    lookup(db,"members",member)
    token=secrets.token_urlsafe(32)
    db.execute("INSERT OR REPLACE INTO invitations VALUES(?,?,?)",(member,key_hash(token),int(time.time())+7*86400))
    return token


def redeem(db, token):
    if not isinstance(token,str) or len(token)>120:
        raise Problem("邀请链接无效。",403)
    row=db.execute("SELECT member FROM invitations WHERE token=? AND expires>?",(key_hash(token),int(time.time()))).fetchone()
    if not row:
        raise Problem("邀请链接已使用或过期。请负责人重新生成。",403)
    db.execute("DELETE FROM invitations WHERE member=?",(row[0],))
    db.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),))
    token=secrets.token_urlsafe(40)
    db.execute("INSERT INTO sessions VALUES(?,?,?)",(key_hash(token),row[0],int(time.time())+30*86400))
    return token


def actor_from_session(db,token):
    if not token or len(token)>160:
        return None
    row=db.execute("SELECT m.* FROM members m JOIN sessions s ON s.member=m.id WHERE s.token=? AND s.expires>?",
                   (key_hash(token),int(time.time()))).fetchone()
    return dict(row) if row else None


def allowed(actor, assigned=None):
    if actor["role"]!="lead" and actor["id"]!=assigned:
        raise Problem("请由本任务的负责人、审定人或组长处理对应步骤。",403)


def named(db,table,values):
    import sqlite3
    name=field(values,"name",100,required=True)
    key=ident()
    try:
        if table=="members":
            db.execute("INSERT INTO members VALUES(?,?,'member')",(key,name))
        else:
            db.execute("INSERT INTO projects VALUES(?,?,?)",(key,name,field(values,"brief",1500)))
    except sqlite3.IntegrityError:
        raise Problem("这个名称已存在，请选用现有记录或换一个名称。",409) from None
    return key


def scheduling(db,values):
    due=field(values,"due",10)
    if due:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",due):
                raise ValueError
            date.fromisoformat(due)
        except ValueError:
            raise Problem("请输入有效的截止日期。") from None
    owner=values.get("owner") or None
    reviewer=values.get("reviewer") or None
    for member in (owner,reviewer):
        if member:
            lookup(db,"members",member)
    return owner,reviewer,due,choice(values,"priority",("normal","high"))


def event(db,job,actor,action,detail="",version=None):
    db.execute("INSERT INTO job_log(job,actor,action,detail,version,created) VALUES(?,?,?,?,?,?)",
               (job,actor["id"],action,detail,version,now()))


def new_job(db,values,actor):
    allowed(actor)
    project_key=values.get("project")
    if not project_key:
        project_key=named(db,"projects",{"name":field(values,"project_name",100,required=True)})
    project=lookup(db,"projects",project_key)
    owner,reviewer,due,priority=scheduling(db,values)
    job=ident()
    status="working" if owner and reviewer else "queued"
    db.execute("""INSERT INTO jobs(id,project,title,brief,place,kind,scope,priority,due,owner,reviewer,status,rev,created,changed)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,1,?,?)""",(job,project["id"],field(values,"title",180,required=True),
                  field(values,"brief",1500),field(values,"place",180,required=True),choice(values,"kind",KINDS),
                  choice(values,"scope",("internal","public")),priority,due,owner,reviewer,status,now(),now()))
    event(db,job,actor,"create",status)
    return job


def active(db,key,revision):
    j=lookup(db,"jobs",key)
    if j["rev"]!=revision:
        raise Problem("这项任务已更新，请刷新后再处理。",409)
    return j


def step(db,key,status):
    db.execute("UPDATE jobs SET status=?,rev=rev+1,changed=? WHERE id=?",(status,now(),key))


def assign(db,key,values,actor):
    allowed(actor)
    j=active(db,key,values.get("rev"))
    if j["status"]=="delivered":
        raise Problem("这项任务已交付。",409)
    owner,reviewer,due,priority=scheduling(db,values)
    if not owner or not reviewer:
        raise Problem("派工时请选择制作者与审定人。")
    db.execute("UPDATE jobs SET owner=?,reviewer=?,due=?,priority=? WHERE id=?",(owner,reviewer,due,priority,key))
    step(db,key,"working" if j["status"]=="queued" else j["status"])
    names=[lookup(db,"members",m)["name"] for m in (owner,reviewer)]
    event(db,key,actor,"assign","制作 · "+names[0]+" / 审定 · "+names[1])


def can_submit(j,actor):
    allowed(actor,j["owner"])
    if j["status"] not in ("working","changes"):
        raise Problem("当前阶段不能提交版本。",409)


def edit_brief(db,key,values,actor):
    allowed(actor)
    j=active(db,key,values.get("rev"))
    if j["status"] not in ("queued","working","changes"):
        raise Problem("这项任务已进入审定或交付，制作要求已随提交记录保存。",409)
    data=(field(values,"title",180,required=True),field(values,"brief",1500),
          field(values,"place",180,required=True),choice(values,"kind",KINDS),choice(values,"scope",("internal","public")))
    db.execute("UPDATE jobs SET title=?,brief=?,place=?,kind=?,scope=? WHERE id=?",(*data,key))
    step(db,key,j["status"])
    event(db,key,actor,"edit","更新制作要求或交付位置")


def submit(db,j,version,actor,*,existing=False):
    can_submit(j,actor)
    v=lookup(db,"versions",version)
    if existing and v["status"]!="approved":
        raise Problem("复用时请选择已审定版本。",409)
    if j["scope"]=="public" and v["rights"]!="public":
        raise Problem("此任务要公开交付，请选用具有公开使用许可的版本。",409)
    db.execute("UPDATE jobs SET asset=?,version=? WHERE id=?",(v["asset"],v["id"],j["id"]))
    step(db,j["id"],"review")
    event(db,j["id"],actor,"submit","复用既有版本" if existing else "提交制作文件",version)


def decide(lib,db,key,values,actor):
    j=active(db,key,values.get("rev"))
    allowed(actor,j["reviewer"])
    if j["status"]!="review":
        raise Problem("该任务当前没有等待审定的提交。",409)
    status=choice(values,"decision",("approve","return"))
    comment=field(values,"note",1500,required=status=="return")
    v=lookup(db,"versions",j["version"])
    if v["status"]=="pending":
        lib.review(db,v["id"],{"status":"approved" if status=="approve" else "returned",
                               "reviewer":actor["name"],"review_note":comment})
    elif v["status"]!="approved" and status=="approve":
        raise Problem("该版本已退修，请重新提交。",409)
    step(db,key,"ready" if status=="approve" else "changes")
    event(db,key,actor,status,comment,v["id"])


def deliver(lib,db,key,values,actor):
    j=active(db,key,values.get("rev"))
    allowed(actor,j["owner"])
    if j["status"]!="ready":
        raise Problem("只有审定通过的任务可以登记交付。",409)
    p=lookup(db,"projects",j["project"])
    row=db.execute("SELECT * FROM uses WHERE asset=? AND project=? AND place=? AND kind=?",
                   (j["asset"],p["name"],j["place"],j["kind"])).fetchone()
    if row:
        if row["scope"]!=j["scope"]:
            raise Problem("此位置已有不同发布范围，请核实并单独登记交付位置。",409)
        if row["version"]!=j["version"]:
            if values.get("replace_generation")!=row["generation"]:
                raise Problem("此位置已选用另一版本。请刷新并确认替换。",409)
            lib.repin(db,row["id"],{"version":j["version"],"generation":row["generation"]})
        use=row["id"]
    else:
        use=lib.add_use(db,{"asset":j["asset"],"version":j["version"],"project":p["name"],"place":j["place"],
                            "kind":j["kind"],"scope":j["scope"]})
    db.execute("UPDATE jobs SET use_id=? WHERE id=?",(use,key))
    step(db,key,"delivered")
    event(db,key,actor,"deliver",field(values,"note",1500),j["version"])
    return use


def job_detail(db,key):
    row=db.execute(JOB_SELECT+" WHERE j.id=?",(key,)).fetchone()
    if not row:
        raise Problem("找不到这项任务。",404)
    j=dict(row)
    j["history"]=[dict(r) for r in db.execute("""SELECT l.*,m.name AS actor_name,v.num AS num FROM job_log l
        JOIN members m ON m.id=l.actor LEFT JOIN versions v ON v.id=l.version WHERE job=? ORDER BY seq DESC""",(key,))]
    u=db.execute("""SELECT u.*,v.num FROM uses u JOIN versions v ON v.id=u.version WHERE
             u.asset=? AND u.project=? AND u.place=? AND u.kind=?""",(j["asset"],j["project_name"],j["place"],j["kind"])).fetchone()
    j["location"]=dict(u) if u else None
    return j
