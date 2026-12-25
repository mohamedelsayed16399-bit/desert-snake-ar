#!/usr/bin/env python3
"""لقطات 390x844 قبل/بعد بمشهد مُجهّز ثابت + جمع أخطاء الكونسول."""
import sys, threading, http.server, functools, os
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = sys.argv[1] if len(sys.argv) > 1 else "after"

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
srv = http.server.HTTPServer(("127.0.0.1", 0), handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

STAGE = """async () => {
  const T = window.__t; T.newGame();
  for (let i = 0; i < 6; i++) { const s = T.st();
    s.rocks.length = 0; s.scorp.length = 0;
    s.food.x = (s.sn[0].x + 1) % 18; s.food.y = s.sn[0].y; T.tick(); }
  { const s0 = T.st(); [s0.food, s0.gold, s0.oasis].forEach(p => { if (p) p.y = 2; }); }
  window.requestAnimationFrame = () => 0;
  T.step(0.9);  // النصوص العائمة تختفي دون لعب حقيقي
  const s = T.st(); s.rocks.length = 0; s.scorp.length = 0;
  s.sn.length = 0;
  [[12,9],[11,9],[10,9],[9,9],[8,9],[7,9],[6,9],[6,10],[6,11],[7,11],[8,11],[9,11],[10,11],[11,11]]
    .forEach(p => s.sn.push({x:p[0], y:p[1]}));
  s.rocks.length = 0; [[3,3],[14,4],[4,14],[15,14]].forEach(p => s.rocks.push({x:p[0], y:p[1]}));
  s.scorp.length = 0; s.scorp.push({x:13,y:13,dx:1,sg:1},{x:2,y:7,dx:0,sg:1});
  if (s.food) { s.food.x = 15; s.food.y = 8; }
  if (s.gold) { s.gold.x = 9; s.gold.y = 4; }
  if (s.oasis) { s.oasis.x = 4; s.oasis.y = 5; }
  T.setDir(1, 0);
  if (T.snap) T.snap();
  window.requestAnimationFrame = () => 0;
  T.draw();
  return {score: s.score, len: s.sn.length, gold: !!s.gold, oasis: !!s.oasis};
}"""

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.path.expanduser(
        "~/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome"),
        args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/index.html")
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{ROOT}/screenshots/{LABEL}-menu.png")
    info = pg.evaluate(STAGE)
    pg.wait_for_timeout(120)
    pg.screenshot(path=f"{ROOT}/screenshots/{LABEL}-game.png")
    print(LABEL, info, "console_errors:", errs)
    b.close()
srv.shutdown()
