import json
import pytest
from PIL import Image
from dme import maritime_public as p, d3_vision_benchmark as b


def source(tmp_path):
    root=tmp_path/"src";root.mkdir()
    for i in range(3):Image.new("RGB",(48,48),(20+i*30,80,120)).save(root/f"{i}.png")
    categories=[{"id":i,"name":n} for i,n in enumerate(sorted(p.TAXONOMY))]
    ids={c["name"]:c["id"] for c in categories}
    a=tmp_path/"val.json"
    a.write_text(json.dumps({"images":[{"id":i,"file_name":f"{i}.png","width":48,"height":48} for i in range(3)],
        "categories":categories,"annotations":[{"id":i,"image_id":i,"category_id":ids[n],"bbox":[1,1,10,10]}
        for i,n in enumerate(["swimmer","boat","life_saving_appliances"])]}))
    g=tmp_path/"groups.csv";g.write_text("image_id,scene_group\n0,A\n1,A\n2,B\n")
    return root,a,g


def test_import_one_per_group_and_unknown_not_negative(tmp_path):
    root,a,g=source(tmp_path)
    out=tmp_path/"dataset"
    report=p.build(root,a,g,out,limit=500)
    m,rows,_,_=b.load_dataset(out,{"base"})
    assert report["image_count"]==2 and m["schema"]==p.SCHEMA
    assert all(set(row["gold"].values())=={None,1} for row in rows)
    assert all(row["gold"]["person_distress_cue"] is None for row in rows)
    assert all(row["gold"]["naval_style"] is None for row in rows)
    assert sum(report["positive_support"].values())==2
    assert "fictional" not in m["state"]


def test_modified_source_report_rejected(tmp_path):
    root,a,g=source(tmp_path);out=tmp_path/"dataset";p.build(root,a,g,out)
    with (out/"source_report.json").open("ab") as f:f.write(b" ")
    with pytest.raises(ValueError,match="hash mismatch"):b.load_dataset(out,{"base"})


def test_unknown_taxonomy_rejected(tmp_path):
    root,a,g=source(tmp_path)
    obj=json.loads(a.read_text());obj["categories"][0]["name"]="other";a.write_text(json.dumps(obj))
    with pytest.raises(ValueError,match="categories"):p.build(root,a,g,tmp_path/"dataset")


def test_positive_only_restricts_metrics():
    m={"precision_valid":1.0,"recall_all_positives":.7,"f1_valid":.8,"macro_f1_question_count":2,
       "threshold_sweep":[{"accuracy_all":.9,"specificity_all_negatives":None,"brier_valid":.2}]}
    p.restrict_metrics(m)
    assert m["precision_valid"] is None and m["f1_valid"] is None and m["recall_all_positives"]==.7
    assert m["macro_f1_question_count"]==0 and m["threshold_sweep"][0]["accuracy_all"] is None


def test_procedural_requires_explicit_smoke(tmp_path):
    out=tmp_path/"out"
    with pytest.raises(SystemExit):b.main(["--out",str(out)])
    assert not out.exists()
