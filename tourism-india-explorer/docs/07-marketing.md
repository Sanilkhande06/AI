# Marketing — India City Explorer

### Positioning statement
For travelers planning a trip within India, India City Explorer is the city-by-city
attraction guide that shows you the must-see sights in under a minute — unlike piecing
together blog posts, ad-heavy travel-aggregator sites, or long Wikipedia articles.

### Brand voice
Clear, warm, editorial — like a well-traveled friend's shortlist, not a travel-agency
brochure. No hype words ("amazing", "must-visit", "bucket-list"); let the places speak.

### Tagline
"Discover India, city by city."

### Landing page hero
- **H1:** Discover India, city by city.
- **H2:** Search a city, see what's actually worth seeing — no ads, no clutter.
- **Benefit bullets:**
  - Curated, not crowdsourced
  - Filter by what you're into
  - Zero sign-up, just browse
- **Primary CTA:** Explore Cities

### Feature blurbs (P0 features → outcomes)
- **Live city search** — "Find your next stop without scrolling a dropdown."
- **Photo + description per attraction** — "Know what it is and why it's worth your time,
  at a glance."
- **Category filter** — "Only want temples, or only nature? Filter and go."
- **20 cities across India** — "From Ladakh's lakes to Kerala's backwaters, one place to
  browse it all."

### FAQ
- **Is this a booking site?** No — it's a discovery guide. It shows you what to see, not
  how to book it.
- **Do I need an account?** No. Everything is open to browse.
- **How is the list of attractions chosen?** Hand-curated, covering well-known, high-value
  sights across multiple regions of India — not an exhaustive or crowdsourced list.
- **Will more cities be added?** Yes — see the in-app Roadmap page for what's planned.

### Social posts
1. "Planning an India trip and tired of 40 open tabs? Search a city, see the top sights,
   done. 🧭"
2. "20 Indian cities, one clean list of what's actually worth seeing in each. No ads, no
   sign-up."
3. "Built a small side project: pick a city in India, get its must-see spots with photos
   and descriptions. Feedback welcome."

### Visual system (applied in `app/marketing.html`)
- **Primary:** indigo `#4f46e5` (matches the app's own `--accent`, for brand continuity
  between the marketing page and the product).
- **Background:** warm off-white `#f7f8fa` (light), matching the app shell.
- **Typography:** Inter (already used by the app), system-ui fallback.
- **Tone:** generous whitespace, photography-forward feature cards, no gradients/shadows
  beyond subtle card elevation — matches the "clear, editorial" brand voice.

`app/marketing.html` is a single self-contained file (Tailwind via CDN, no build step) —
separate from the running app, meant to be opened directly in a browser or hosted as a
static landing page if this project is ever promoted beyond a personal project.
