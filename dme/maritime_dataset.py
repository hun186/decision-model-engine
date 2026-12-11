"""Offline, two-reviewer synthetic-photo dataset preparation; no acquisition or model calls."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

from . import maritime_fixtures as fixtures

SCHEMA="d3-maritime-reviewed-photo-v1"
INVENTORY="d3-maritime-photo-inventory-v1"
MAX_BYTES=8*1024*1024
MAX_META=16*1024*1024
MAX_IMAGES=6000
MAX_PIXELS=12_000_000
EXTS={".png",".jpg",".jpeg",".webp"}
SAFE_ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")
LABEL_FIELDS=["image_id","image_sha256",*fixtures.QUESTIONS]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_limited(path,limit):
    with Path(path).open("rb") as f:
        raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError("input exceeds size limit")
    return raw


def unique_object(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON field")
        result[k]=v
    return result


def read_json(path):
    return json.loads(read_limited(path,MAX_META),object_pairs_hook=unique_object)


def write_json(path,value):
    with Path(path).open("x",encoding="utf-8") as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")


def safe_id(value):
    return isinstance(value,str) and SAFE_ID.fullmatch(value) is not None


def normalize(raw):
    """Orient once, decode to RGB and remove embedded metadata; no resizing."""
    from PIL import Image,ImageOps
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("PNG","JPEG","WEBP") or getattr(im,"n_frames",1)!=1:
            raise ValueError("only single-frame PNG/JPEG/WebP")
        if im.width*im.height>MAX_PIXELS or min(im.size)<32:
            raise ValueError("unsupported image dimensions")
        # Transparency can hide RGB content. Do not silently reveal it or
        # choose a compositing background that changes the annotation task.
        if "A" in im.getbands() or "transparency" in im.info:
            if im.convert("RGBA").getchannel("A").getextrema()[0]<255:
                raise ValueError("transparent images require an operator-prepared opaque version")
        # A fresh RGB image does not inherit EXIF, ICC, text or other info.
        oriented=ImageOps.exif_transpose(im).convert("RGB")
        image=Image.new("RGB",oriented.size)
        image.paste(oriented)
        pixels=sha(f"{image.width}x{image.height}:".encode()+image.tobytes())
        buf=io.BytesIO()
        image.save(buf,format="PNG")
        data=buf.getvalue()
        if len(data)>MAX_BYTES:raise ValueError("normalized image exceeds benchmark limit")
        return data,pixels,image.size


def prepare(images,out):
    """Prepare anonymous review images and two separate blank label forms."""
    images=Path(images).resolve()
    out=Path(out)
    if not images.is_dir() or out.resolve().is_relative_to(images):
        raise ValueError("choose a new review directory outside input directory")
    sources=sorted(p for p in images.iterdir() if p.suffix.lower() in EXTS)
    if not 1<=len(sources)<=MAX_IMAGES:raise ValueError("expected 1..6000 source images")
    out.mkdir(parents=True,exist_ok=False)
    (out/"images").mkdir()
    items=[];seen=set()
    for i,path in enumerate(sources,1):
        if path.is_symlink() or not path.is_file():
            raise ValueError("only regular local image files")
        raw=read_limited(path,MAX_BYTES)
        data,pixel_digest,size=normalize(raw)
        if pixel_digest in seen:raise ValueError("duplicate decoded image pixels")
        seen.add(pixel_digest)
        image_id=f"P{i:05d}"
        rel=f"images/{image_id}.png"
        with (out/rel).open("xb") as fp:fp.write(data)
        items.append({"image_id":image_id,"path":rel,"sha256":sha(data),"pixel_sha256":pixel_digest,
                      "width":size[0],"height":size[1],"original_sha256":sha(raw),
                      "original_filename":path.name})
    inv={"schema":INVENTORY,"images":items}
    write_json(out/"inventory.json",inv)
    inventory_hash=sha((out/"inventory.json").read_bytes())
    # No prompts, original filenames, provenance, scenarios or other labels in either form.
    for name in ("review_a.csv","review_b.csv"):
        with (out/name).open("x",encoding="utf-8-sig",newline="") as fp:
            writer=csv.DictWriter(fp,fieldnames=LABEL_FIELDS)
            writer.writeheader()
            for item in items:
                writer.writerow({"image_id":item["image_id"],"image_sha256":item["sha256"]})
    write_json(out/"provenance.json",{"inventory_sha256":inventory_hash,"source_kind":"synthetic_photo",
        "operator_attests_fictional_authorized_images":False,
        "operator_attests_separate_blind_reviews":False,
        "operator_attests_distinct_base_scenes":False,
        "reviewer_a_id":"","reviewer_b_id":"",
        "images":[{"image_id":item["image_id"],"source_scene_id":"","generation_family":"","scenario":""}
                  for item in items]})
    write_json(out/"question_guide.json",{"questions":fixtures.QUESTIONS,"labels_zh":fixtures.LABELS,
        "instructions_zh":"每題填 0（無可見線索）、1（有可見線索）或 U（不確定）。空白不算已審查。只看 images，不看其他標註、生成提詞或模型答案。不要推論實際遇難、國籍或身分。"})
    from .maritime_review_ui import review_lease
    with review_lease(out):
        pass
    return len(items)


def load_review(path,items):
    raw=read_limited(path,MAX_META).decode("utf-8-sig")
    reader=csv.DictReader(io.StringIO(raw,newline=""))
    if reader.fieldnames!=LABEL_FIELDS:raise ValueError("review CSV header mismatch")
    indexed={}
    for row in reader:
        key=row["image_id"]
        if (key not in items or key in indexed or None in row
                or row["image_sha256"]!=items[key]["sha256"]):
            raise ValueError("review image ID/checksum mismatch")
        if any(row[q] not in ("0","1","U") for q in fixtures.QUESTIONS):
            raise ValueError("review labels must be 0, 1 or U, never blank")
        indexed[key]={q:None if row[q]=="U" else int(row[q]) for q in fixtures.QUESTIONS}
    if set(indexed)!=set(items):raise ValueError("review does not cover every image")
    return indexed


def build(review,out,*,min_positive=0,min_negative=0):
    """Only agreed binary labels become scored gold. Disagreement remains unknown."""
    from .maritime_review_ui import review_lease
    with review_lease(review):
        return _build(review,out,min_positive=min_positive,min_negative=min_negative)


def _build(review,out,*,min_positive=0,min_negative=0):
    if not all(type(v) is int and 0<=v<=MAX_IMAGES for v in (min_positive,min_negative)):
        raise ValueError("invalid minimum support")
    review=Path(review).resolve()
    out=Path(out)
    if out.resolve().is_relative_to(review):raise ValueError("use a new output outside review directory")
    inv_raw=read_limited(review/"inventory.json",MAX_META)
    inv=json.loads(inv_raw,object_pairs_hook=unique_object)
    if inv.get("schema")!=INVENTORY or not 1<=len(inv["images"])<=MAX_IMAGES:
        raise ValueError("unsupported inventory")
    items={}
    pixels=set()
    for item in inv["images"]:
        key=item["image_id"]
        if not safe_id(key) or key in items or item["path"]!=f"images/{key}.png":
            raise ValueError("invalid inventory image")
        path=review/item["path"]
        if path.is_symlink() or not path.resolve().is_relative_to(review):
            raise ValueError("invalid review image path")
        raw=read_limited(path,MAX_BYTES)
        if sha(raw)!=item["sha256"]:raise ValueError("review image checksum changed")
        _,pixel_digest,size=normalize(raw)
        if (pixel_digest!=item["pixel_sha256"] or pixel_digest in pixels
                or list(size)!=[item["width"],item["height"]]):
            raise ValueError("review image pixel identity mismatch")
        pixels.add(pixel_digest);items[key]=item
    provenance=read_json(review/"provenance.json")
    if (provenance.get("inventory_sha256")!=sha(inv_raw)
            or provenance.get("source_kind")!="synthetic_photo"
            or any(provenance.get(k) is not True for k in (
                "operator_attests_fictional_authorized_images","operator_attests_separate_blind_reviews",
                "operator_attests_distinct_base_scenes"))):
        raise ValueError("missing provenance and operator attestations")
    reviewer_a=provenance.get("reviewer_a_id");reviewer_b=provenance.get("reviewer_b_id")
    if not safe_id(reviewer_a) or not safe_id(reviewer_b) or reviewer_a.casefold()==reviewer_b.casefold():
        raise ValueError("use distinct pseudonymous reviewer IDs")
    meta={};scenes=set()
    for row in provenance["images"]:
        key=row["image_id"]
        scene=row["source_scene_id"]
        if (key not in items or key in meta or scene in scenes or
                not all(safe_id(row[k]) for k in ("source_scene_id","generation_family","scenario"))):
            raise ValueError("invalid provenance or duplicate source scene")
        meta[key]=row;scenes.add(scene)
    if set(meta)!=set(items):raise ValueError("provenance does not cover every image")
    a=load_review(review/"review_a.csv",items)
    b=load_review(review/"review_b.csv",items)
    support={q:dict(positive=0,negative=0,unknown=0,disagreement=0,both_unknown=0,
                    jointly_binary=0,binary_agreement=0) for q in fixtures.QUESTIONS}
    records=[];disagreements=[]
    for key,item in items.items():
        gold={}
        for q in fixtures.QUESTIONS:
            left,right=a[key][q],b[key][q]
            value=left if left==right else None
            gold[q]=value
            c=support[q]
            c["positive" if value==1 else "negative" if value==0 else "unknown"]+=1
            if left is not None and right is not None:
                c["jointly_binary"]+=1
                c["binary_agreement"]+=left==right
            if left is None and right is None:c["both_unknown"]+=1
            if left!=right:
                c["disagreement"]+=1
                disagreements.append({"image_id":key,"question":q,"review_a":left,"review_b":right})
        m=meta[key]
        records.append({"image_id":key,"scene_id":m["source_scene_id"],"variant":"base",
            "scenario":m["scenario"],"generation_family":m["generation_family"],"path":item["path"],
            "sha256":item["sha256"],"gold":gold})
    if not any(c["positive"]+c["negative"] for c in support.values()):
        raise ValueError("no agreed binary labels")
    insufficient=[q for q,c in support.items() if c["positive"]<min_positive or c["negative"]<min_negative]
    if insufficient:raise ValueError("insufficient agreed class support: "+", ".join(insufficient))
    for c in support.values():
        n=c["jointly_binary"]
        c["binary_agreement_rate"]=c["binary_agreement"]/n if n else None
    quality={"schema":"d3-maritime-review-quality-v1","images":len(records),
        "generation_families":len({m["generation_family"] for m in meta.values()}),
        "per_question":support,"disagreements":disagreements,
        "min_positive":min_positive,"min_negative":min_negative,
        "questions_below_50_positive":[q for q,c in support.items() if c["positive"]<50],
        "limitations":["operator attestations are not independently verified",
                       "exact decoded-pixel duplicates rejected; near duplicates and semantic independence require human review",
                       "agreement is not proof of correct ground truth or natural-scene validity"]}
    out.mkdir(parents=True,exist_ok=False);(out/"images").mkdir()
    for record in records:
        raw=read_limited(review/record["path"],MAX_BYTES)
        if sha(raw)!=record["sha256"]:raise ValueError("review image changed during build")
        with (out/record["path"]).open("xb") as fp:fp.write(raw)
    write_json(out/"review_quality.json",quality)
    # Dataset published last. No reviewer identities or original filenames exported.
    write_json(out/"dataset.json",{"schema":SCHEMA,"source":"operator-provided fictional synthetic photos, two-reviewer agreed labels",
        "state":fixtures.STATE,"questions":fixtures.QUESTIONS,"labels_zh":fixtures.LABELS,"images":records,
        "review_quality_sha256":sha((out/"review_quality.json").read_bytes()),
        "limitations":quality["limitations"]+["disagreements and unknown labels are unscored","not operational emergency labels"]})
    return quality


def validate_reviewed_manifest(manifest,root):
    """Check reviewed dataset sidecar and gold support, not reviewer authenticity."""
    root=Path(root)
    path=root/"review_quality.json"
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("invalid review quality path")
    raw=read_limited(path,MAX_META)
    if sha(raw)!=manifest.get("review_quality_sha256"):
        raise ValueError("review quality checksum mismatch")
    quality=json.loads(raw,object_pairs_hook=unique_object)
    records=manifest["images"]
    if (quality.get("schema")!="d3-maritime-review-quality-v1"
            or quality.get("images")!=len(records)
            or manifest["questions"]!=fixtures.QUESTIONS
            or manifest["state"]!=fixtures.STATE
            or manifest["labels_zh"]!=fixtures.LABELS
            or set(quality["per_question"])!=set(fixtures.QUESTIONS)):
        raise ValueError("review quality or predicate contract mismatch")
    if any(r["variant"]!="base" or not all(safe_id(r[k]) for k in ("scene_id","scenario","generation_family"))
           for r in records):
        raise ValueError("reviewed manifest requires distinct base scenes")
    if len({r["scene_id"] for r in records})!=len(records):
        raise ValueError("duplicate reviewed source scene")
    for q in fixtures.QUESTIONS:
        expected={"positive":sum(r["gold"][q]==1 for r in records),
                  "negative":sum(r["gold"][q]==0 for r in records),
                  "unknown":sum(r["gold"][q] is None for r in records)}
        if any(quality["per_question"][q].get(k)!=v for k,v in expected.items()):
            raise ValueError("review quality label counts mismatch")


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    prep=sub.add_parser("prepare")
    prep.add_argument("--images",type=Path,required=True)
    prep.add_argument("--out",type=Path,required=True)
    finish=sub.add_parser("build")
    finish.add_argument("--review",type=Path,required=True)
    finish.add_argument("--out",type=Path,required=True)
    finish.add_argument("--min-positive",type=int,default=0)
    finish.add_argument("--min-negative",type=int,default=0)
    a=p.parse_args(argv)
    try:
        if a.action=="prepare":
            n=prepare(a.images,a.out)
            print(f"Prepared {n} fictional images; complete two separate review sheets and provenance.")
        else:
            report=build(a.review,a.out,min_positive=a.min_positive,min_negative=a.min_negative)
            print(f"Built {report['images']} reviewed images. Inspect review_quality.json before benchmarking.")
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError) as exc:
        p.error(f"dataset preparation/build failed: {exc}")
    return 0


if __name__=="__main__":raise SystemExit(main())
