const CACHE = 'ilh-v4';
const SHELL = [
  './index.html',
  './apps/ahlulbayt_cards.html',
  './apps/bubble_pop_arabic.html',
  './apps/find_the_letter.html',
  './apps/listen_and_find_quran.html',
  './apps/memory_pairs_quran.html',
  './apps/memory_quran_aya_skip_gram_game.html',
  './apps/memory_quran_game_skip_gram_by_page.html',
  './apps/photo_memory_by_pattern.html',
  './apps/quran_aya_by_aya_flash_card_memorizer.html',
  './apps/quran_ayas_first_last_word_memorizer_game.html',
  './apps/quran_word_maker.html',
  './apps/sequential_memory_quran.html',
  './apps/space_shooter_words_game.html',
  './apps/word_builder_quran.html',
  './apps/words_flash_card_memorizer.html',
  './data/books/al_quran_pages.json',
  './data/books/al_quran_verse_by_verse.json',
  './icons/icon.svg',
  './manifest.json',
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', e => {
  // Only cache same-origin requests (skip Google Fonts etc.)
  if (!e.request.url.startsWith(self.location.origin)) return;
  e.respondWith(
    caches.match(e.request).then(cached => {
      if (cached) {
        // Serve from cache, update in background
        fetch(e.request).then(res => {
          if (res && res.status === 200) {
            caches.open(CACHE).then(c => c.put(e.request, res));
          }
        }).catch(() => {});
        return cached;
      }
      return fetch(e.request).then(res => {
        if (res && res.status === 200 && res.type === 'basic') {
          const clone = res.clone();
          caches.open(CACHE).then(c => c.put(e.request, clone));
        }
        return res;
      }).catch(() => caches.match('./index.html'));
    })
  );
});
