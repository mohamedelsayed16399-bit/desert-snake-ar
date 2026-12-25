#!/usr/bin/env python3
"""محاكاة لعب headless: قيادة تلقائية BFS + ميكانيكا + سحب بشري + FPS. صفر أخطاء مطلوب."""
import threading, http.server, functools, os, json, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
srv = http.server.HTTPServer(("127.0.0.1", 0),
        functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/index.html"

AUTOPILOT = """(ticks) => {
  const T = window.__t, N = 18, D = [[1,0],[-1,0],[0,1],[0,-1]];
  T.newGame(); let deaths = 0;
  const key = (x,y) => x + ',' + y;
  function blocked(s) {
    const b = new Set();
    s.sn.slice(0,-1).forEach(p => b.add(key(p.x,p.y)));
    s.rocks.forEach(p => b.add(key(p.x,p.y)));
    s.scorp.forEach(p => { b.add(key(p.x,p.y));
      b.add(key((p.x+(p.dx?p.sg:0)+N)%N,(p.y+(p.dx?0:p.sg)+N)%N)); });
    return b;
  }
  function bfs(s, tx, ty) {
    const b = blocked(s), h = s.sn[0], q = [[h.x,h.y,null]], seen = new Set([key(h.x,h.y)]);
    while (q.length) { const [x,y,first] = q.shift();
      for (const [dx,dy] of D) { const nx=(x+dx+N)%N, ny=(y+dy+N)%N, k=key(nx,ny);
        if (seen.has(k) || b.has(k)) continue;
        const f = first || [dx,dy];
        if (nx===tx && ny===ty) return f;
        seen.add(k); q.push([nx,ny,f]); } }
    return null;
  }
  function space(s, sx, sy) { const b = blocked(s), q=[[sx,sy]], seen=new Set([key(sx,sy)]);
    while (q.length && seen.size < 120) { const [x,y]=q.shift();
      for (const [dx,dy] of D) { const nx=(x+dx+N)%N, ny=(y+dy+N)%N, k=key(nx,ny);
        if (!seen.has(k) && !b.has(k)) { seen.add(k); q.push([nx,ny]); } } }
    return seen.size; }
  for (let i = 0; i < ticks; i++) {
    const s = T.st(); if (s.over) { deaths++; break; }
    let mv = s.food && bfs(s, s.food.x, s.food.y);
    if (!mv) { let best = -1; const h = s.sn[0], b = blocked(s);
      for (const [dx,dy] of D) { if (dx===-s.dir.x && dy===-s.dir.y) continue;
        const nx=(h.x+dx+N)%N, ny=(h.y+dy+N)%N;
        if (b.has(key(nx,ny))) continue;
        const sp = space(s,nx,ny); if (sp>best) { best=sp; mv=[dx,dy]; } } }
    if (mv) T.setDir(mv[0], mv[1]);
    T.tick();
  }
  const s = T.st();
  return {score:s.score, eaten:s.eaten, len:s.sn.length, over:s.over,
          rocks:s.rocks.length, scorp:s.scorp.length};
}"""

MECHANICS = """() => {
  const T = window.__t, out = {};
  // لفّ الحائط
  T.newGame(); let s = T.st();
  s.sn.length=0; [[17,5],[16,5],[15,5]].forEach(p=>s.sn.push({x:p[0],y:p[1]}));
  T.setDir(1,0); T.tick(); out.wrap = T.st().sn[0].x === 0;
  // ذهبي -> شبح، ثم عبور الجسم بلا موت
  T.newGame();
  for (let i=0;i<4;i++){ s=T.st(); s.rocks.length=0; s.scorp.length=0;
    s.food.x=(s.sn[0].x+1)%18; s.food.y=s.sn[0].y; T.tick(); }
  s=T.st(); out.goldSpawned = !!s.gold;
  if (s.gold){ s.gold.x=(s.sn[0].x+1)%18; s.gold.y=s.sn[0].y; T.tick(); }
  out.ghost = T.st().ghost > 0;
  // واحة تقصّر +20
  T.newGame();
  for (let i=0;i<6;i++){ s=T.st(); s.rocks.length=0; s.scorp.length=0;
    if (s.gold){s.gold.x=0;s.gold.y=0;} s.food.x=(s.sn[0].x+1)%18; s.food.y=s.sn[0].y; T.tick(); }
  s=T.st(); out.oasisSpawned = !!s.oasis;
  const lenBefore=s.sn.length, scoreBefore=s.score;
  if (s.oasis){ s.oasis.x=(s.sn[0].x+1)%18; s.oasis.y=s.sn[0].y; T.tick(); }
  s=T.st(); out.oasisShrink = s.sn.length === Math.max(3,lenBefore-2)+0 || s.sn.length < lenBefore;
  out.oasisScore = s.score === scoreBefore+20;
  // موت بحجر + حفظ الأفضل
  T.newGame(); s=T.st(); s.food.x=(s.sn[0].x+1)%18; s.food.y=s.sn[0].y; T.tick();
  s=T.st(); s.rocks.push({x:(s.sn[0].x+1)%18, y:s.sn[0].y});
  T.tick(); out.rockDeath = T.st().over === true;
  out.bestSaved = (JSON.parse(localStorage.getItem('desert_snake_v1')||'{}').best||0) >= 10;
  return out;
}"""

fails = []
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.path.expanduser(
        "~/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome"), args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2,
                    is_mobile=True, has_touch=True)
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(600)

    for g in range(3):
        r = pg.evaluate(AUTOPILOT, 300)
        print(f"autopilot game{g+1}:", r)
        if r["eaten"] < 8: fails.append(f"autopilot{g+1} ate only {r['eaten']}")

    mech = pg.evaluate(MECHANICS)
    print("mechanics:", mech)
    for k, v in mech.items():
        if not v: fails.append(f"mechanics.{k}=False")

    # لعب بشري: زر ابدأ + سحب لأعلى + FPS
    pg.reload(); pg.wait_for_timeout(500)
    pg.tap("#go"); pg.wait_for_timeout(400)
    head0 = pg.evaluate("() => window.__t.st().sn[0]")
    pg.mouse.move(195, 500); pg.mouse.down(); pg.mouse.move(195, 420, steps=8); pg.mouse.up()
    fps = pg.evaluate("""() => new Promise(res => { let n=0; const t0=performance.now();
      (function f(){ n++; if (performance.now()-t0<2000) requestAnimationFrame(f);
        else res(Math.round(n/2)); })(); })""")
    head1 = pg.evaluate("() => window.__t.st().sn[0]")
    st = pg.evaluate("() => { const s=window.__t.st(); return {dir:s.dir, over:s.over}; }")
    print("human:", {"head0": head0, "head1": head1, "fps": fps, **st})
    if st["dir"] != {"x": 0, "y": -1}: fails.append(f"swipe dir={st['dir']}")
    if fps < 20: fails.append(f"fps={fps} (headless env; original=29)")
    pg.screenshot(path=f"{ROOT}/screenshots/sim-play.png")

    # إعادة تحميل: الأفضل محفوظ والقائمة تظهر
    pg.reload(); pg.wait_for_timeout(500)
    menu = pg.evaluate("() => !document.getElementById('menu').classList.contains('hide')")
    print("reload menu visible:", menu)
    if not menu: fails.append("menu not visible after reload")

    print("console_errors:", errs)
    if errs: fails.append(f"console errors: {errs}")
    b.close()
srv.shutdown()
print("RESULT:", "FAIL " + json.dumps(fails, ensure_ascii=False) if fails else "PASS")
sys.exit(1 if fails else 0)
