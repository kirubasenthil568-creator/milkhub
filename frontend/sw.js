// Milk Hub ERP — Safe Static App-Shell Service Worker
// IMPORTANT: Never caches API responses, auth endpoints, or farmer/financial records.
const CACHE_NAME = 'milkhub-shell-v1';
const STATIC_ASSETS = [
  './theme.css',
  './style.css',
  './manifest.json',
  './assets/icons/icon-192.png',
  './assets/icons/icon-512.png',
  './assets/icons/apple-touch-icon.png',
  './assets/icons/favicon-64.png',
  './assets/auth_dairy_hero.jpg'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(STATIC_ASSETS).catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function isSafeStaticRequest(request) {
  if (request.method !== 'GET') return false;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return false;
  // Never cache HTML pages, API calls, or dynamic data routes
  const p = url.pathname.toLowerCase();
  const forbidden = [
    '/api/', '/login', '/logout', '/user_login', '/author_login', '/author_signup',
    '/get_', '/add_', '/update_', '/delete_', '/weekly_report', '/record_',
    '/execute_', '/export', '/pdf', '/receipt', '/verify/', '.html'
  ];
  if (forbidden.some((seg) => p.includes(seg))) return false;
  return (
    p.endsWith('.css') ||
    p.endsWith('.png') ||
    p.endsWith('.jpg') ||
    p.endsWith('.jpeg') ||
    p.endsWith('.webp') ||
    p.endsWith('.svg') ||
    p.endsWith('.ico') ||
    p.endsWith('manifest.json')
  );
}

self.addEventListener('fetch', (event) => {
  if (!isSafeStaticRequest(event.request)) {
    return; // Network only for all API, auth, HTML, and financial requests
  }
  event.respondWith(
    caches.match(event.request).then((cached) => {
      const networkFetch = fetch(event.request)
        .then((resp) => {
          if (resp && resp.status === 200 && resp.type === 'basic') {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((c) => c.put(event.request, copy));
          }
          return resp;
        })
        .catch(() => cached);
      return cached || networkFetch;
    })
  );
});
