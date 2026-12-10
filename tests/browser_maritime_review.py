"""Actual local Chromium interaction, synthetic fixtures only."""
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from PIL import Image
from playwright.sync_api import sync_playwright,expect
from dme import maritime_dataset as d
from dme import maritime_review_ui as ui


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);src=root/"src";src.mkdir()
        for i in range(2):
            Image.new("RGB",(80,64),(40*i,90,120)).save(src/f"img-{i}.png")
        review=root/"review";d.prepare(src,review)
        other=(review/"review_b.csv").read_bytes()
        with ui.review_lease(review),socket.socket() as sock:
            sock.bind(("127.0.0.1",0));sock.listen(16)
            port=sock.getsockname()[1];token="t"*43
            server=uvicorn.Server(uvicorn.Config(ui.create_app(ui.ReviewStore(review,"a"),token,port),
                                  host="127.0.0.1",port=port,access_log=False,proxy_headers=False))
            thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
            thread.start()
            try:
                deadline=time.monotonic()+15
                while not server.started and thread.is_alive() and time.monotonic()<deadline:time.sleep(.05)
                assert server.started
                with sync_playwright() as p:
                    browser=p.chromium.launch(headless=True)
                    try:
                        page=browser.new_page();errors=[]
                        page.on("pageerror",lambda e:errors.append(str(e)))
                        page.goto(f"http://127.0.0.1:{port}/#{token}")
                        expect(page.locator("#status")).to_have_text("已載入圖片")
                        expect(page.locator("fieldset")).to_have_count(16)
                        expect(page.locator("#imageId")).to_have_text("P00001")
                        page.locator("input[name=vessel_visible][value='1']").check()
                        page.locator("#save").click()
                        expect(page.locator("#status")).to_have_text("已儲存")
                        page.reload()
                        expect(page.locator("#status")).to_have_text("已載入圖片")
                        expect(page.locator("input[name=vessel_visible][value='1']")).to_be_checked()
                        for field in page.locator("fieldset").all():
                            field.locator("input[value=U]").check()
                        page.locator("#saveNext").click()
                        expect(page.locator("#imageId")).to_have_text("P00002")
                        expect(page.locator("#counter")).to_have_text("1 / 2 張完成")
                        assert (review/"review_b.csv").read_bytes()==other
                        assert errors==[]
                        print("Maritime review Browser E2E PASS (synthetic images; no actual annotation)",flush=True)
                    finally:browser.close()
            finally:
                server.should_exit=True;thread.join(timeout=10)
                assert not thread.is_alive()
if __name__=="__main__":main()
