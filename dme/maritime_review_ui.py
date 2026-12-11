"""Local-only single-reviewer maritime annotation UI (no inference)."""
from __future__ import annotations

import argparse
import csv
import hmac
import io
import json
import os
import re
import secrets
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from . import maritime_dataset as dataset
from . import maritime_fixtures as fixtures
from .native_output_lock import LOCK_NAME, output_lease
from .maritime_review_page import PAGE


@contextmanager
def review_lease(root):
    root=Path(root)
    if not root.is_dir():
        raise ValueError("review directory missing")
    with output_lease(root,create=not (root/LOCK_NAME).exists()):
        yield


def checked_path(root,relative):
    path=root/relative
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
        raise ValueError("invalid review workspace file")
    return path


class Conflict(ValueError):
    pass


class ReviewStore:
    """Only opens one selected CSV, never the other review file."""
    def __init__(self,root,role):
        if role not in ("a","b"):
            raise ValueError("invalid reviewer slot")
        self.root=Path(root).resolve()
        self.role=role
        self.lock=threading.Lock()
        raw=dataset.read_limited(checked_path(self.root,"inventory.json"),dataset.MAX_META)
        self.inventory_sha=dataset.sha(raw)
        inv=json.loads(raw,object_pairs_hook=dataset.unique_object)
        if inv.get("schema")!=dataset.INVENTORY or not 1<=len(inv["images"])<=dataset.MAX_IMAGES:
            raise ValueError("invalid review inventory")
        self.items={}
        for item in inv["images"]:
            key=item["image_id"]
            if (not dataset.safe_id(key) or key in self.items
                    or item["path"]!=f"images/{key}.png"
                    or not isinstance(item["sha256"],str)
                    or not re.fullmatch(r"[a-f0-9]{64}",item["sha256"])):
                raise ValueError("invalid review image ID or hash")
            self.items[key]={"path":item["path"],"sha256":item["sha256"]}
        self.keys=list(self.items)
        self.csv_name=f"review_{role}.csv"
        self._load()

    def _check_inventory(self):
        raw=dataset.read_limited(checked_path(self.root,"inventory.json"),dataset.MAX_META)
        if dataset.sha(raw)!=self.inventory_sha:
            raise ValueError("inventory changed; restart review server")

    def _load(self):
        self._check_inventory()
        raw=dataset.read_limited(checked_path(self.root,self.csv_name),dataset.MAX_META)
        reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
        if reader.fieldnames!=dataset.LABEL_FIELDS:
            raise ValueError("review CSV header mismatch")
        rows={}
        for row in reader:
            key=row["image_id"]
            if (key not in self.items or key in rows or None in row
                    or row["image_sha256"]!=self.items[key]["sha256"]
                    or any(row[q] not in ("","0","1","U") for q in fixtures.QUESTIONS)):
                raise ValueError("invalid draft label row or image hash")
            rows[key]=row
        if set(rows)!=set(self.items):
            raise ValueError("incomplete draft image inventory")
        return rows,dataset.sha(raw)

    def image(self,key):
        self._check_inventory()
        if key not in self.items:raise KeyError("unknown image")
        item=self.items[key]
        raw=dataset.read_limited(checked_path(self.root,item["path"]),dataset.MAX_BYTES)
        if dataset.sha(raw)!=item["sha256"] or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("review PNG changed")
        return raw

    def _snapshot(self,rows,revision,key=None):
        states=[{"image_id":k,"complete":all(rows[k][q]!="" for q in fixtures.QUESTIONS)} for k in self.keys]
        if key is None:
            key=next((x["image_id"] for x in states if not x["complete"]),self.keys[0])
        if key not in rows:raise KeyError("unknown image")
        return {"role":self.role,"image_id":key,"revision":revision,"images":states,
                "completed":sum(x["complete"] for x in states),"total":len(states),
                "labels":{q:rows[key][q] for q in fixtures.QUESTIONS},
                "questions":[{"id":q,"label":fixtures.LABELS[q],"description":v["instructions"]}
                             for q,v in fixtures.QUESTIONS.items()]}

    def snapshot(self,key=None):
        with self.lock:
            rows,revision=self._load()
            return self._snapshot(rows,revision,key)

    def save(self,key,labels,revision):
        if (not isinstance(labels,dict) or set(labels)!=set(fixtures.QUESTIONS)
                or any(type(v) is not str or v not in ("","0","1","U") for v in labels.values())):
            raise ValueError("invalid labels")
        with self.lock:
            rows,current=self._load()
            if revision!=current:raise Conflict("draft changed; reload without overwriting")
            if key not in rows:raise KeyError("unknown image")
            self.image(key)
            rows[key].update(labels)
            buf=io.StringIO(newline="")
            w=csv.DictWriter(buf,fieldnames=dataset.LABEL_FIELDS)
            w.writeheader();w.writerows(rows[k] for k in self.keys)
            raw=buf.getvalue().encode("utf-8-sig")
            fd,tmp=tempfile.mkstemp(prefix=".review-draft-",suffix=".tmp",dir=self.root)
            try:
                with os.fdopen(fd,"wb") as fp:
                    fp.write(raw);fp.flush();os.fsync(fp.fileno())
                path=checked_path(self.root,self.csv_name)
                if dataset.sha(dataset.read_limited(path,dataset.MAX_META))!=current:
                    raise Conflict("draft changed; reload without overwriting")
                os.replace(tmp,path)
            finally:
                Path(tmp).unlink(missing_ok=True)
            return self._snapshot(rows,dataset.sha(raw),key)


def create_app(store,token,port):
    """All data routes require this process's random header token."""
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    host=f"127.0.0.1:{port}"
    origin=f"http://{host}"
    nonce=secrets.token_urlsafe(24)
    html=PAGE.replace("__NONCE__",nonce)

    @app.middleware("http")
    async def guard(request,call_next):
        if request.headers.get("host")!=host or request.headers.get("origin",origin)!=origin:
            response=JSONResponse({"error":"local origin required"},status_code=403)
        elif request.url.path!="/" and not hmac.compare_digest(
                request.headers.get("x-review-token","").encode("utf-8"),token.encode("utf-8")):
            response=JSONResponse({"error":"review token required"},status_code=403)
        else:
            response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["X-Frame-Options"]="DENY"
        response.headers["Content-Security-Policy"]=(
            f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
            "img-src blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        return response

    @app.get("/")
    def index():
        return HTMLResponse(html)

    def error(exc):
        code=409 if isinstance(exc,Conflict) else 404 if isinstance(exc,KeyError) else 400
        return JSONResponse({"error":"review workspace conflict or invalid request"},status_code=code)

    @app.get("/api/state")
    def state(image_id:str|None=None):
        try:return store.snapshot(image_id)
        except (ValueError,KeyError,OSError) as exc:return error(exc)

    @app.get("/api/image/{image_id}")
    def image(image_id:str):
        try:return Response(store.image(image_id),media_type="image/png")
        except (ValueError,KeyError,OSError) as exc:return error(exc)

    @app.post("/api/save")
    async def save(request:Request):
        try:
            if request.headers.get("content-type","").split(";")[0]!="application/json":
                raise ValueError("invalid content type")
            chunks=[];size=0
            async for chunk in request.stream():
                size+=len(chunk)
                if size>16384:raise ValueError("request too large")
                chunks.append(chunk)
            obj=json.loads(b"".join(chunks),object_pairs_hook=dataset.unique_object)
            if (not isinstance(obj,dict) or set(obj)!={"image_id","revision","labels"}
                    or not isinstance(obj["image_id"],str) or not isinstance(obj["revision"],str)):
                raise ValueError("invalid request")
            return await run_in_threadpool(store.save,obj["image_id"],obj["labels"],obj["revision"])
        except (ValueError,KeyError,OSError,TypeError) as exc:return error(exc)

    return app


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review",type=Path,required=True)
    p.add_argument("--role",choices=("a","b"),required=True)
    p.add_argument("--port",type=int,default=19013)
    a=p.parse_args(argv)
    if not 1024<=a.port<=65535:p.error("port must be 1024..65535")
    import uvicorn
    try:
        with review_lease(a.review):
            store=ReviewStore(a.review,a.role)
            token=secrets.token_urlsafe(32)
            print(f"Open http://127.0.0.1:{a.port}/#{token}  (local only; do not share token)",flush=True)
            uvicorn.run(create_app(store,token,a.port),host="127.0.0.1",port=a.port,
                        access_log=False,proxy_headers=False)
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        p.error(f"review workspace unavailable: {type(exc).__name__}")
    return 0


if __name__=="__main__":raise SystemExit(main())
