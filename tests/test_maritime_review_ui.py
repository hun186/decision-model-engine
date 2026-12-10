import pytest
from PIL import Image
from fastapi.testclient import TestClient

from dme import maritime_dataset as d
from dme import maritime_fixtures as f
from dme import maritime_review_ui as ui


def workspace(tmp_path):
    src=tmp_path/"source";src.mkdir()
    for i in range(2):
        Image.new("RGB",(48,48),(i*50,70,100)).save(src/f"original-{i}.png")
    review=tmp_path/"review"
    d.prepare(src,review)
    return review


def client(store):
    return TestClient(ui.create_app(store,"t"*43,19013),base_url="http://127.0.0.1:19013")


HEAD={"X-Review-Token":"t"*43}


def test_only_selected_reviewer_state_and_image(tmp_path):
    review=workspace(tmp_path)
    other=review/"review_b.csv";other.write_text("OTHER-REVIEW-SECRET")
    with client(ui.ReviewStore(review,"a")) as c:
        assert c.get("/").status_code==200
        assert c.get("/api/state").status_code==403
        assert c.get("/api/state",headers={**HEAD,"Host":"evil.example"}).status_code==403
        assert c.get("/api/state",headers={**HEAD,"Origin":"http://evil.example"}).status_code==403
        r=c.get("/api/state",headers=HEAD)
        assert r.status_code==200 and r.headers["cache-control"]=="no-store"
        assert "OTHER-REVIEW-SECRET" not in r.text and "original-" not in r.text
        assert r.json()["role"]=="a" and r.json()["completed"]==0
        assert c.get("/api/image/P00001",headers=HEAD).content==(review/"images/P00001.png").read_bytes()
        assert c.get("/api/image/inventory.json",headers=HEAD).status_code==404
        assert c.get("/review_b.csv",headers=HEAD).status_code==404


def test_draft_save_reload_complete_and_stale_conflict(tmp_path):
    review=workspace(tmp_path)
    other=(review/"review_b.csv").read_bytes()
    with client(ui.ReviewStore(review,"a")) as c:
        state=c.get("/api/state",headers=HEAD).json()
        payload={"image_id":state["image_id"],"revision":state["revision"],"labels":state["labels"]}
        payload["labels"]["vessel_visible"]="1"
        first=c.post("/api/save",headers=HEAD,json=payload)
        assert first.status_code==200 and first.json()["completed"]==0
        assert c.post("/api/save",headers=HEAD,json=payload).status_code==409
        draft=c.get("/api/state",headers=HEAD).json()
        assert draft["labels"]["vessel_visible"]=="1"
        payload={"image_id":draft["image_id"],"revision":draft["revision"],
                 "labels":dict.fromkeys(f.QUESTIONS,"U")}
        done=c.post("/api/save",headers=HEAD,json=payload).json()
        assert done["completed"]==1
    assert (review/"review_b.csv").read_bytes()==other
    restarted=ui.ReviewStore(review,"a").snapshot()
    assert restarted["image_id"]=="P00002" and restarted["completed"]==1


@pytest.mark.parametrize("fault",["bad-label","missing-label","bad-image","unknown-field","changed-image","changed-inventory"])
def test_invalid_save_preserves_draft(tmp_path,fault):
    review=workspace(tmp_path)
    with client(ui.ReviewStore(review,"a")) as c:
        state=c.get("/api/state",headers=HEAD).json()
        payload={k:state[k] for k in ("image_id","revision","labels")}
        if fault=="bad-label":payload["labels"]["vessel_visible"]="2"
        if fault=="missing-label":payload["labels"].pop("vessel_visible")
        if fault=="bad-image":payload["image_id"]="../inventory.json"
        if fault=="unknown-field":payload["role"]="b"
        if fault=="changed-image":(review/"images/P00001.png").write_bytes(b"bad")
        if fault=="changed-inventory":
            with (review/"inventory.json").open("ab") as fp:fp.write(b" ")
        before=(review/"review_a.csv").read_bytes()
        assert c.post("/api/save",headers=HEAD,json=payload).status_code in (400,404)
        assert (review/"review_a.csv").read_bytes()==before


def test_exclusive_review_lease_and_build_reject_active_editor(tmp_path):
    review=workspace(tmp_path)
    with ui.review_lease(review):
        with pytest.raises(ValueError,match="lease unavailable"):
            with ui.review_lease(review):pass
        with pytest.raises(ValueError,match="lease unavailable"):
            d.build(review,tmp_path/"dataset")
    with ui.review_lease(review):pass
