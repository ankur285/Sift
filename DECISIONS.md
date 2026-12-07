# Decisions

Key product and technical decisions, and why.

## Product

**Thin MVP over the full feature list.** The original v1 had connectors, a taxonomy editor, account joins and a Slack digest, which is months of solo work. I cut it to the core loop: reviews → units → themes → dashboard → cited Q&A. That loop is where the product value and the interesting problems are. Everything else is in the README roadmap.

**Public Play Store reviews of CRED.** Real, messy, public data, with no customer data to anonymize. Fintech reviews are varied (payments, rewards, support, KYC), which makes for a meaningful taxonomy.

**Split reviews into single-issue units before anything else.** One review often mixes a failed payment with slow support. If you classify the whole review, one issue gets lost or themes get muddied. Splitting first makes counts and themes more accurate.

**"No citation, no answer" is enforced in code, not just the prompt.** Ask drops citation numbers that don't point to a real retrieved excerpt. If nothing valid is left, it shows "not enough evidence" instead of an answer. Trust is the product for a PM tool, and a hallucinated insight is worse than none.

**Ask searches all feedback, ignoring dashboard filters.** This avoids answers that are silently narrowed by a filter the user forgot was on.

## Technical

**Split and tag in one LLM call.** It halves the API calls and the latency. The model sees the full review when it tags each unit, which helps it judge context.

**Haiku for bulk tagging, Opus for theme naming and Ask.** Tagging runs thousands of times and is simple extraction, so it uses the cheap model at low effort. Theme naming is one call that shapes the whole dashboard, and Ask is user-facing, so both get the stronger model.

**Structured outputs with a hand-written JSON schema, validated again with Pydantic.** The schema constrains the model (product areas are an enum), and Pydantic catches anything unexpected before it reaches the data.

**Local embeddings via fastembed instead of an embeddings API.** It's free, needs no second API key, and has no PyTorch dependency, so it deploys easily on Streamlit Community Cloud.

**K-means over HDBSCAN.** It's predictable: you pick the number of themes, and a fixed seed makes reruns reproducible. It's also easy to explain. The trade-off is that every unit is forced into a theme. HDBSCAN's "noise" bucket would be the natural base for v2's new-theme detection.

**Offline pipeline, committed outputs.** Processing runs once on a laptop, and the dashboard reads JSON and NumPy files. The deployed app needs no database, and only Ask calls the API live. That's fine for a demo. A product would need scheduled ingestion and a real store.

**Cache enrichment per review.** API calls cost money and can fail. The cache makes the run resumable and stops failures from forcing a full re-run.

**Drop reviewer names and photos at ingest.** Sift doesn't need them, and not storing personal data is the safest default.

## Known limitations

**A few quotes are not verbatim.** In the full run, 18 of 6,056 quotes didn't match their source review exactly. On a closer look, 6 differed only in case or spacing and are genuine. The other 12 (0.2%) were stitched from fragments or paraphrased (one was a Bengali rendering of an English review). `enrich` now drops any unit whose quote isn't a substring of its review, ignoring case and whitespace, and the check runs over cached units too. I chose dropping over re-extracting: it's 0.2% of units, and re-extracting would mean another paid call per bad quote.

**Cleaning the data without re-clustering.** Re-running `themes` after dropping the 12 units reshuffled every theme: the top theme ("Cashback reduced or not received", 498 units) split into three, and every count changed. A fixed seed makes k-means reproducible on the same data, but not stable when the data changes even by 0.2%. Since the old themes were fine, I kept them and removed only the 12 units and their matching embedding rows. That kept the dashboard, screenshots and story consistent, at no API cost. The lesson for v2: themes need to be stable across runs, so new data should be assigned to existing themes, and only units that fit poorly should propose new ones, instead of re-clustering from scratch.

**The public demo spends my API credits.** Anyone can use Ask on the live app. Rather than add auth, which would add friction for interviewers, there are two layers. Ask is capped at 5 questions per browser session (`SIFT_ASK_SESSION_LIMIT`, 0 turns it off). A question counts when Claude is called, even if the call fails, because a failed call can still be billed. Reruns reuse the stored answer, so changing a filter doesn't re-ask and re-bill the same question. The cap is a speed bump, not security: a new tab or a refresh starts a fresh session. The real backstop is a monthly spend limit on the API key.

**Cached data is keyed on the data files.** The dashboard caches its loaded data, and Streamlit only clears that cache when the loader's code changes. So a deploy that changed only `data/processed/` kept serving the old numbers until a manual reboot. The loader now takes a fingerprint of the data files (modified time + size) as its cache key, so new data shows up on the next page load. It keeps one cached copy at a time, so memory doesn't grow.

**Try your data: live CSV upload on my API key.** Interviewers can upload their own feedback and see it themed in 1-2 minutes, which makes the demo much more convincing than CRED data alone. I considered asking visitors for their own API key: zero cost to me, but most interviewers don't have one, so few would try it. Instead it runs on my key with caps: 200 rows per upload (about $0.20-0.30), one upload per browser session, and 10 uploads a day across all visitors. A bad file is rejected before any API call, so it doesn't use up the upload. The caps live in memory, so a restart resets them; the $50 monthly spend limit on the key is the backstop. If someone burned through it, Ask and uploads would stop for everyone until the month resets. Proper protection would need a database or login, which is too much for a portfolio demo.

**Uploads stay in memory.** Uploaded rows go to Anthropic's API for analysis but are never written to the server's disk: the enrich cache is optional and off for uploads, and results live only in the visitor's browser session. The page warns visitors not to upload real customer data.

**Uploads get fewer themes and generic product areas.** A few hundred units can't support 20 themes, so the count scales to about one theme per 25 units, between 4 and 10. The theme-naming prompt asks for 2-4 parent categories when there are 10 or fewer themes, so each theme doesn't end up in its own category. The fintech product areas (UPI, credit card bill...) are swapped for a generic list that fits most products.

## Web app redesign (December 2026)

**React + FastAPI in one container instead of Streamlit.** Streamlit got the demo live fast, but it looks like every other Streamlit app and can't do the interactions a product dashboard needs (clickable signal cards, a sticky detail panel, citation chips that jump to the source). The new front end is React + Vite + Tailwind; a small FastAPI app serves the data and also serves the built front end, so the whole site is one process in one Docker container. Hugging Face Spaces runs that container for free. The Streamlit app stays live until the new site is verified.

**Same numbers in both apps.** All dashboard shaping lives in `sift/views.py`, used by the API (and earlier by the design fixtures), so the web app and any future client show identical figures.

**Five example apps, not one.** With only CRED, the site read as "a CRED dashboard" instead of "a tool that works on any app's reviews". Adding Paytm and Google Pay (fintech) and Zomato and Swiggy (food delivery) shows the pipeline generalises, and gives natural comparisons between competitors. Food delivery got its own tag vocabulary (delivery time, order accuracy, refunds...), since fintech areas like "credit card bill" don't fit.

**1,500 reviews for each new app.** Cost vs depth: 1,500 reviews still produce 15 solid themes, at roughly $1 per app instead of $2-3, which leaves room in the $50 monthly limit for live Ask and uploads. CRED keeps its original 3,000-review run so its themes and screenshots don't change.

**Short date ranges for busy apps.** These apps get thousands of reviews a day, so the newest 1,500 cover only 10-27 days (CRED's cover 7 months). Trends are therefore daily, and the "rising complaint" signal compares the last half of the range with the first half (e.g. "last 6 days") instead of a fixed 4 weeks, which would have no baseline. Fetching older reviews would widen the window, but "newest first" is what a product team watching live feedback would want.

**One page instead of tabs.** Hero line, then examples (app cards with the selected app's dashboard), then Ask, then upload. I didn't stack five full dashboards: the page would be long and repetitive, and the picker makes comparing apps one click.

**Usage caps by IP in the API.** Without Streamlit sessions, the API counts Ask questions (5 per visitor per day, 60 overall) and uploads (1 per visitor per day, 10 overall) by client IP, in memory. It's easy to get around (new IP, restart), but it stops casual overuse; the monthly spend limit on the key stays the real backstop. Errors from bugs are logged and shown to visitors as a generic message, never as internals.

**Hosting: static site + small API on Render, not one container.** The plan was one Docker container on Hugging Face Spaces, but Docker and Gradio Spaces now need a paid plan. Most of the site doesn't need a server: the five dashboards are fixed data, so they're exported as static JSON and served with the front end (fast, always up). Only Ask and uploads call Claude with my key, so only they need the API, which runs on Render's free web service. The trade-offs: it sleeps after 15 idle minutes (about a minute to wake; the page pings it on load to hide most of that), and it has 512 MB of memory. Loading scikit-learn only for uploads and building dashboard data only on demand brought the API to roughly 370 MB steady and about 440 MB during an upload, and a live upload ran without a restart. The Dockerfile stays for anyone who wants it all in one container.
