// 本体ファイルをキャッシュしてオフラインでも動かす。
// 本体はネットワーク優先（常に最新）、大きい vendor/ はキャッシュ優先（毎回取り直さない）。
// vendor/ を差し替えたときは CACHE の番号を上げる。
const CACHE = "score-maker-v1";
const SHELL = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./css/style.css",
  "./src/main.js",
  "./src/loaders.js",
  "./src/midi.js",
  "./src/vocal.js",
  "./src/model.js",
  "./src/score.js",
  "./src/engrave-worker.js",
  "./vendor/verovio-toolkit-wasm.js",
  "./icons/icon.svg",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("score-maker-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// 本体はブラウザのHTTPキャッシュも使わず、必ずサーバーに更新を確かめる（直したのに古い版が動くのを防ぐ）
async function fromNetwork(request, revalidate = false) {
  const response = await fetch(request, revalidate ? { cache: "no-cache" } : {});
  if (response.ok) (await caches.open(CACHE)).put(request, response.clone());
  return response;
}

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== location.origin) return;
  event.respondWith(
    url.pathname.includes("/vendor/")
      ? caches.match(event.request).then((hit) => hit ?? fromNetwork(event.request))
      : fromNetwork(event.request, true).catch(() => caches.match(event.request))
  );
});
