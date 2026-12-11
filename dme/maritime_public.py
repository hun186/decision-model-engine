"""Offline SeaDronesSee ODv2 validation import; positive evidence only."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from . import maritime_dataset as d, maritime_fixtures as f

SCHEMA="d3-maritime-sds-odv2-positive-v1"
SOURCE="SeaDronesSee ODv2 validation, CC0 1.0, operator-supplied original files"
STATE="Assess only visible cues in this image. Each question is independent. Do not infer identity, location, intent, or actual emergency status."
TAXONOMY={"ignored","swimmer","boat","jetski","life_saving_appliances","buoy"}
# Conservative presence-only mapping. No absence, distress, navigation
# function, vessel subtype, identity, or other label inferred.
MAPPING={"swimmer":"person_in_water","boat":"vessel_visible","life_saving_appliances":"lifesaving_gear"}
LIMITATIONS=["positive evidence only; absent or unsupported annotations are unknown",
 "no precision, specificity, F1, calibration or general recognition accuracy claim",
 "one image per operator-verified source group; groups are not independently authenticated",
 "source selected for annotated positives, not representative of real-world prevalence",
 "JPEG re-encoding preserves dimensions; small-object visibility may change",
 "not an operational rescue or vessel identification system"]
MAX_SOURCE=64*1024*1024


def load_annotations(path):
    raw=d.read_limited(path,MAX_SOURCE)
    obj=json.loads(raw,object_pairs_hook=d.unique_object)
    cats={c["id"]:c["name"].strip().lower().replace(" ","_") for c in obj["categories"]}
    if set(cats.values())!=TAXONOMY or len(cats)!=len(TAXONOMY):
        raise ValueError("expected exact ODv2 categories")
    images={}
    for item in obj["images"]:
        k=item["id"];name=item["file_name"]
        if (type(k) is not int or k<0 or k in images or not isinstance(name,str)
                or Path(name).name!=name or "/" in name or "\\" in name
                or Path(name).suffix.lower() not in d.EXTS):
            raise ValueError("invalid image record")
        if any(type(item.get(key)) is not int or not 32<=item[key]<=16000 for key in ("width","height")):
            raise ValueError("invalid source dimensions")
        images[k]=item
    if not 1<=len(images)<=20000:raise ValueError("invalid source count")
    labels=defaultdict(set)
    seen=set()
    for ann in obj["annotations"]:
        k=ann["image_id"];cat=ann["category_id"];aid=ann["id"]
        if aid in seen or k not in images or cat not in cats:raise ValueError("invalid annotation")
        seen.add(aid)
        if ann.get("ignore",0) or ann.get("iscrowd",0):continue
        box=ann["bbox"]
        if (not isinstance(box,list) or len(box)!=4 or any(type(v) not in (int,float) or not -1e6<v<1e6 for v in box)
                or box[2]<=0 or box[3]<=0):raise ValueError("invalid bounding box")
        x,y,w,h=box
        if x<0 or y<0 or x+w>images[k]["width"]+.01 or y+h>images[k]["height"]+.01:continue
        if cats[cat] in MAPPING:labels[k].add(MAPPING[cats[cat]])
    return images,labels,d.sha(raw)


def load_groups(path,images):
    raw=d.read_limited(path,d.MAX_META)
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    if reader.fieldnames!=["image_id","scene_group"]:raise ValueError("groups CSV must have image_id,scene_group")
    groups={}
    for row in reader:
        k=int(row["image_id"])
        if k not in images or k in groups or None in row or not d.safe_id(row["scene_group"]):
            raise ValueError("invalid group row")
        groups[k]=row["scene_group"]
    if not groups:raise ValueError("no verified source groups")
    return groups,d.sha(raw)


def encode(raw,item):
    from PIL import Image
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("PNG","JPEG","WEBP") or getattr(im,"n_frames",1)!=1:
            raise ValueError("unsupported source image")
        if im.size!=(item["width"],item["height"]) or im.width*im.height>30_000_000:
            raise ValueError("source image dimensions differ or exceed limit")
        if im.getexif().get(274,1)!=1:raise ValueError("source orientation needs verification")
        if "A" in im.getbands() or "transparency" in im.info:
            if im.convert("RGBA").getchannel("A").getextrema()[0]<255:raise ValueError("transparent source")
        rgb=im.convert("RGB")
        clean=Image.new("RGB",rgb.size);clean.paste(rgb)
        pixels=d.sha(f"{clean.width}x{clean.height}:".encode()+clean.tobytes())
        out=io.BytesIO();clean.save(out,"JPEG",quality=95,subsampling=0)
        data=out.getvalue()
        if len(data)>d.MAX_BYTES:raise ValueError("encoded image exceeds benchmark size; no silent resizing")
        return data,pixels


def build(images_dir,annotations,groups_file,out,*,limit=500,seed=20261211):
    if type(limit) is not int or not 1<=limit<=2000:raise ValueError("limit must be 1..2000")
    root=Path(images_dir).resolve();out=Path(out)
    if not root.is_dir() or out.resolve().is_relative_to(root):raise ValueError("invalid input/output roots")
    images,labels,annotation_sha=load_annotations(annotations)
    groups,groups_sha=load_groups(groups_file,images)
    by_group=defaultdict(list)
    for k,g in groups.items():
        if labels[k]:by_group[g].append(k)
    rng=random.Random(seed)
    order=sorted(by_group);rng.shuffle(order)
    out.mkdir(parents=True,exist_ok=False);(out/"images").mkdir()
    records=[];pixels=set();duplicate_count=0
    for group in order:
        if len(records)>=limit:break
        ids=sorted(by_group[group]);rng.shuffle(ids)
        for k in ids:
            item=images[k];path=root/item["file_name"]
            if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
                raise ValueError("selected image missing or unsafe")
            raw=d.read_limited(path,MAX_SOURCE);data,pixel_sha=encode(raw,item)
            if pixel_sha in pixels:
                duplicate_count+=1;continue
            pixels.add(pixel_sha)
            ident=f"R{len(records)+1:05d}";rel=f"images/{ident}.jpg"
            with (out/rel).open("xb") as fp:fp.write(data)
            gold=dict.fromkeys(f.QUESTIONS)
            for q in labels[k]:gold[q]=1
            records.append({"image_id":ident,"scene_id":ident,"variant":"base",
               "scenario":"public_sar","path":rel,"sha256":d.sha(data),"gold":gold,
               "source_image_id":k,"source_sha256":d.sha(raw),"width":item["width"],"height":item["height"]})
            break
    if not records:raise ValueError("no eligible distinct positive images")
    support={q:sum(row["gold"][q]==1 for row in records) for q in f.QUESTIONS}
    report={"schema":"d3-sds-import-v1","source":SOURCE,"license":"CC0-1.0",
       "annotation_sha256":annotation_sha,"group_mapping_sha256":groups_sha,
       "requested_limit":limit,"eligible_groups":len(order),"image_count":len(records),
       "exact_pixel_duplicates_skipped":duplicate_count,"seed":seed,"positive_support":support,
       "limitations":LIMITATIONS}
    d.write_json(out/"source_report.json",report)
    d.write_json(out/"dataset.json",{"schema":SCHEMA,"source":SOURCE,"state":STATE,
       "questions":f.QUESTIONS,"labels_zh":f.LABELS,"images":records,
       "source_report_sha256":d.sha((out/"source_report.json").read_bytes()),"limitations":LIMITATIONS})
    return report


def validate(manifest,root):
    path=Path(root)/"source_report.json"
    if path.is_symlink() or not path.resolve().is_relative_to(Path(root).resolve()):raise ValueError("unsafe source report")
    raw=d.read_limited(path,d.MAX_META)
    if d.sha(raw)!=manifest.get("source_report_sha256"):raise ValueError("source report hash mismatch")
    report=json.loads(raw,object_pairs_hook=d.unique_object)
    rows=manifest["images"]
    if (manifest.get("source")!=SOURCE or manifest.get("state")!=STATE
            or manifest.get("questions")!=f.QUESTIONS or manifest.get("labels_zh")!=f.LABELS
            or report.get("schema")!="d3-sds-import-v1" or report.get("license")!="CC0-1.0"
            or report.get("image_count")!=len(rows)):
        raise ValueError("source contract mismatch")
    for row in rows:
        if (row["variant"]!="base" or row["scenario"]!="public_sar" or row["scene_id"]!=row["image_id"]
                or not any(v==1 for v in row["gold"].values())
                or any(v is not None and (v!=1 or q not in MAPPING.values()) for q,v in row["gold"].items())):
            raise ValueError("invalid positive-only gold")
    if report.get("positive_support")!={q:sum(row["gold"][q]==1 for row in rows) for q in f.QUESTIONS}:
        raise ValueError("source label counts mismatch")


def restrict_metrics(value):
    """Remove metrics that would imply verified negatives or calibrated scores."""
    if isinstance(value,list):
        for row in value:restrict_metrics(row)
    elif isinstance(value,dict):
        for k,v in value.items():
            if (k.startswith(("precision","specificity","f1","macro_f1","accuracy","brier","exact_match","high_confidence_false_positive"))
                    and not k.endswith("question_count")):
                value[k]=None
            elif k=="macro_f1_question_count":value[k]=0
            else:restrict_metrics(v)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    p.add_argument("--annotations",type=Path,required=True)
    p.add_argument("--groups",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--limit",type=int,default=500)
    p.add_argument("--seed",type=int,default=20261211)
    p.add_argument("--confirm-official-validation-and-groups",action="store_true")
    a=p.parse_args(argv)
    if not a.confirm_official_validation_and_groups:p.error("confirm official ODv2 validation files and manually verified source groups")
    try:report=build(a.images,a.annotations,a.groups,a.out,limit=a.limit,seed=a.seed)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,ImportError) as exc:p.error(str(exc))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0


if __name__=="__main__":raise SystemExit(main())
