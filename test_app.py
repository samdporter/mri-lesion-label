import gzip
import json
import re
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
import nibabel as nib
import numpy as np
from werkzeug.security import generate_password_hash
from app import create_app, db, init_state, scan_cases

class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.data=self.root/"reader"
        self.state=self.root/"state"
        for name,seqs in [("A",("T1","T2","FLAIR")),("B",("T1",))]:
            folder=self.data/name/"baseline"
            folder.mkdir(parents=True)
            for seq in seqs:
                nib.save(nib.Nifti1Image(np.zeros((9,10,11),dtype=np.uint8),np.diag([2.,2.,2.,1.])),folder/f"{seq}.nii.gz")
        database,_=init_state(self.state)
        with closing(db(database)) as conn:
            conn.executemany("INSERT INTO readers VALUES(?,?)",[(r,generate_password_hash("testpassword123")) for r in ("a","b")])
            conn.commit()
        self.app=create_app(self.data,self.state)
        self.a=self.app.test_client()
        self.b=self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def login(self,client,name):
        response=client.get("/login")
        csrf=re.search(rb'name="csrf" value="([^"]+)"',response.data)[1].decode()
        self.assertEqual(client.post("/login",data={"csrf":csrf,"reader":name,"password":"testpassword123"}).status_code,302)
        return {"X-CSRF-Token":client.get("/api/session").json["csrf"]}

    def test_readers_and_markers(self):
        path="/api/cases/A"
        self.assertEqual(self.a.get(path).status_code,401)
        self.assertEqual(self.a.get(path+"/images/T1.nii.gz").status_code,401)
        ha=self.login(self.a,"a")
        hb=self.login(self.b,"b")
        self.assertEqual(self.a.get("/api/cases").json[1]["sequences"],["T1"])
        point={"id":"p1","mm":[4,6,8],"note":"lesion"}
        payload={"revision":0,"completed":True,"points":[point]}
        self.assertEqual(self.a.put(path,json=payload).status_code,403)
        self.assertEqual(self.a.put(path,json=payload,headers=ha).status_code,200)
        self.assertEqual(self.b.get(path).json["points"],[])
        self.assertEqual(self.a.get(path).json["points"],[point])
        self.assertEqual(self.a.put(path,json=payload,headers=ha).status_code,409)
        marker=nib.Nifti1Image.from_bytes(gzip.decompress(self.a.get(path+"/markers.nii.gz").data))
        self.assertEqual(marker.get_fdata()[2,3,4],1)
        self.assertEqual(self.b.put(path,json={"revision":0,"completed":True,"points":[]},headers=hb).status_code,200)
        self.assertTrue(self.b.get(path).json["completed"])
        self.assertEqual(self.b.get(path+"/images/model_seg.nii.gz").status_code,404)
        restarted=create_app(self.data,self.state)
        client=restarted.test_client(); self.login(client,"a")
        self.assertEqual(client.get(path).json["points"],[point])

    def test_bad_grid_and_hidden_file(self):
        p=self.data/"A/baseline/T2.nii.gz"
        nib.save(nib.Nifti1Image(np.zeros((9,10,11),dtype=np.uint8),np.eye(4)),p)
        with self.assertRaises(ValueError):scan_cases(self.data)
        p.unlink()
        p=self.data/"A/baseline/model_seg.nii.gz"
        nib.save(nib.Nifti1Image(np.zeros((9,10,11),dtype=np.uint8),np.eye(4)),p)
        with self.assertRaises(ValueError):scan_cases(self.data)

if __name__=="__main__":unittest.main()
