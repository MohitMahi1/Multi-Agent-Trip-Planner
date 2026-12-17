# TripMate Frontend – Work Log (Phase 1 to Phase 5)

This file records what was done in each phase of the frontend work. Use it to see the current state when a new session starts.

Frontend folder: `frontend/`
Stack: React + Vite + JavaScript + React Router DOM + plain CSS3 + lucide-react + Axios.

---

## Phase 1 – Project setup

- Created the Vite React app in the `frontend` folder.
- Installed packages: `react-router-dom`, `lucide-react`, `axios`.
- Scripts in `package.json`: `dev`, `build`, `lint` (oxlint), `preview`.
- Started the dev server once to check it runs (`http://localhost:5173/`, HTTP 200), then stopped it.

## Phase 2 – Folder structure and global styles

- Created folders: `src/components`, `src/pages`, `src/services`, `src/hooks`, `src/utils`, `src/styles`.
- Removed the default Vite styles (`App.css`, `index.css`).
- Added `src/styles/global.css`: design tokens, reset, layout primitives, print styles.
  - Colors: warm off-white background `#faf8f4`, ink `#1b1f1d`, deep green accent `#1d5c4f`, surface muted `#f3efe8`, border `#e4dfd6`, danger `#b3261e`.
  - Fonts: Fraunces (headings) and Inter (body), loaded in `index.html`.
- Added `src/styles/components.css`: buttons, form controls, cards, badges, alerts.
- Updated `index.html`: page title "TripMate – AI-Powered Travel Planner", meta description, theme color, font links.
- Updated `src/main.jsx` to load `global.css` and `components.css`.

## Phase 3 – Navbar, Footer, Home, About

- `src/components/Navbar.jsx` + `src/styles/navbar.css`
  - Links to Home, About and the planner section (`/#plan`).
  - Mobile menu closes on any link click. Breakpoint: 840px.
- `src/components/Footer.jsx` + `src/styles/footer.css`
- `src/pages/Home.jsx` + `src/styles/home.css`
  - Hero heading: "Your Next Journey Starts Here."
  - Hero image: `src/assets/hero-travel.jpg` (generated, then resized and compressed to about 146 KB).
  - Highlights list and planner section.
- `src/pages/About.jsx` + `src/styles/about.css`
  - Explains the steps and has a note about plan accuracy.
- `src/App.jsx`: `BrowserRouter` with routes `/` and `/about`, a `ScrollManager` that scrolls to the hash target or to the top.
- Deleted unused Vite starter assets.

## Phase 4 – Travel form with validation

- `src/utils/travelForm.js`
  - `INITIAL_VALUES`, `FIELD_ORDER`, `MAX_TRAVELLERS = 20`, `PREFERENCES_MAX_LENGTH = 500`.
  - `getTodayString()`, `validateTravelForm(values)`, `buildTravelQuery(values)`.
  - Checks: required origin and destination, destination must differ from origin, no past departure date, return date on or after departure, 1 to 20 travellers, preferences under 500 characters.
  - `buildTravelQuery` makes a natural-language request, for example:
    "Plan a trip from Mumbai to Kyoto for 2 travellers, departing on 20 December 2026 and returning on 28 December 2026. Additional preferences: ..."
- `src/components/TravelForm.jsx` + `src/styles/travel-form.css`
  - Fields: starting location, destination, departure date, return date, travellers, preferences (optional).
  - Validates on submit, then checks changed fields live. Focuses the first invalid field on submit.
  - Props: `onSubmit(query, values)` and `isSubmitting`.
- `src/pages/Home.jsx`: renders `TravelForm` in the planner section.

## Phase 5 – Connect to the FastAPI backend

### Backend facts (read from `../app.py` and `../backend.py`, backend not changed)

- `GET /health` returns `{ "status": "ok", "message": "TripMate AI API is running" }`.
- `POST /api/travel` request body:
  ```json
  { "message": "Plan a trip from ...", "thread_id": null }
  ```
  `message` is required. `thread_id` is optional (the backend makes one if it is missing).
- `POST /api/travel` success response (200):
  ```json
  {
    "success": true,
    "thread_id": "user_...",
    "answer": "markdown plan",
    "flight_results": "airport lookup text",
    "hotel_results": "hotel search text",
    "weather_results": "weather text",
    "itinerary": "same markdown plan as answer",
    "llm_calls": 3
  }
  ```
  All result fields are strings. `answer` and `itinerary` hold the same Markdown plan.
- Error responses: `{ "success": false, "error": "..." }` with status 400 (empty message) or 500 (server error).

### Frontend changes

- `frontend/.env`:
  ```
  VITE_API_BASE_URL=http://127.0.0.1:8000
  ```
  Also added `frontend/.env.example`. Added `.env` to `frontend/.gitignore`.
- `src/services/api.js`
  - Axios client with the base URL from `VITE_API_BASE_URL`, JSON `Accept` header, and a 120 second timeout (the backend runs several agents in sequence).
  - `planTrip(message, { threadId, signal })`: sends `POST /api/travel`, cancels on signal, maps the response to:
    `{ threadId, answer, flightResults, hotelResults, weatherResults, itinerary, llmCalls }`.
  - `checkHealth({ signal })`: calls `GET /health` (not used in the UI yet).
  - `ApiError` with `code` and `status`. Codes: `invalid`, `timeout`, `network`, `server`, `http`, `empty`, `unexpected`, `canceled`.
  - Empty or wrong-shape responses throw a clear error. A response with no `answer` and no `itinerary` throws `empty`.
- `src/pages/Home.jsx`
  - `handlePlanSubmit` now calls `planTrip` with the query from the form.
  - Old requests are cancelled when a new one starts or when the page closes.
  - Shows a simple "Planning your trip…" card while the request runs and turns the submit button into a disabled loading state.
  - On error, shows the error message with a "Try again" button that resends the same query.
  - On success, shows the returned plan text (`answer`, or `itinerary` if `answer` is empty) as plain text.
  - These states are basic placeholders. Phase 6 will improve loading and error states. Phase 7 will build the full results page from the real response fields.
- `src/styles/home.css`: removed the old "Request ready" preview styles; added styles for the status, error and answer cards.

### Checks done

- `npm run build`: passed.
- `npm run lint`: 0 warnings, 0 errors.
- `GET http://127.0.0.1:8000/health` with curl: returned 200 and `{"status":"ok",...}` (backend was running).
- `POST /api/travel` with an empty message via curl: returned 400 with `{"success":false,"error":"Message cannot be empty."}`.
- Not checked: a full trip request from the browser, and the UI in a browser (not viewed yet).

---

## Backend change (CORS) – applied in Phase 6

`app.py` had no CORS middleware. The browser blocked requests from `http://localhost:5173` to `http://127.0.0.1:8000`, and the frontend showed "Could not reach the planning service". This was the cause of the error seen while testing.

`app.py` now adds:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
)
```

Checked with curl: preflight `OPTIONS /api/travel` now returns 200 with `access-control-allow-origin: http://localhost:5173`.

## Phase 6 – Loading and error states

- Added `src/components/PlanLoader.jsx`:
  - Shows 5 rotating progress messages (one every 4.5 s), a spinner and a progress bar.
  - Text says the progress is an estimate only. It is frontend progress, not live backend status.
  - `Home.jsx` mounts it with `key={planState.query}` so each request starts at step 1.
- `src/services/api.js`:
  - When `POST /api/travel` gets no response, `planTrip` now calls `GET /health` to check if the backend is up.
  - If `/health` fails, it throws `ApiError` with code `offline`. If `/health` answers, it keeps code `network`.
- `src/pages/Home.jsx`:
  - Renders `PlanLoader` while loading.
  - Error card now shows a title, the error message and a next-step hint per error code: `offline`, `network`, `timeout`, `invalid`, `empty`, `unexpected`, `server`, `http`.
  - "Try again" button is shown for retryable errors; `invalid` asks the user to edit the form instead.
- `src/styles/home.css`: added loader, progress bar and error hint styles.

### Checks done

- `npm run lint`: 0 warnings, 0 errors.
- `npm run build`: passed.
- CORS preflight and `GET /health` with `Origin: http://localhost:5173` with curl: both return the allow-origin header.
- Not checked: the new loading and error UI in a browser, and a full trip request from the browser (not viewed yet).

---

## How to run

1. Start the backend from the project root: `python app.py` (serves `http://127.0.0.1:8000`).
2. Start the frontend from `frontend/`: `npm run dev` (serves `http://localhost:5173`).
3. Open `http://localhost:5173`, fill the form and submit.

## Phase 7 – Results view from the real response

- Added `src/utils/planSections.js`:
  - `splitSections(markdown)` splits the plan text on `#` and `##` headings. `###` sub-headings stay inside the section body.
  - `findSection(sections, names)` finds the first section whose title contains one of the given words (case-insensitive).
- Added `src/components/MarkdownBlock.jsx`:
  - Small Markdown renderer for the plan text. Supports `###` headings, paragraphs, bullet and numbered lists, pipe tables, `**bold**`, `*italic*` and `` `code` ``.
  - It builds React elements, so no raw HTML is injected.
- Added `src/components/PlanResults.jsx` + `src/styles/plan-results.css`:
  - Header card with the trip request text.
  - Six sections: Trip Overview, Flight Information, Hotel Recommendations, Weather Information, Suggested Itinerary, AI Travel Summary.
  - Each section uses the matching part of `answer` (fallback `itinerary`), and shows a short note when that part is missing.
  - Flight, hotel and weather sections also show the raw service fields (`flight_results`, `hotel_results`, `weather_results`) in a collapsible "raw data" block.
  - AI Travel Summary shows the Budget and Tips parts, plus a collapsible full AI answer.
- `src/pages/Home.jsx`:
  - Success state now renders `PlanResults` instead of the plain placeholder card.
  - Scrolls the results into view when the plan arrives.
  - Old placeholder styles for the answer card removed from `src/styles/home.css`.

### Checks done

- `npm run lint`: 0 warnings, 0 errors.
- `npm run build`: passed.
- `splitSections` and `findSection` checked with a sample Markdown plan in Node: all 7 headings split correctly.
- Not checked: the results view in a browser and with a real backend response (not viewed yet).

## Phase 8 – Responsive polish and print view

- `src/components/PlanResults.jsx`: added a "Print or save PDF" button in the plan header (`window.print()`), hidden in print with `no-print`.
- `src/styles/plan-results.css`:
  - Small-screen tweaks (640px and 400px): tighter gaps, smaller heading, smaller Markdown text and table padding, print button goes full width.
  - Print rules: no card shadows or tinted backgrounds, no section icons, smaller text, table header repeats on each page, rows and list items do not split across pages, raw data blocks and empty notes hidden.
  - `@page` margin of 14mm.
- `src/styles/home.css`:
  - Print rules: on the home page, only the travel plan prints. Hero, highlights, form, planner intro, loader and error card are hidden.
  - Small-screen tweaks for the home page padding.

## Phase 9 – Integration test

- Added `tools/integration_test.mjs`: drives a real headless Chrome through the Chrome DevTools Protocol against the running Vite dev server and FastAPI backend.
  - Checks: page load, empty-form validation, loading card, results view with all six sections, raw data blocks, Markdown rendering, print button, print view, mobile layout at 360px, a network error state with retry, and retry recovery.
  - Run: start the backend and frontend, then `node tools/integration_test.mjs`.
- Bug found and fixed during the test: `MarkdownBlock.jsx` could loop forever on a line that starts with `|` but is not a table. The page froze when the plan arrived. The paragraph parser now always moves forward.

### Checks done

- `node tools/integration_test.mjs`: 14/14 checks passed against the real backend and real frontend.
- `npm run lint`: 0 warnings, 0 errors.
- `npm run build`: passed.
- Real backend request from the test: `POST /api/travel` returned HTTP 200 in about 4 seconds with a Markdown plan containing all expected sections.

## Next steps

- All planned phases (1 to 9) are done.
