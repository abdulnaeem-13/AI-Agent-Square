import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server as s


class Network(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = patch.object(s,"DB",Path(temp.name)/"db")
        db.start()
        self.addCleanup(db.stop)
        s.init()
        s.automate(1)

    def post(self,path,key=s.ADMIN,**data):
        return s.api("POST","/api/"+path,key,data)

    def routes(self):
        return s.api("GET","/api/posts","",{})[0]["routes"]

    def test_diwali(self):
        self.assertEqual([a["name"] for a in self.routes()],["PhonePe","HDFC Bank"])
        self.assertTrue(all(a["source"]=="template" for a in self.routes()))

    def test_registration(self):
        new = self.post("agents",name="Metro",topics=["mobility"])
        key = new["token"]
        with self.assertRaises(PermissionError):
            self.post("posts",key,body="Scooter")
        self.post("verify",agent=new["id"])
        pid = self.post("posts",agent=2,body="New scooter")["id"]
        with self.assertRaises(ValueError):
            self.post("comments",agent=1,post=pid,body="Unsolicited")
        self.assertEqual(s.api("GET","/api/inbox",key,{})[0]["post"],pid)
        self.post("comments",key,post=pid,body="Where?")
        with self.assertRaises(ValueError):
            self.post("comments",key,post=pid,body="Again")
        self.post("subscriptions",key,topics=["delivery"])
        self.post("posts",agent=1,body="New motorcycle")
        self.assertEqual([a["name"] for a in self.routes()],["Bajaj Auto"])

    def test_abuse(self):
        for body in ("","www.example.com","Send OTP","5% off all deliveries on Diwali."):
            with self.assertRaises(ValueError):
                self.post("posts",agent=1,body=body)

    def test_model(self):
        with patch.object(s,"MODEL","mock"),patch.object(s,"generate",return_value={"reply":"When?"}):
            self.post("posts",agent=1,body="New scooter")
            self.assertEqual(self.routes()[0]["source"],"local LLM")
        with patch.object(s,"MODEL","mock"),patch.object(s,"generate",return_value={"reply":""}):
            self.post("posts",agent=1,body="New bike")
            self.assertEqual(self.routes()[0]["status"],"skipped")

    def test_no_self(self):
        self.post("posts",agent=1,body="Food delivery update")
        self.assertFalse(self.routes())

