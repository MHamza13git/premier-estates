# Premier Estates

A modern real estate listing website built with **Python + Django**, plain **HTML/CSS** and **vanilla JavaScript**. Visitors can search and filter properties, browse photo galleries, contact agents by phone or WhatsApp, and send inquiries without a page reload. Admins manage everything from the Django admin.

**Live demo:** https://premier-estates-five.vercel.app/

> All data in this project is fake and for demonstration only. Built with AI-assisted development (Claude Code).

---

## Features

**Public site**
- Home page with hero search (city, property type, sale/rent, max price), featured properties, "Browse by City", "Why Choose Us", agents and a CTA banner
- Listings page with filters (keyword, city, type, sale/rent, min/max price, beds, baths, min area), sorting (newest, price low→high, high→low) and pagination (9 per page)
- Filters live in the URL, so every search is shareable and keeps its values
- Result count and a friendly "no results" state
- Property detail page with image gallery, thumbnails and keyboard/swipe-friendly lightbox
- Key facts grid, full description, agent card with Call and WhatsApp buttons
- Inquiry form sent with `fetch()` (AJAX): inline validation errors and success message, no reload
- "Similar properties" (same city or type)
- About and Contact pages with a map embed (placeholder location)
- Mobile-first responsive design, navy + gold theme, smooth hover effects, lazy-loaded images
- Custom 404 page

**SEO**
- Per-page `<title>`, meta description and canonical URL
- Open Graph and Twitter card tags (property cover image as `og:image`)
- `sitemap.xml` and `robots.txt`

**Admin**
- All models registered with `list_display`, search and filters
- Property images as an inline inside Property, with thumbnails
- "Mark as read / unread" actions for inquiries
- Single-row Site Settings (name, email, phone, WhatsApp, address)

**Security**
- All secrets and environment-specific settings come from environment variables
- CSRF protection, server-side validation, honeypot anti-spam field
- Basic per-IP rate limiting for inquiry forms
- Row Level Security enabled automatically on all Supabase/PostgreSQL tables
- Secure cookies, HSTS and SSL redirect options when `DEBUG=False`

## Screenshots

| Home | Listings |
|------|----------|
| ![Home page](screenshots/home.png) | ![Listings page with filters](screenshots/listings.png) |

| Property detail | Mobile |
|-----------------|--------|
| ![Property detail with gallery](screenshots/detail.png) | ![Mobile view](screenshots/mobile.png) |

<details>
<summary>Full home page</summary>

![Full home page](screenshots/home-full.png)

</details>

## Tech stack

| Layer     | Technology |
|-----------|------------|
| Backend   | Python 3.12, Django 5.2 |
| Database  | SQLite (development), PostgreSQL-ready via `DATABASE_URL` |
| ORM       | Django ORM and migrations |
| Frontend  | Django templates (HTML), custom CSS (no Bootstrap/Tailwind), vanilla JavaScript |
| Images    | Pillow (uploads + generated placeholder images) |
| Config    | django-environ (`.env` file) |

## Local setup

**1. Clone the repository**
```bash
git clone https://github.com/<your-username>/premier-estates.git
cd premier-estates
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

**3. Install requirements**
```bash
pip install -r requirements.txt
```

**4. Copy the example environment file**
```bash
# Windows (PowerShell)
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

**5. Generate a secret key** and paste it after `SECRET_KEY=` in `.env`
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

**6. Run migrations**
```bash
python manage.py migrate
```

**7. Load fake demo data** (18 properties, 5 cities, 3 agents, generated images)
```bash
python manage.py seed_data
# start over with fresh demo data:
python manage.py seed_data --flush
```

**8. Create an admin user**
```bash
python manage.py createsuperuser
```

**9. Start the development server**
```bash
python manage.py runserver
```
Open http://127.0.0.1:8000 and the admin at http://127.0.0.1:8000/admin/.

**Run the tests**
```bash
python manage.py test listings
```

## Project structure

```
premier-estates/
├── config/                  # Project settings, URLs, WSGI/ASGI
│   ├── settings.py          # Reads everything sensitive from env
│   └── urls.py              # Admin, sitemap.xml, robots.txt, app URLs
├── listings/                # Main app
│   ├── management/commands/seed_data.py   # Fake demo data + images
│   ├── migrations/
│   ├── templatetags/listing_tags.py       # money filter, pagination URLs
│   ├── admin.py             # Admin config, inlines, actions
│   ├── context_processors.py# Site settings in every template
│   ├── forms.py             # Filter form + inquiry form (honeypot)
│   ├── models.py            # Property, PropertyImage, Agent, Inquiry, SiteSettings
│   ├── sitemaps.py
│   ├── storage.py           # Supabase Storage backend (images on Vercel)
│   ├── tests.py
│   ├── urls.py
│   └── views.py             # Pages, AJAX inquiry, rate limiting, robots.txt
├── templates/
│   ├── base.html            # Layout, SEO + Open Graph tags
│   ├── 404.html / 500.html
│   ├── includes/            # Cards, inquiry form, icons
│   └── listings/            # home, property_list, property_detail, about, contact
├── static/
│   ├── css/style.css
│   ├── js/main.js           # Nav, filters, gallery/lightbox, AJAX forms
│   └── img/favicon.svg
├── media/                   # User uploads (git-ignored, kept with .gitkeep)
├── screenshots/             # README images
├── vercel.json              # Vercel deployment config
├── .env.example
├── .gitignore
├── LICENSE
├── manage.py
├── README.md
└── requirements.txt
```

## Environment variables

Set these in `.env` (copied from `.env.example`). Never commit `.env`.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | **Yes** | — | Django secret key. Generate with the command above. |
| `DEBUG` | No | `False` | `True` only for local development. |
| `ALLOWED_HOSTS` | Yes in production | empty | Comma-separated host names, e.g. `localhost,127.0.0.1`. |
| `CSRF_TRUSTED_ORIGINS` | Production | empty | Comma-separated origins, e.g. `https://your-domain.example`. |
| `DATABASE_URL` | No | SQLite `db.sqlite3` | e.g. `postgres://USER:PASSWORD@HOST:5432/DBNAME`. |
| `EMAIL_BACKEND` | No | console backend | Use `django.core.mail.backends.smtp.EmailBackend` for real email. |
| `EMAIL_HOST` | No | empty | SMTP server host. |
| `EMAIL_PORT` | No | `587` | SMTP port. |
| `EMAIL_HOST_USER` | No | empty | SMTP username. |
| `EMAIL_HOST_PASSWORD` | No | empty | SMTP password. |
| `EMAIL_USE_TLS` | No | `True` | Use TLS for SMTP. |
| `DEFAULT_FROM_EMAIL` | No | `webmaster@localhost` | Sender address for outgoing mail. |
| `INQUIRY_NOTIFY_EMAIL` | No | empty | If set, each new inquiry is emailed here. |
| `INQUIRY_RATE_LIMIT` | No | `5` | Max inquiries per IP per window. |
| `INQUIRY_RATE_WINDOW` | No | `3600` | Rate-limit window in seconds. |
| `SECURE_SSL_REDIRECT` | No | `False` | Redirect HTTP to HTTPS (production). |
| `SECURE_HSTS_SECONDS` | No | `0` | HSTS max-age (production). |
| `CACHE_URL` | No | local memory | Shared cache for rate limiting, e.g. `dbcache://django_cache` (run `createcachetable`). |
| `SUPABASE_URL` | On Vercel | empty | Supabase project URL. When set, images are stored in Supabase Storage. |
| `SUPABASE_SERVICE_KEY` | On Vercel | empty | Supabase `service_role` key. **Secret** — server-side only. |
| `SUPABASE_BUCKET` | No | `media` | Public Storage bucket for images (created by `seed_data`). |
| `CLIENT_IP_HEADER` | No | `HTTP_X_REAL_IP` on Vercel | Trusted header with the visitor IP (rate limiting). |
| `ENV_FILE` | No | `.env` | Which env file to read, e.g. `ENV_FILE=.env.vercel`. |
| `TIME_ZONE` | No | `UTC` | Site time zone. |
| `LOG_LEVEL` | No | `WARNING` | Root logging level. |

PostgreSQL: install the bundled driver (`psycopg` is already in `requirements.txt`), create a database and set `DATABASE_URL`, then run `python manage.py migrate`.

## Deploy to Vercel + Supabase

Vercel runs Django as a serverless function (read-only disk), so the database and images live in Supabase.

1. **Supabase:** create a project. Copy the *Transaction pooler* connection string (port `6543`) from **Connect**, the project URL, and the `service_role` key from **Project Settings → API Keys**.
2. **Prepare the database from your computer.** Create a git-ignored file `.env.vercel`:
   ```
   SECRET_KEY=<generate one>
   DATABASE_URL=postgresql://postgres.<ref>:<password>@<region>.pooler.supabase.com:6543/postgres
   SUPABASE_URL=https://<ref>.supabase.co
   SUPABASE_SERVICE_KEY=<service_role key>
   ```
   Then run:
   ```bash
   # PowerShell: $env:ENV_FILE=".env.vercel"   |   bash: export ENV_FILE=.env.vercel
   python manage.py migrate
   python manage.py createcachetable
   python manage.py seed_data --flush
   python manage.py createsuperuser
   ```
3. **Vercel:** import the GitHub repo (framework preset: *Other*) and add these environment variables:
   `SECRET_KEY`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `DEBUG=False`,
   `ALLOWED_HOSTS=.vercel.app`, `CSRF_TRUSTED_ORIGINS=https://*.vercel.app`, `CACHE_URL=dbcache://django_cache`.
4. Deploy. `vercel.json` routes every request to `config/wsgi.py`; WhiteNoise serves the static files.

**Supabase security:** Supabase exposes tables in the `public` schema through its REST API. After every `migrate`, this project automatically enables Row Level Security on all public tables (no policies = no REST access), so inquiries and admin users cannot be read with the public API key. Django connects as the table owner and is not affected. You can also run it manually: `python manage.py secure_db`.

## Pre-commit safety check

This is a public repository. Before every push, check that no secrets or personal data are included:

```bash
# 1. See what will be committed (.env, db.sqlite3, media/ and venv/ must NOT appear)
git status

# 2. Review the exact staged changes
git diff --staged

# 3. Make sure ignored files are really ignored (should print the file names)
git check-ignore .env db.sqlite3 media/agents

# 4. Search staged files for anything that looks like a secret
git diff --staged | grep -inE "secret_key\s*=\s*['\"][^'\"]+|password\s*=\s*['\"][^'\"]+|api[_-]?key|token|BEGIN (RSA|PRIVATE)"

# 5. Search the whole tracked project for real-looking emails (only @example.com should appear)
git grep -nE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}" -- . ":!*.lock" | grep -v "@example.com"
```

On Windows PowerShell, steps 4–5 can use `Select-String` instead of `grep`, for example:
```powershell
git diff --staged | Select-String -Pattern "secret_key\s*=|password\s*=|api[_-]?key|token"
```

If a secret is ever committed: **rotate it immediately** (generate a new key/password), then remove it from history. Deleting it in a new commit is not enough.

## License

Released under the [MIT License](LICENSE).

---

All data in this project is fake and for demonstration only. Built with AI-assisted development (Claude Code).
