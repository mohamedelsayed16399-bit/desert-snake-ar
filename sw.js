// مسودة service worker محلية — دورة تطوير ثانية في حلقة 2026-11-30_0329 (مشتقة من قائمة ملفات المصدر الحقيقي، لم تُختبر بالتشغيل)
// المشروع: desert-snake-ar | الكاش: desert-snake-ar-v2 | CORE من لقطة المصدر الحقيقي (sources/desert-snake-ar/) فقط
const CACHE = 'desert-snake-ar-v9-d9b7d7a8';
const PREFIX = 'desert-snake-ar-';
function isOwnCache(k) { return k.startsWith(PREFIX) && k !== CACHE; }
const CORE = ['./', './index.html'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter(isOwnCache).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
// الصفحة: الشبكة الأول (أي تحديث يوصل فورًا)، والكاش بديل لما النت يقع
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  e.respondWith(
    fetch(req).then((res) => { const cp = res.clone(); caches.open(CACHE).then((c) => c.put(req, cp).catch(() => {})); return res; })
      .catch(() => caches.match(req).then((m) => m || (req.mode === 'navigate' ? caches.match('./index.html') : new Response('offline', { status: 504, headers: { 'Content-Type': 'text/plain; charset=utf-8' } }))))
  );
});
// offline fallback: عند فشل الشبكة يُقدَّم index.html من الكاش إن وُجد (offline)
