# MemoNoor 🕌✨

**Memorise sacred texts through play — in English, Arabic, Persian & Urdu.**

MemoNoor is a free, offline-friendly collection of 16 memorization games built for kids and families. It started with the Quran, but the underlying engine is a generic multi-book memorization platform — any book (chapters, verses, vocabulary) can be added through a simple JSON index, no code changes required.

No sign-up, no server, no ads. Everything runs entirely in the browser and all progress is saved on your own device.

---

## 🎮 Play it

Open `index.html` in any modern browser, or visit the live site once GitHub Pages is enabled for this repo:

```
https://mahashemi.github.io/memorizer/
```

It also installs as a Progressive Web App (PWA) — "Add to Home Screen" on mobile for an offline, app-like experience.

---

## 🌍 Languages

Fully translated UI, RTL-aware layout, and a language switcher available everywhere:

| Language | Direction |
|---|---|
| 🇬🇧 English | LTR |
| 🇸🇦 العربية (Arabic) | RTL |
| 🇮🇷 فارسی (Persian) | RTL |
| 🇵🇰 اردو (Urdu) | RTL |

---

## 🧩 The 16 Games

| Game | What you do |
|---|---|
| **Quran Aya Flashcards** | Memorise every ayah with audio, translations & range repeat |
| **Words Flashcard Memorizer** | 2,798 common Quranic words with EN/UR/FA translations |
| **Quran Page Memory Match** | Drag & drop first/last words — all 604 Quran pages, jump to any Juz |
| **Page Word Challenge** | Fill missing words across a Quran page — 604 pages, 10 levels each |
| **Aya Word Challenge** | Fill missing Arabic words in any verse — 6,236 ayahs, 10 difficulty levels |
| **Star Word Defender** | Space-shooter — type Quranic words to destroy incoming stars |
| **Quran Word Maker** | Tap letter tiles to form Quranic words — 100 levels, 1,000+ words |
| **Bubble Pop Arabic Letters** | Pop colourful bubbles to learn all 28 Arabic letters |
| **Find the Letter** | See the letter name, find the matching Arabic letter fast |
| **Quran Memory Pairs** | Flip & match Arabic words with their meanings — 80+ words |
| **Quran Word Builder** | Arrange letter tiles in order to spell a Quranic word — 20 levels |
| **Sequential Memory** | Simon-Says style — watch the coloured pads, then repeat the pattern |
| **Listen & Find** | Hear a Quranic word, then tap the matching card |
| **Ahlul Bayt Flashcards** | Learn all 14 Masoumeen — flashcards, quiz & order game |
| **Pattern & Color Memory** | 2 games in 1: canvas pattern memory + Simon-Says colour sequence |

All games are designed mobile-first with big touch targets, drag-and-drop (with full touch support), and colourful, child-friendly visuals.

---

## ⭐ Platform features

- **Multi-profile** — every learner on a shared device gets their own profile, password-optional
- **Levels** — 9 ranks from 🌱 Seedling to 🏆 Legend, driven by total points
- **Trophy Case** — 14 unlockable achievements
- **Sticker Collection** — a collectible sticker for every game you've played
- **Printable Certificate of Achievement**
- **Family Leaderboard** — compare progress across everyone using the device
- **Daily Challenge** + **Recently Played**
- **Global Leaderboard** with per-category filters
- **🦉 Mascot companion** with rotating tips and encouragement
- **Built-in tutorial** for first-time users
- **Sound effects** (togglable) and a "Surprise Me!" random-game button
- **Installable PWA** with offline support via a service worker

---

## 📚 Adding a new book

The flashcard/memorizer engine reads from `data/books/index.json`:

```json
{
  "id": "your_book_id",
  "name": "Display Name",
  "type": "chapters",          // or "vocabulary"
  "file": "your_book.json",
  "audio": "your_book_audio_folder",  // or null
  "audioExt": { "arabic": "mp3", "urdu": "wav", "persian": "wav" },
  "icon": "📚",
  "description": "Short description"
}
```

Drop a matching JSON file in `data/books/`, and it appears in the book selector automatically — no code changes needed. If no audio is provided (or a file is missing), the app gracefully falls back to the browser's built-in text-to-speech.

---

## 🛠️ Tech stack

- **Zero build step** — plain HTML, CSS, and vanilla JavaScript
- **Zero backend** — all state lives in `localStorage` on the learner's device
- **PWA** — `manifest.json` + `sw.js` service worker for offline play
- No frameworks, no dependencies, no tracking

This means the entire site can be served from any static host (GitHub Pages, Netlify, a simple `python -m http.server`, or just opening the file directly).

---

## 📁 Project structure

```
memorizer/
├── index.html              # Portal — login, profiles, game library
├── manifest.json           # PWA manifest
├── sw.js                   # Service worker (offline cache)
├── apps/                   # The 16 standalone games
├── data/
│   └── books/              # Book data (JSON) — Quran, Ahlul Bayt, vocab, etc.
├── icons/                  # App icon
└── translator_*.py         # Tooling used to prepare/translate book JSON data
```

> Note: a large pre-recorded recitation audio corpus (~10GB) used optionally by the flashcard game is **not** included in this repo — it's far too large for Git/GitHub Pages, and the app already falls back to text-to-speech without it.

---

## 🤝 Contributing

Issues and pull requests are welcome — new books, new languages, new games, or bug fixes.

## 📄 License

MIT — see [LICENSE](LICENSE).

---

Built with ❤️ for the Ummah, and for any family who wants to make memorisation a little more fun.
