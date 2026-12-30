"""Smoke test the actual mobile dashboard and alignment confirmation workflow."""
import os, sys
sys.path.insert(0, os.getcwd())
from kaan.gateway.api import GatewayServer
from kaan.gateway.engine import Engine, DayAgg
from kaan.site import default_site, DAY
from playwright.sync_api import sync_playwright

# This optional test uses an installed Chrome and Playwright.

e = Engine(default_site())
a=e.idx['B1']
def day(draw):
    g=DayAgg(e.A)
    g.prod_kw[a],g.prod_min[a]=840*draw,840
    g.on_min[a],g.kwh[a]=840,14*draw
    return g

pre=[10.1,9.9,10.1,9.9,10.1,9.9,10.]*2
for d,draw in enumerate(pre):
    e.days[d]=day(draw)
e.t=14*DAY
m=e.mark_measure('misalignment','B1','Browser test')
def advance(d):
    with e.lock:
        e.t=d*DAY
        g=day(pre[d-15]-.13 if d<=28 else 9.8)
        e.days[d]=g
        e._settle_measures(d,g)
for d in range(15,19):
    advance(d)
assert not e.ledger.rows
server=GatewayServer(e,host='127.0.0.1',port=0)
server.start()
base=f'http://127.0.0.1:{server.server_address[1]}'
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(channel="chrome",headless=True)
        page=browser.new_page(viewport={'width':390,'height':844}, extra_http_headers={'Connection':'close'})
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.on('response',lambda res:errors.append(res.url) if res.status>=400 else None)
        page.on('requestfailed',lambda r:errors.append((r.url,r.failure)) if r.failure!='net::ERR_ABORTED' else None)
        page.on('console',lambda msg: print('Browser',msg.text[:200],flush=True) if msg.type=='error' else None)
        def check(url,*words):
            if page.url == base+url:
                page.reload(wait_until='load',timeout=60000)
            else:
                page.goto(base+url,wait_until='load',timeout=60000)
            if url == '/#/evidence':
                page.locator("#e-body details > summary").first.click()
            for word in words:
                try:
                    page.wait_for_function("word => document.body.innerText.includes(word)",arg=word,timeout=60000)
                except Exception:
                    print(page.locator('body').inner_text()[:800],errors)
                    raise
            print('OK',url,*words,flush=True)
        check('/#/savings','Awaiting sustained drop (4 eligible days)')
        check('/report','Awaiting sustained drop','four standard errors')
        for d in range(19,29):
            advance(d)
        assert len(e.ledger.rows)>0 and e.ledger.verify()['ok']
        check('/#/savings','Limited credit after two 7-day checks')
        check('/report','Limited credit after two 7-day checks')
        for d in range(29,35):
            advance(d)
        assert "limited_alignment" not in m and e.ledger.verify()['ok']
        check('/#/savings','Save a dated report','Browser test')
        assert 'Awaiting sustained drop' not in page.locator('body').inner_text()
        check('/report','Browser test','synthetic')
        import csv, io, json
        response=page.request.get(base+'/api/ledger.csv')
        assert response.ok
        rows=list(csv.DictReader(io.StringIO(response.text())))
        assert len(rows)==len(e.ledger.rows) and rows[-1]["hash"]==e.ledger.rows[-1]["hash"]
        assert any("strong_confirmation_day" in json.loads(r["evidence"]) for r in rows)
        assert abs(sum(float(r["kwh_saved"]) for r in rows)-m["kwh"])<1e-6
        print("OK downloaded CSV contains the limited credit and released difference and the correct chain head")
        check('/#/evidence','11/33','33/33','9000','synthetic comparison group','3,205','0 rows')
        page.wait_for_function("Array.from(document.images).every(img=>img.complete && img.naturalWidth>0)",timeout=60000)
        if os.path.isfile('sims/results/sim_b_15000.json'):
            assert '15000' in page.locator('body').inner_text() and 'Fresh set of 40 factories' in page.locator('body').inner_text()
            print('OK held-out cohort')
        # Recreate two simulated work orders on a new gateway.
        from random import Random
        def new_gateway(pre):
            global server,e,m,base
            # Stop the old page's one-second polling before closing that server.
            page.goto("about:blank")
            server.shutdown()
            server.server_close()
            e=Engine(default_site())
            for i,draw in enumerate(pre):
                e.days[i]=day(draw)
            e.t=len(pre)*DAY
            m=e.mark_measure('misalignment','B1','Repair review')
            server=GatewayServer(e,host='127.0.0.1',port=0)
            server.start()
            base=f'http://127.0.0.1:{server.server_address[1]}'
        def settle(draws):
            for v in draws:
                e.t+=DAY
                e._settle_measures(e.t//DAY,day(v))
        new_gateway([9.9]*9+[10.1]*9)
        settle([9.4]*5)
        check('/#/savings','Awaiting a second check','estimated standard error')
        check('/report','Awaiting a second check','estimated standard error')
        assert not e.ledger.rows
        rng=Random(14072)
        new_gateway([16*rng.gauss(1,.01) for _ in range(18)])
        settle([16*rng.gauss(1,.01)*.99 for _ in range(18)])
        check('/#/savings','Limited credit reviewed after 18 eligible days')
        check('/report','Limited credit reviewed after 18 eligible days','outstanding balance')
        response=page.request.get(base+'/api/ledger.csv')
        rows=list(csv.DictReader(io.StringIO(response.text())))
        assert any('reconciliation_day' in json.loads(r['evidence']) for r in rows)
        assert abs(sum(float(r['kwh_saved']) for r in rows)-m['kwh'])<1e-6
        assert e.ledger.verify()['ok']
        print('OK reconciliation export and chain')

        from sims.check_production_repairs import series, day_reading
        readings=list(series(23000,'higher',.0003,.5))
        new_gateway([])
        with e.lock:
            for d,(rate,kw) in enumerate(readings[:18]):
                day_reading(e,a,d,rate,kw)
            e.t=18*DAY
            m=e.mark_measure('misalignment','B1','Production check')
            for d,(rate,kw) in enumerate(readings[18:-1],19):
                e.t=d*DAY
                e._settle_measures(d,day_reading(e,a,d,rate,kw*.99))
        assert not e.ledger.rows
        check('/#/savings','Checking repeated production levels (19 of 20 days)')
        with e.lock:
            rate,kw=readings[-1]
            e.t=38*DAY
            e._settle_measures(38,day_reading(e,a,38,rate,kw*.99))
        check('/#/savings','Verified at repeated production levels','Usual movement')
        check('/report','Verified at repeated production levels','Output-adjusted change at repair','Meter drift allowance')
        response=page.request.get(base+'/api/ledger.csv')
        rows=list(csv.DictReader(io.StringIO(response.text())))
        assert len(rows)==20 and all('matched_trial' in json.loads(r['evidence']) for r in rows)
        assert abs(sum(float(r['kwh_saved']) for r in rows)-m['kwh'])<1e-6
        assert e.ledger.verify()['ok']
        print('OK matched production export and chain')
        from sims.check_repair_history import history
        before,after=history(31000,0.)
        new_gateway([])
        with e.lock:
            for d,(rate,kw) in enumerate(before):
                day_reading(e,a,d,rate,kw)
            e.t=120*DAY
            m=e.mark_measure('misalignment','B1','Long review')
            for d,(rate,kw) in enumerate(after[:-1],121):
                e.t=d*DAY
                e._settle_measures(d,day_reading(e,a,d,rate,kw*.985))
        assert not e.ledger.rows
        check('/#/savings','119 of 120 days')
        with e.lock:
            rate,kw=after[-1]
            e.t=240*DAY
            e._settle_measures(240,day_reading(e,a,240,rate,kw*.985))
        check('/#/savings','Verified across six production blocks')
        check('/report','Verified across six production blocks','Average credit capped')
        rows=list(csv.DictReader(io.StringIO(page.request.get(base+'/api/ledger.csv').text())))
        assert rows and all('history_review' in json.loads(r['evidence']) for r in rows)
        assert abs(sum(float(r['kwh_saved']) for r in rows)-m['kwh'])<1e-6
        assert e.ledger.verify()['ok']
        print('OK deferred verification and export')
        print('Chrome',browser.version,'390x844',errors)
        assert not errors
        browser.close()
finally:
    server.shutdown()
    server.server_close()


