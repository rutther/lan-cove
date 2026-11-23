import concurrent.futures
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from assetlibrary import team
from assetlibrary.backup import restore, write_snapshot
from assetlibrary.library import Library, Problem
from assetlibrary.sample import examples
from assetlibrary.web import create_app

HEADER={"X-Library-Request":"1"}


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.app=create_app(self.root/"data",shared=True)
        self.lib=self.app.extensions["library"]
        self.lead=self.login("lead")
        self.maker_id=self.named("members","Maker")
        self.reviewer_id=self.named("members","Reviewer")
        self.maker=self.login(self.maker_id)
        self.reviewer=self.login(self.reviewer_id)
        self.project=self.named("projects","Film")

    def login(self,key):
        with self.lib.connect(write=True) as db:
            token=team.issue(db,key)
        client=self.app.test_client()
        self.assertEqual(client.post("/api/session/exchange",headers=HEADER,json={"token":token}).status_code,200)
        return client

    def post(self,c,path,data,expected=200):
        res=c.post("/api/"+path,headers=HEADER,json=data)
        self.assertEqual(res.status_code,expected,res.get_data(as_text=True))
        return res.json

    def named(self,table,name):
        return self.post(self.lead,table,{"name":name},201)["id"]

    def download(self,client,version):
        with client.get("/api/versions/"+version+"/file") as response:
            return response.data

    def job(self,place="shot 06",assigned=True,scope="internal"):
        return self.post(self.lead,"jobs",{"project":self.project,"title":"Build a guide","place":place,"kind":"镜头","scope":scope,
                      "priority":"normal","owner":self.maker_id if assigned else "","reviewer":self.reviewer_id if assigned else ""},201)["id"]

    def upload(self,c,job,revision,content=b"file A",asset="",scope="internal",expected=201):
        r=c.post("/api/jobs/"+job+"/upload",headers=HEADER,data={"asset":asset,"name":"Guide","category":"模型","rights":scope,
                 "file":(io.BytesIO(content),"model.glb"),"rev":str(revision)})
        self.assertEqual(r.status_code,expected,r.get_data(as_text=True))
        return r.json

    def test_team_revision_handoff_and_restore(self):
        j=self.job(assigned=False)
        prefix="jobs/"+j+"/"
        self.upload(self.maker,j,1,expected=403)
        self.post(self.lead,prefix+"assign",{"rev":1,"owner":self.maker_id,"reviewer":self.reviewer_id,"priority":"high","due":"2027-01-12"})
        self.upload(self.reviewer,j,2,expected=403)
        first=self.upload(self.maker,j,2)
        self.post(self.maker,prefix+"review",{"rev":3,"decision":"approve"},403)
        self.post(self.reviewer,prefix+"review",{"rev":3,"decision":"return"},400)
        self.post(self.reviewer,prefix+"review",{"rev":3,"decision":"return","note":"Correct the spacing"})
        second=self.upload(self.maker,j,4,b"file B",first["id"])
        self.post(self.reviewer,prefix+"review",{"rev":3,"decision":"approve"},409)
        self.post(self.reviewer,prefix+"review",{"rev":5,"decision":"approve"})
        use=self.post(self.maker,prefix+"deliver",{"rev":6})["use"]
        detail=self.maker.get("/api/jobs/"+j).json
        self.assertEqual(detail["status"],"delivered")
        self.assertEqual([x["action"] for x in detail["history"]],["deliver","approve","submit","return","submit","assign","create"])
        self.assertEqual(detail["history"][1]["actor_name"],"Reviewer")
        self.assertEqual(self.download(self.maker,first["version"]),b"file A")
        self.assertEqual(self.download(self.maker,second["version"]),b"file B")
        for content,expected in [(b"wrong",False),(b"file B",True)]:
            r=self.maker.post("/api/uses/"+use+"/verify",headers=HEADER,data={"generation":"1","file":(io.BytesIO(content),"consumer.glb")})
            self.assertEqual(r.json["match"],expected)
        z=self.root/"backup.zip"
        with z.open("wb") as out:write_snapshot(self.lib,out)
        restored=restore(z,self.root/"restored")
        c=create_app(restored).test_client()
        self.assertEqual(c.get("/api/jobs/"+j).json["history"],detail["history"])
        self.assertEqual(c.get("/api/uses").json[0]["verification"],"match")
        self.assertEqual(self.download(c,second["version"]),b"file B")
        with Library(restored).connect() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],0)
        with self.assertRaises(Problem):restore(z,restored)

    def test_reuse_and_rollback_are_per_use(self):
        j=self.job()
        first=self.upload(self.maker,j,1)
        self.post(self.reviewer,"jobs/"+j+"/review",{"rev":2,"decision":"approve"})
        u=self.post(self.maker,"jobs/"+j+"/deliver",{"rev":3})["use"]
        j2=self.job("shot 08")
        self.post(self.maker,"jobs/"+j2+"/reuse",{"rev":1,"version":first["version"]})
        self.post(self.reviewer,"jobs/"+j2+"/review",{"rev":2,"decision":"approve"})
        self.post(self.maker,"jobs/"+j2+"/deliver",{"rev":3})
        j3=self.job()
        second=self.upload(self.maker,j3,1,b"new content",first["id"])
        self.post(self.reviewer,"jobs/"+j3+"/review",{"rev":2,"decision":"approve"})
        self.post(self.maker,"jobs/"+j3+"/deliver",{"rev":3},409)
        self.post(self.maker,"jobs/"+j3+"/deliver",{"rev":3,"replace_generation":1})
        self.assertEqual({x["place"]:x["num"] for x in self.lead.get("/api/uses").json},{"shot 06":2,"shot 08":1})
        self.post(self.lead,"uses/"+u+"/version",{"generation":1,"version":first["version"]},409)
        self.post(self.lead,"uses/"+u+"/version",{"generation":2,"version":first["version"]})
        self.assertEqual(self.lead.get("/api/uses/"+u+"/history").json[0]["num"],1)
        self.assertNotEqual(second["version"],first["version"])

    def test_private_rights_do_not_pass_to_public_task(self):
        j=self.job(scope="public")
        self.upload(self.maker,j,1,scope="internal",expected=409)
        self.assertEqual(self.lead.get("/api/assets").json,[])
        self.upload(self.maker,j,1,scope="public")
        self.assertEqual(self.lead.get("/api/jobs/"+j).json["status"],"review")

    def test_concurrent_review_accepts_once(self):
        j=self.job();self.upload(self.maker,j,1)
        c1=self.login(self.reviewer_id);c2=self.login(self.reviewer_id)
        def go(c):
            return c.post("/api/jobs/"+j+"/review",headers=HEADER,json={"rev":2,"decision":"approve"}).status_code
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(go,[c1,c2])),[200,409])

    def test_brief_revision_and_integrity_failure(self):
        j=self.job()
        changed={"rev":1,"title":"Updated","brief":"New requirements","place":"shot 12","scope":"internal","kind":"镜头"}
        self.post(self.maker,"jobs/"+j+"/brief",changed,403)
        self.post(self.lead,"jobs/"+j+"/brief",changed)
        self.post(self.lead,"jobs/"+j+"/brief",changed,409)
        self.assertEqual(self.lead.get("/api/jobs/"+j).json["place"],"shot 12")
        v=self.upload(self.maker,j,2)
        self.post(self.lead,"jobs/"+j+"/brief",changed|{"rev":3},409)
        digest=self.lead.get("/api/assets/"+v["id"]).json["versions"][0]["digest"]
        self.lib.path(digest).write_bytes(b"bad")
        self.assertEqual(self.lead.get("/api/versions/"+v["version"]+"/file").status_code,409)
        self.assertEqual(self.lead.get("/api/backup").status_code,409)

    def test_session_boundaries_and_revoke(self):
        visitor=self.app.test_client()
        self.assertEqual(visitor.get("/api/desk").status_code,401)
        self.assertEqual(self.maker.get("/api/backup").status_code,403)
        self.post(self.maker,"projects",{"name":"Other"},403)
        self.assertEqual(self.lead.post("/api/projects",json={"name":"Injected"}).status_code,403)
        self.assertEqual(self.lead.post("/api/projects",headers=HEADER|{"Origin":"http://example.invalid"},json={}).status_code,403)
        url=self.post(self.lead,"members/"+self.maker_id+"/invite",{})["url"]
        data={"token":url.split("/")[-1]}
        self.post(visitor,"session/exchange",data)
        self.post(self.app.test_client(),"session/exchange",data,403)
        self.post(self.lead,"members/"+self.maker_id+"/revoke",{})
        self.assertEqual(visitor.get("/api/desk").status_code,401)
        self.assertEqual(self.maker.get("/api/desk").status_code,401)

    def test_invalid_input_and_empty_demo(self):
        self.post(self.lead,"jobs",{"project_name":"Do not retain","place":"","kind":"镜头","scope":"internal","priority":"normal"},400)
        self.assertEqual(len(self.lead.get("/api/desk").json["projects"]),1)
        self.post(self.lead,"demo",{},409)
        isolated=Library(self.root/"sample")
        examples(isolated)
        with isolated.connect() as db:
            self.assertEqual(len(isolated.assets(db)),3)
            self.assertEqual(len(isolated.list_uses(db)),2)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],4)
        with self.assertRaises(Problem):examples(isolated)

    def test_damaged_backup_never_replaces_library(self):
        j=self.job();v=self.upload(self.maker,j,1)
        good=io.BytesIO()
        write_snapshot(self.lib,good);good.seek(0)
        broken=self.root/"broken.zip"
        with zipfile.ZipFile(good) as source,zipfile.ZipFile(broken,"w") as dest:
            for name in source.namelist():
                dest.writestr(name,b"tampered" if name.startswith("objects/") else source.read(name))
        with self.assertRaises(Problem):restore(broken,self.root/"target")
        self.assertFalse((self.root/"target").exists())
        self.assertEqual(self.download(self.maker,v["version"]),b"file A")

if __name__=="__main__":unittest.main()
