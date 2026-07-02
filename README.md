# Eco-Tracker Agent — Endangered Species Spotter

A hiker uploads a photo → the **Animal Detect API** identifies the species →
the species is checked against the **IUCN Red List CSV** → the agent applies
the conservation logic and either raises a high-priority alert or logs a
normal entry in the **nature journal**.

```
User
  -> Upload Image (HTML form)
  -> Django view
  -> Step 1: Call Animal Detect API -> get species_name
  -> Step 2: Read IUCN Red List CSV (pandas)
  -> Step 3: IF status == "Critically Endangered"
               THEN high-priority alert:
                 "You spotted a rare Amur Leopard! Logging GPS
                  coordinates for local conservationists."
             ELSE
               log sighting as a normal nature-journal entry
```

## Setup

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
```

### Connect your real Animal Detect API key

1. Copy the template: `cp .env.example .env` (Windows: `copy .env.example .env`)
2. Open `.env` in VS Code and replace the placeholder:
   ```
   ANIMAL_DETECT_API_KEY=your_real_key_here
   ```
3. Save the file. `.env` is in `.gitignore` and is never shared or committed.

If `.env` has no key (or the file doesn't exist), the app **automatically
falls back to a mock detector** (3 canned results) so you can still demo it
without internet access or credits.

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/

A superuser already exists for the admin (`/admin/`):
- username: `admin`
- password: `admin1234`

(Change this immediately if you deploy anywhere real.)

## Pages

- `/` — Home: upload a photo
- `/result/<id>/` — Result: species, conservation status, and the
  exact alert/journal message
- `/journal/` — Nature Journal: every sighting you've logged, rare or routine
- `/admin/` — Django admin for the `Sighting` model

## Project layout

```
config/                  Django project settings & urls
detector/
  models.py               Sighting model (one row per upload, incl. alert_message)
  forms.py                ImageUploadForm
  detection_api.py        Step 1 — MOCK "Animal Detect API". See its
                           docstring for why a true no-key photo-ID API
                           doesn't exist for free, and how to swap in
                           SpeciesNet / Animal Detect / Wikipedia later.
  iucn_lookup.py           Step 2 — pandas CSV lookup. HIGH_PRIORITY_STATUSES
                           controls Step 3's threshold (currently just
                           "Critically Endangered", per spec).
  views.py                 Step 3 — the IF/ELSE alert logic + result/journal views
  templates/detector/      home.html, result.html, journal.html, base.html
data/
  iucn_red_list.csv        IUCN Red List excerpt used for lookups
```

## The alert logic (Step 3, exact spec)

```python
# detector/iucn_lookup.py
HIGH_PRIORITY_STATUSES = {"Critically Endangered"}
```

Only **"Critically Endangered"** triggers the high-priority alert — not
"Endangered," "Vulnerable," etc. (e.g. a Tiger, which is "Endangered," logs
as a normal journal entry; an Amur Leopard, "Critically Endangered," triggers
the alert). If you'd rather treat "Endangered" as high-priority too, just add
it to that set:

```python
HIGH_PRIORITY_STATUSES = {"Critically Endangered", "Endangered"}
```

## How Step 1 (Animal Detect API) really works now

`detector/detection_api.py` makes a real `POST` request to
`https://api.animaldetect.com/v1/detect` with your uploaded image, using
the key from `.env`. It then parses the **real** response shape:

```json
{
  "annotations": [
    {
      "score": 0.997,
      "label": "red fox",
      "taxonomy": { "genus": "vulpes", "species": "vulpes" }
    }
  ]
}
```

Two real-world details this handles that a naive integration would miss:

1. **No ready-made `scientific_name` field.** The API gives `genus` +
   `species` separately; we build `"Genus species"` ourselves.
2. **Sometimes there's no species-level ID at all** — if the detector is
   only confident to family/order level (e.g. "canine family" with empty
   `genus`/`species`), there's nothing to look up. The app shows a
   friendly message and lets you try another photo, instead of crashing.
3. **Genus+species vs. subspecies mismatch.** The API returns
   `"Panthera pardus"` (genus + species only), but our IUCN CSV lists the
   Amur Leopard as the subspecies `"Panthera pardus orientalis"`.
   `iucn_lookup.py` first tries an exact match, then falls back to a
   "CSV row starts with this genus+species" match — otherwise a real,
   genuinely Critically Endangered detection would silently report
   "Unknown" status. This was caught and fixed during testing.

If no `.env` key is configured, `detect_animal()` automatically falls back
to 3 canned mock results so the app still runs offline/without credits.

## Notes

- This is intentionally bare-minimum: one app, no auth on the public pages,
  SQLite, no REST API. Good enough to demo the pipeline end-to-end.
- `detect_animal()` currently picks randomly from 3 canned results (Amur
  Leopard / Tiger / White-tailed Deer), so uploading repeatedly cycles
  through the high-priority and normal-journal states.

