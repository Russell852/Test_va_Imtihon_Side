# ExamPro: loyiha strukturasi tasnifi

Bu fayl loyihadagi har bir papka va fayl **nima qilishi** va **nima uchun kerakligini** sodda tilda tushuntiradi.

Loyiha 3 ta asosiy qismdan iborat:

| Qism | Vazifasi | Oddiy misol |
|---|---|---|
| **backend/** (API) | Barcha qoidalar, hisob-kitob, ma'lumotlar bazasi bilan ishlash | Oshxona: buyurtmani tayyorlaydi |
| **frontend/** (Web) | Foydalanuvchi ko'radigan sahifalar | Ofitsiant va menyu: mijoz bilan gaplashadi |
| **PostgreSQL** (ma'lumotlar bazasi) | Hamma ma'lumotni saqlaydi | Ombor |

Frontend o'zi hech narsa hisoblamaydi, faqat backenddan so'raydi. Backend esa bazadan o'qiydi va yozadi.

---

## Umumiy ko'rinish

```
exampro/
├── .env.example            sozlamalar namunasi
├── .gitignore              gitga qo'shilmaydigan fayllar ro'yxati
├── docker-compose.yml      ishlab chiqish uchun: faqat ikkita baza
├── docker-compose.prod.yml to'liq ishga tushirish: api va web konteynerlari
├── README.md               ishga tushirish buyruqlari
├── Struktura_tasnif.md     shu fayl
├── docs/                   hujjatlar
├── backend/                server (FastAPI, Python)
└── frontend/               sayt (Next.js, JavaScript)
```

---

## 1. Ildiz (asosiy papka)

| Fayl | Nima qiladi | Nima uchun kerak |
|---|---|---|
| `.env.example` | Sozlamalar namunasi: baza paroli, portlar, API manzili | Har bir dasturchi uni `.env` ga nusxalab, o'z parolini yozadi. Haqiqiy parollar gitga tushmaydi |
| `.env` | (siz yaratasiz) Haqiqiy sozlamalar | Maxfiy, shuning uchun gitga **qo'shilmaydi** |
| `.gitignore` | Gitga yuklanmaydigan narsalar ro'yxati: `.env`, `node_modules`, `.venv`, `CLAUDE.md`, `.claude/` | Maxfiy va avtomatik yaratiladigan fayllar repoga tushmasligi uchun |
| `docker-compose.yml` | Faqat 2 ta bazani ishga tushiradi: `db` va `db_test` | Ishlab chiqishda RAM tejaladi: server (`uvicorn --reload`) va sayt (`npm run dev`) Dockersiz, to'g'ridan-to'g'ri kompyuterda ishlaydi. Kod o'zgarsa, darhol yangilanadi |
| `docker-compose.prod.yml` | `api` va `web` konteynerlarini qo'shadi. Birinchi fayl bilan birga ishlatiladi | Butun loyihani serverdagidek konteynerlarda ishga tushirish uchun (buyruq README da) |
| `README.md` | Loyihani qanday ishga tushirish, test qilish va migratsiya qilish | Yangi dasturchi birinchi bo'lib shuni o'qiydi |
| `CLAUDE.md` | (faqat lokal) Claude uchun loyiha qoidalari | Siz bergan qarorga ko'ra gitga qo'shilmaydi |
| `.claude/skills/` | (faqat lokal) Claude uchun ish tartiblari: endpoint, sahifa, migratsiya, imtihon, judge | Claude har safar bir xil tartibda ishlashi uchun |

### Docker xizmatlari

| Xizmat | Fayl | Nima | Port |
|---|---|---|---|
| `db` | `docker-compose.yml` | Asosiy ma'lumotlar bazasi (PostgreSQL 16). Ma'lumot diskda saqlanadi | 5432 |
| `db_test` | `docker-compose.yml` | Faqat testlar uchun alohida baza. Ma'lumot xotirada turadi va o'chirilganda yo'qoladi | 5433 |
| `api` | `docker-compose.prod.yml` | Backend server. Ishga tushganda avval bazani yangilaydi (migratsiya) | 8000 |
| `web` | `docker-compose.prod.yml` | Frontend sayt | 3000 |
| `judge` | (4-bosqichda qo'shiladi) | C++ kodlarni xavfsiz tekshiruvchi | – |

Ishlab chiqishda `api` va `web` Dockersiz ishlaydi: backend `uvicorn app.main:app --reload`, frontend `npm run dev`.

---

## 2. docs/: hujjatlar

| Fayl | Nima qiladi |
|---|---|
| `architecture.md` | Butun tizim rejasi: jadvallar, API ro'yxati, ruxsatlar, imtihon jarayoni. Asosiy "loyiha xaritasi" |
| `design/Dizayn.png` | Sahifalar qanday ko'rinishi kerakligi (UI namunasi) |
| `error-codes.md` | Server qaytaradigan xato kodlari ro'yxati (`NOT_FOUND`, `FORBIDDEN` ...). Frontend har bir kodni o'zbekcha matnga aylantiradi |

---

## 3. backend/: server (Python, FastAPI)

```
backend/
├── Dockerfile
├── .dockerignore
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── alembic.ini
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── deps.py
│   │   └── errors.py
│   ├── db/              ← baza bilan bog'liq HAMMA kod shu yerda
│   │   ├── engine.py
│   │   ├── session.py
│   │   ├── models/
│   │   └── migrations/
│   │       ├── env.py
│   │       ├── script.py.mako
│   │       └── versions/
│   ├── schemas/
│   ├── services/
│   └── routers/
└── tests/
    ├── conftest.py
    └── test_health.py
```

### Sozlama fayllari

| Fayl | Nima qiladi | Nima uchun kerak |
|---|---|---|
| `requirements.txt` | Server ishlashi uchun kerakli kutubxonalar (aniq versiyalari bilan) | Hamma bir xil versiyani o'rnatadi, "menda ishlaydi, senda yo'q" muammosi bo'lmaydi |
| `requirements-dev.txt` | Yuqoridagilar + test kutubxonalari (`pytest`, `httpx2`) | Testlar faqat dasturchiga kerak, serverga (Docker obraziga) emas |
| `pytest.ini` | Testlar qayerda turishini aytadi (`tests/`) | `pytest -q` deyilganda qayerdan qidirishni biladi |
| `Dockerfile` | Backend uchun Docker obrazini yasash retsepti: Python 3.12, kutubxonalar, xavfsiz (root bo'lmagan) foydalanuvchi | `docker-compose.prod.yml` shu fayl orqali `api` konteynerini quradi |
| `.dockerignore` | Docker obraziga kirmaydigan fayllar (`.venv`, `.env` ...) | Obraz kichik bo'ladi va maxfiy fayllar unga tushmaydi |
| `.venv/` | (avtomatik) Lokal Python muhiti | Gitga qo'shilmaydi |

### app/db/: baza papkasi

Bazaga tegishli hamma narsa bitta papkada: ulanish, sessiya, jadvallar (modellar) va migratsiyalar.

| Fayl / papka | Nima qiladi |
|---|---|
| `db/engine.py` | Bazaga ulanishni (engine) yaratadi. Ulanish bitta joyda sozlanadi |
| `db/session.py` | `get_session` / `SessionDep`: har bir so'rovga baza sessiyasini beradi, endpoint o'zi ulanish ochmaydi |
| `db/models/` | Baza jadvallari (SQLModel klasslari). Hozircha bo'sh. Har bir yangi model `db/models/__init__.py` ga import qilinadi, aks holda Alembic uni ko'rmaydi |
| `db/migrations/` | Alembic migratsiyalari (pastda) |

### app/db/migrations/: bazani o'zgartirish (migratsiyalar)

Baza tuzilishi (jadvallar, ustunlar) faqat migratsiya fayllari orqali o'zgaradi. Har bir o'zgarish alohida, raqamlangan fayl bo'ladi. Shuning uchun har kimning bazasi bir xil holatga keladi va kerak bo'lsa ortga qaytarish mumkin.

| Fayl | Nima qiladi |
|---|---|
| `alembic.ini` (`backend/` da) | Alembic sozlamasi: migratsiyalar `app/db/migrations` da turishini aytadi, fayl nomlari qanday bo'ladi (sana bilan). Shuning uchun `alembic` buyruqlari avvalgidek `backend/` ichidan ishlatiladi |
| `migrations/env.py` | Baza manzilini `config.py` dan oladi va modellarni (jadvallarni) taniydi |
| `migrations/script.py.mako` | Yangi migratsiya fayli uchun shablon |
| `migrations/versions/` | Migratsiya fayllari shu yerda turadi. Hozircha bo'sh, birinchisi `users` jadvali bo'ladi |

### app/: serverning o'zi

Server **qatlamlarga** bo'lingan. Har bir qatlamning bitta vazifasi bor:

```
So'rov  →  routers  →  services  →  models  →  Baza
           (qabul)    (qoidalar)   (jadval)
```

| Fayl / papka | Nima qiladi | Nima uchun kerak |
|---|---|---|
| `main.py` | Ilovani yig'adi: routerlarni ulaydi, CORS (saytga ruxsat) va xato ishlovchilarni qo'shadi | Serverning "kirish eshigi". `uvicorn app.main:app` shu faylni ishga tushiradi |
| `core/config.py` | Sozlamalarni `.env` va muhit o'zgaruvchilaridan o'qiydi | Parol va manzillar kodda yozilmaydi, tashqaridan beriladi |
| `core/deps.py` | Umumiy bog'liqliklar: `SessionDep`, `CurrentUser` (tokendan kim kirganini topadi), `TeacherUser` / `StudentUser` (rolni tekshiradi) | Har bir endpoint o'zi ulanish ochmasligi uchun |
| `core/security.py` | Parolni argon2 bilan xeshlaydi va tekshiradi, JWT token yaratadi va o'qiydi | Parol bazada ochiq holda saqlanmaydi; token bilan har so'rovda kim ekanligi aniqlanadi |
| `core/errors.py` | `AppError` va xato ishlovchilar. Har qanday xato bir xil shaklda qaytadi: `{"detail": "...", "code": "..."}` | Frontend xatoni doim bir xil usulda o'qiydi va o'zbekcha ko'rsatadi |
| `schemas/` | API qabul qiladigan va qaytaradigan ma'lumot shakllari. `auth.py`, `group.py`, `common.py` (`Page`: `{items, total}`) | Bazadagi hamma narsa tashqariga chiqib ketmasligi uchun (masalan, `is_correct` yoki parol xeshi) |
| `services/` | Biznes qoidalari: kim nima qila oladi, ball qanday hisoblanadi. `auth.py` (ro'yxat, kirish), `groups.py` (guruh, taklif kodi, a'zolik) | Asosiy mantiq bitta joyda, oson test qilinadi |
| `routers/` | URL manzillar (endpointlar). `health.py`, `auth.py` (`/auth/register`, `/auth/login`, `/auth/me`), `groups.py` (`/groups`, `/groups/join`, `/groups/{id}`, `/groups/{id}/regenerate-code`) | Faqat so'rovni qabul qilib, servisga uzatadi. O'zida mantiq bo'lmaydi |
| `__init__.py` fayllari | Papkani Python paketiga aylantiradi | Importlar ishlashi uchun |

### tests/: avtomatik testlar

| Fayl | Nima qiladi |
|---|---|
| `conftest.py` | Testlar uchun tayyorgarlik: test bazasiga (`db_test`) ulanadi va jadvallarni yaratadi. Har bir test tugagach, uning o'zgarishlarini bekor qiladi, shuning uchun testlar bir-biriga ta'sir qilmaydi. Asosiy bazani tasodifan ishlatib yuborishdan himoya ham bor |
| `test_health.py` | 2 ta test: server va baza ishlayapti (`200`); noma'lum manzil to'g'ri xato shaklini qaytaradi (`404`) |

---

## 4. frontend/: sayt (Next.js, JavaScript, CSS Modules)

```
frontend/
├── Dockerfile
├── .dockerignore
├── package.json
├── package-lock.json
├── next.config.mjs
├── eslint.config.mjs
├── jsconfig.json
├── public/
└── src/
    ├── app/
    │   ├── layout.jsx
    │   ├── globals.css
    │   ├── favicon.ico
    │   └── (app)/
    │       ├── layout.jsx
    │       ├── layout.module.css
    │       ├── page.jsx
    │       ├── exams/page.jsx
    │       ├── results/page.jsx
    │       └── profile/page.jsx
    ├── components/
    │   ├── TopNav/
    │   ├── ThemeToggle/
    │   └── PagePlaceholder/
    ├── lib/
    │   ├── strings.uz.js
    │   └── theme.js
    ├── services/
    │   └── api.js
    └── styles/
        └── tokens.css
```

### Sozlama fayllari

| Fayl | Nima qiladi | Nima uchun kerak |
|---|---|---|
| `package.json` | Loyiha nomi, buyruqlar (`dev`, `build`, `lint`) va kutubxonalar ro'yxati | `npm install` va `npm run ...` shu faylga qaraydi |
| `package-lock.json` | Har bir kutubxonaning aniq versiyasi | Hammada aynan bir xil versiyalar o'rnatiladi |
| `next.config.mjs` | Next.js sozlamasi. `output: "standalone"` Docker uchun kichik, mustaqil server yasaydi | Docker obrazi yengil bo'ladi |
| `eslint.config.mjs` | Kod sifatini tekshirish qoidalari | `npm run lint` xatolarni oldindan topadi |
| `jsconfig.json` | `@/` qisqartmasi `src/` papkasini bildiradi | `../../../lib` o'rniga `@/lib` deb yoziladi |
| `Dockerfile` | Sayt obrazini 3 bosqichda quradi: kutubxonalar → build → ishga tushirish | `docker-compose.prod.yml` shu orqali `web` konteynerini quradi |
| `.dockerignore` | Obrazga kirmaydigan fayllar | Obraz kichik va toza bo'ladi |
| `public/` | Rasmlar kabi statik fayllar uchun joy. Hozircha bo'sh | Keyin logotip va illyustratsiyalar shu yerga qo'yiladi |
| `node_modules/`, `.next/` | (avtomatik) O'rnatilgan kutubxonalar va build natijasi | Gitga qo'shilmaydi |

### src/app/: sahifalar

Next.js da **papka = URL manzil**. Masalan `exams/page.jsx` fayli `/exams` sahifasini beradi.

| Fayl | Nima qiladi |
|---|---|
| `layout.jsx` | Eng tashqi qobiq (`<html>`, `<body>`). Unda kichik skript bor: u sahifa chizilishidan **oldin** yorug' yoki qorong'i mavzuni o'rnatadi, shuning uchun ekran "miltillamaydi" |
| `globals.css` | Umumiy uslublar (fon, shrift) va `tokens.css` ni ulaydi |
| `favicon.ico` | Brauzer tabidagi kichik belgi |
| `(app)/` | Qavsli papka URL ga qo'shilmaydi. Bu kirgandan keyingi sahifalarning umumiy guruhi |
| `(app)/layout.jsx` | Shu guruhdagi hamma sahifalarga yuqori menyuni (`TopNav`) qo'shadi. Keyin bu yerga kirish tekshiruvi (auth guard) qo'shiladi |
| `(app)/layout.module.css` | Sahifa kontentining kengligi va chetlardagi bo'sh joy |
| `(app)/page.jsx` | `/` → **Bosh sahifa** (hozircha "tez orada") |
| `(app)/exams/page.jsx` | `/exams` → **Imtihonlar** |
| `(app)/results/page.jsx` | `/results` → **Natijalar** |
| `(app)/profile/page.jsx` | `/profile` → **Profil** |

### src/components/: qayta ishlatiladigan bo'laklar

Har bir komponent o'z papkasida turadi va ikki fayldan iborat: `.jsx` (tuzilishi) va `.module.css` (ko'rinishi).

| Komponent | Nima qiladi |
|---|---|
| `TopNav/` | Yuqori menyu: ExamPro logotipi, 4 ta havola (aktiv havola binafsha rangda), mavzu tugmasi |
| `ThemeToggle/` | Mavzu tugmasi. Har bosilganda navbat bilan almashadi: ☀️ yorug' → 🌙 qorong'i → 🖥 tizim mavzusi |
| `PagePlaceholder/` | Hali qurilmagan sahifalar uchun vaqtinchalik "Bu bo'lim tez orada ishga tushadi" kartasi |

### src/lib/: yordamchi fayllar

| Fayl | Nima qiladi | Nima uchun kerak |
|---|---|---|
| `strings.uz.js` | Saytdagi **barcha** o'zbekcha matnlar va xato kodlarining tarjimasi | Matnlar bitta joyda turadi: o'zgartirish oson, hech narsa unutilmaydi |
| `theme.js` | Mavzuni o'qish va saqlash (localStorage dagi `theme` kaliti) hamda tizim mavzusini kuzatish | Mavzu mantig'i bitta joyda |

### src/services/: server bilan aloqa

| Fayl | Nima qiladi |
|---|---|
| `api.js` | Backendga so'rov yuboradigan **yagona** joy. Tokenni (JWT) avtomatik qo'shadi, xato kodini o'zbekcha matnga aylantiradi, internet bo'lmasa `NETWORK_ERROR` qaytaradi. Komponentlar `fetch` ni to'g'ridan-to'g'ri chaqirmaydi |

### src/styles/: dizayn tokenlari

| Fayl | Nima qiladi |
|---|---|
| `tokens.css` | Barcha ranglar, radiuslar, soyalar va oraliqlar. Yorug' mavzu `:root` da, qorong'i mavzu `[data-theme="dark"]` da. Komponentlarda rang to'g'ridan-to'g'ri yozilmaydi, faqat `var(--color-primary)` kabi tokenlar ishlatiladi. Shuning uchun qorong'i mavzu hamma joyda o'zi ishlaydi |

---

## 5. Keyin qo'shiladigan joylar (MVP bosqichlari bo'yicha)

| Bosqich | Backend | Frontend |
|---|---|---|
| **1. Auth + guruhlar** ✅ bajarildi | `db/models/user.py`, `db/models/group.py`, `core/security.py` (parol va token), `routers/auth.py`, `routers/groups.py` | `(auth)/login`, `(auth)/register`, `Guruhlar` sahifasi, `Button`, `Card`, `FormField` komponentlari, `lib/format.js` (Toshkent vaqti) |
| **2. Testlar** ✅ (A savollar banki, B testlar, C testni ishlash) | `db/models/question.py`, `test.py`, `attempt.py`; `services/questions.py`, `tests.py`, `attempts.py` (boshlash/davom ettirish, avtosaqlash, muddat, baholash); `routers/questions.py`, `tests.py`, `attempts.py` | `questions/`, `tests/` (ro'yxat, yangi, `[id]/edit`, `[id]/take`, `[id]/results`), `attempts/[id]` (natija); `QuestionForm`, `Badge`, `ProgressBar`, `Timer`, `QuestionNav`; `lib/useAutosave.js` |
| **3. Imtihonlar** | `exams`, `attempts`, `proctor_events` | `exams/[id]/take` (taymerli imtihon sahifasi) |
| **4. C++ masalalar** | `problems`, `submissions` | `problems/` sahifalari |
| **5. Natijalar** | dashboard endpointlari | Recharts grafiklari |
| | `judge/` papkasi: C++ kodni izolyatsiya qilingan Docker konteynerida tekshiradigan alohida xizmat | |
