"""Hosted browser E2E using a loopback model test double, never real inference."""
import csv,io,json,os,subprocess,sys,time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
def wait_for(url,process):
    end=time.monotonic()+30
    while time.monotonic()<end:
        if process.poll() is not None: raise RuntimeError('test service exited')
        try:
            if httpx.get(url,timeout=1,trust_env=False).status_code==200:return
        except httpx.HTTPError:pass
        time.sleep(.2)
    raise RuntimeError('test service unavailable')
def main():
    env={**os.environ,'DME_API_KEY':'browser-fixture-key','DME_BACKEND':'kev','KEV_URL':'http://127.0.0.1:18008','KEV_API_KEY':''}
    children=[]
    try:
        stub=subprocess.Popen([sys.executable,'-m','uvicorn','demo_fixture_server:app','--app-dir','tests','--host','127.0.0.1','--port','18008'],cwd=ROOT,env=env)
        children.append(stub);wait_for('http://127.0.0.1:18008/health',stub)
        dme=subprocess.Popen([sys.executable,'-m','uvicorn','dme.api:app','--host','127.0.0.1','--port','19012'],cwd=ROOT,env=env)
        children.append(dme);wait_for('http://127.0.0.1:19012/health',dme)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            try:
                page=browser.new_page(accept_downloads=True)
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto('http://127.0.0.1:19012/')
                assert page.url=='http://127.0.0.1:19012/demo'
                page.locator('#key').fill('browser-fixture-key')
                page.locator('#scale').click()
                expect(page.locator('#status')).to_have_text('已載入虛構資料')
                assert len(json.loads(page.locator('#input').input_value())['documents'])==44
                page.locator('#load').click()
                page.wait_for_function("JSON.parse(document.getElementById('input').value).documents.length === 32")
                expect(page.locator('#status')).to_have_text('已載入虛構資料')
                body=json.loads(page.locator('#input').input_value())
                body['documents']=body['documents'][:1]
                page.locator('#input').fill(json.dumps(body,ensure_ascii=False))
                page.locator('details').first.locator('summary').click()
                page.locator('#loadreq').click()
                expect(page.locator('#status')).to_have_text('已載入虛構長篇要項')
                page.locator('#compile').click()
                expect(page.locator('#apply')).to_be_enabled()
                page.locator('#apply').click()
                expect(page.locator('#status')).to_have_text('已套用確認後的長篇要項')
                actual=json.loads(page.locator('#input').input_value())
                assert len(actual['requirements'])==2 and len(actual['documents'])==1
                page.locator('#mode').select_option('chunked')
                page.locator('#run').click()
                expect(page.locator('#status')).to_have_text('已取得實際 API 結果',timeout=30000)
                expect(page.locator('#jobtiming')).to_contain_text('總耗時：')
                expect(page.locator('#jobwork')).to_contain_text('100%')
                expect(page.locator('#jobwork')).to_contain_text('預估剩餘：0.0 秒')
                expect(page.locator('#rows tr')).to_have_count(4)
                assert '候選' in page.locator('#rows').inner_text()
                expect(page.locator('#export')).to_be_enabled()
                with page.expect_download() as event:page.locator('#export').click()
                download=event.value
                result=json.loads(Path(download.path()).read_text(encoding='utf-8'))
                assert result['pairs']==4 and result['document_mode']=='chunked'
                assert result['results'][0]['decisions'][0]['evidence_candidates']
                # Verify CSV & Excel result download for /v1/jobs + Excel template download & re-import.
                expect(page.locator('#exportcsv')).to_be_enabled()
                with page.expect_download() as csv_res_ev:page.locator('#exportcsv').click()
                csv_bytes=Path(csv_res_ev.value.path()).read_bytes()
                assert csv_bytes.startswith(b'\xef\xbb\xbf')
                csv_rows=list(csv.reader(io.StringIO(csv_bytes.decode('utf-8-sig'))))
                assert csv_rows[0]==['document_id','requirement_id','aspect_id','score','status','units','evidence_count','evidence_excerpts']
                assert len(csv_rows)==5
                expect(page.locator('#exportxlsx')).to_be_enabled()
                with page.expect_download() as xlsx_res_ev:page.locator('#exportxlsx').click()
                assert Path(xlsx_res_ev.value.path()).read_bytes()[:2]==b'PK'
                with page.expect_download() as tpl_ev:page.locator('#dltemplate').click()
                tpl_path=Path(tpl_ev.value.path())
                assert tpl_path.read_bytes()[:2]==b'PK'
                page.locator('#xlsxin').set_input_files(str(tpl_path))
                expect(page.locator('#status')).to_have_text('已匯入 Excel 工作簿',timeout=10000)
                page.locator('#checkruntime').click()
                expect(page.locator('#status')).to_have_text('已更新本進程執行狀態')
                expect(page.locator('#runtime')).to_contain_text('並發上限：')
                expect(page.locator('#runtime')).to_contain_text('呼叫（中/等/成/敗/逾時）：')
                expect(page.locator('#runtime')).to_contain_text('不代表模型就緒')
                assert '0/0/0/0/0' not in page.locator('#runtime').text_content()
                # Also verify simplified 4-field /v1/screen/jobs flow with document_mode='auto' & Excel export.
                page.locator('#loadsimple').click()
                expect(page.locator('#status')).to_have_text('已載入極簡虛構資料')
                assert page.locator('#apimode').input_value()=='screen'
                assert page.locator('#mode').input_value()=='auto'
                page.locator('#run').click()
                expect(page.locator('#status')).to_have_text('已取得實際 API 結果',timeout=30000)
                expect(page.locator('#jobtiming')).to_contain_text('總耗時：')
                expect(page.locator('#jobwork')).to_contain_text('100%')
                expect(page.locator('#jobwork')).to_contain_text('預估剩餘：0.0 秒')
                expect(page.locator('#rows tr')).to_have_count(6)
                with page.expect_download() as event2:page.locator('#export').click()
                simple_result=json.loads(Path(event2.value.path()).read_text(encoding='utf-8'))
                assert simple_result['pairs']==6 and simple_result['document_mode']=='auto'
                assert len(simple_result['matches'])==6
                with page.expect_download() as sxlsx_ev:page.locator('#exportxlsx').click()
                assert Path(sxlsx_ev.value.path()).read_bytes()[:2]==b'PK'
                # Reopen without original input, reattach to each retained API format.
                page.reload()
                page.locator('#key').fill('browser-fixture-key')
                page.locator('#refreshjobs').click()
                expect(page.locator('#status')).to_have_text('已取得 1 筆既有任務')
                match_id=page.locator('#jobpick option').nth(1).get_attribute('value')
                page.locator('#jobpick').select_option(match_id)
                page.locator('#attachjob').click()
                expect(page.locator('#status')).to_have_text('已取得實際 API 結果',timeout=30000)
                expect(page.locator('#jobtiming')).to_contain_text('總耗時：')
                expect(page.locator('#jobwork')).to_contain_text('100%')
                expect(page.locator('#jobwork')).to_contain_text('預估剩餘：0.0 秒')
                expect(page.locator('#rows tr')).to_have_count(4)
                assert '原始提交內容未取回' in page.locator('#docs').text_content()
                page.locator('#apimode').select_option('screen')
                expect(page.locator('#attachjob')).to_be_disabled()
                page.locator('#refreshjobs').click()
                expect(page.locator('#status')).to_have_text('已取得 1 筆既有任務')
                screen_id=page.locator('#jobpick option').nth(1).get_attribute('value')
                assert screen_id != match_id
                page.locator('#jobpick').select_option(screen_id)
                page.locator('#attachjob').click()
                expect(page.locator('#status')).to_have_text('已取得實際 API 結果',timeout=30000)
                expect(page.locator('#jobtiming')).to_contain_text('總耗時：')
                expect(page.locator('#jobwork')).to_contain_text('100%')
                expect(page.locator('#jobwork')).to_contain_text('預估剩餘：0.0 秒')
                expect(page.locator('#rows tr')).to_have_count(6)
                with page.expect_download() as attached_csv_ev:page.locator('#exportcsv').click()
                scsv_bytes=Path(attached_csv_ev.value.path()).read_bytes()
                assert scsv_bytes.startswith(b'\xef\xbb\xbf')
                assert len(list(csv.reader(io.StringIO(scsv_bytes.decode('utf-8-sig')))))==7
                with page.expect_download() as attached_ev:page.locator('#exportxlsx').click()
                assert Path(attached_ev.value.path()).read_bytes()[:2]==b'PK'
                page.locator('#refreshjobs').click()
                expect(page.locator('#status')).to_have_text('已取得 1 筆既有任務')
                page.locator('#jobpick').select_option(screen_id)
                page.locator('#checkruntime').click()
                expect(page.locator('#runtime')).to_contain_text('並發上限：')
                page.locator('#key').fill('wrong-key')
                expect(page.locator('#attachjob')).to_be_disabled()
                expect(page.locator('#runtime')).to_have_text('')
                page.locator('#checkruntime').click()
                expect(page.locator('#status')).to_contain_text('HTTP 401')
                expect(page.locator('#runtime')).to_have_text('')
                page.locator('#refreshjobs').click()
                expect(page.locator('#status')).to_contain_text('HTTP 401')
                expect(page.locator('#jobpick option')).to_have_count(1)
                assert errors==[]
                print('Browser E2E PASS (loopback test double; no real model)',flush=True)
            finally:browser.close()
    finally:
        for p in reversed(children):
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':main()
