import csv
import json
from pathlib import Path

import pytest
from PIL import Image,PngImagePlugin

from dme import maritime_dataset as d
from dme import d3_vision_benchmark as b
from dme import maritime_fixtures as f


def setup(tmp_path,count=2):
    src=tmp_path/"source";src.mkdir()
    for i in range(count):
        img=Image.new("RGB",(48,48),(i*40,90,120))
        meta=PngImagePlugin.PngInfo();meta.add_text("secret","test metadata")
        img.save(src/f"source-{i}.png",pnginfo=meta)
    review=tmp_path/"review"
    assert d.prepare(src,review)==count
    return review


def reviewed(review,*,disagree=False):
    p=review/"provenance.json";data=json.loads(p.read_bytes())
    for k in ("operator_attests_fictional_authorized_images","operator_attests_separate_blind_reviews",
              "operator_attests_distinct_base_scenes"):data[k]=True
    data["reviewer_a_id"]="rater-A";data["reviewer_b_id"]="rater-B"
    for i,row in enumerate(data["images"]):
        row.update(source_scene_id=f"scene-{i}",generation_family="family",scenario="test")
    p.write_text(json.dumps(data),encoding="utf-8")
    for name in ("review_a.csv","review_b.csv"):
        p=review/name
        with p.open(encoding="utf-8-sig",newline="") as fp:rows=list(csv.DictReader(fp))
        for i,row in enumerate(rows):
            for q in f.QUESTIONS:row[q]=str(i%2)
        if disagree and name=="review_b.csv":
            rows[0]["vessel_visible"]="1"
            rows[1]["person_in_water"]="U"
        with p.open("w",encoding="utf-8-sig",newline="") as fp:
            w=csv.DictWriter(fp,fieldnames=d.LABEL_FIELDS);w.writeheader();w.writerows(rows)


def test_two_reviews_build_import_and_disagreement_unscored(tmp_path):
    review=setup(tmp_path);reviewed(review,disagree=True)
    with Image.open(review/"images/P00001.png") as img:assert not img.info
    before={str(p.relative_to(review)):p.read_bytes() for p in review.rglob("*") if p.is_file()}
    out=tmp_path/"dataset"
    report=d.build(review,out)
    m,rows,root,_=b.load_dataset(out,{"base"})
    assert m["schema"]==d.SCHEMA and len(rows)==2
    assert rows[0]["gold"]["vessel_visible"] is None
    assert rows[1]["gold"]["person_in_water"] is None
    assert report["per_question"]["vessel_visible"]["disagreement"]==1
    assert report["per_question"]["person_in_water"]["jointly_binary"]==1
    assert "reviewer_a_id" not in m
    assert before=={str(p.relative_to(review)):p.read_bytes() for p in review.rglob("*") if p.is_file()}


def test_prepare_rejects_duplicate_pixels(tmp_path):
    src=tmp_path/"src";src.mkdir()
    im=Image.new("RGB",(48,48),(20,30,40))
    im.save(src/"a.png");im.save(src/"b.webp",lossless=True)
    with pytest.raises(ValueError,match="duplicate decoded"):d.prepare(src,tmp_path/"review")


@pytest.mark.parametrize("fault",["blank","attestation","reviewer","scene","hash","image","support"])
def test_build_rejects_invalid_or_unreviewed_input(tmp_path,fault):
    review=setup(tmp_path);reviewed(review)
    p=review/"provenance.json";data=json.loads(p.read_bytes())
    minimum=0
    if fault=="attestation":data["operator_attests_separate_blind_reviews"]=False
    elif fault=="reviewer":data["reviewer_b_id"]="RATER-A"
    elif fault=="scene":data["images"][1]["source_scene_id"]=data["images"][0]["source_scene_id"]
    elif fault=="image":(review/"images/P00001.png").write_bytes(b"bad")
    elif fault=="support":minimum=2
    elif fault in ("blank","hash"):
        path=review/"review_a.csv"
        with path.open(encoding="utf-8-sig",newline="") as fp:rows=list(csv.DictReader(fp))
        rows[0]["vessel_visible" if fault=="blank" else "image_sha256"]=""
        with path.open("w",encoding="utf-8-sig",newline="") as fp:
            w=csv.DictWriter(fp,fieldnames=d.LABEL_FIELDS);w.writeheader();w.writerows(rows)
    p.write_text(json.dumps(data),encoding="utf-8")
    out=tmp_path/"new"
    with pytest.raises(ValueError):d.build(review,out,min_positive=minimum)
    assert not (out/"dataset.json").exists()


def test_blank_template_has_no_gold_or_provenance_fields(tmp_path):
    review=setup(tmp_path,1)
    with (review/"review_a.csv").open(encoding="utf-8-sig") as fp:row=next(csv.DictReader(fp))
    assert set(row)==set(d.LABEL_FIELDS) and all(row[q]=="" for q in f.QUESTIONS)
    assert "scenario" not in row and "original_filename" not in row


def test_prepare_rejects_transparent_images(tmp_path):
    src=tmp_path/"src";src.mkdir()
    Image.new("RGBA",(48,48),(255,0,0,0)).save(src/"transparent.png")
    with pytest.raises(ValueError,match="transparent"):d.prepare(src,tmp_path/"review")


@pytest.mark.parametrize("fault",["sidecar","gold","question"])
def test_reviewed_import_checks_quality_and_question_contract(tmp_path,fault):
    review=setup(tmp_path);reviewed(review)
    out=tmp_path/"dataset";d.build(review,out)
    if fault=="sidecar":
        with (out/"review_quality.json").open("ab") as fp:fp.write(b" ")
    else:
        p=out/"dataset.json";m=json.loads(p.read_bytes())
        if fault=="gold":m["images"][0]["gold"]["vessel_visible"]=1
        else:m["questions"]["vessel_visible"]["instructions"]="different question"
        p.write_text(json.dumps(m),encoding="utf-8")
    with pytest.raises(ValueError):b.load_dataset(out,{"base"})
