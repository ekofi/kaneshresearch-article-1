# Pre-registration: The AI Product Graveyard

**Kanesh Research** · kaneshresearch.com
**Registered:** before any outcome data (website checks) was collected. The timestamp is the date of the Git commit that adds this file to the public repository, together with `data/sample/` (the sample lists).

## 1. Question

Of the AI products launched publicly in 2024, how many no longer exist as of December 2026 – January 2027? Is that share different from non-AI products launched on the same days?

## 2. Status of the data at registration

- **Sample lists:** collected (see `data/sample/`, commit hash of this file).
- **Outcome data:** none collected. No website in the sample has been checked.
- **Pilot:** the collector was tested only on hosts outside the sample. No sampled host was checked before this registration.

## 3. Sampling frames

We use only public data that needs no API key, account or permission.

1. **Primary: Hacker News "Show HN" posts, 1 Jan – 31 Dec 2024.**
   - Pulled from the public Hacker News Algolia API, one request per day of 2024.
   - **AI group:** a post whose title or text matches the AI term list in §5.
   - **Control group:** for each launch day, non-AI Show HN posts drawn at random (seed 2024), up to the number of AI posts that day.
2. **Validation set: all Y Combinator companies in the Winter, Summer and Fall 2024 batches** (yc-oss open dataset, mirrored from YC's public directory). YC's own status label (Active / Inactive / Acquired) is compared with our website-based classification. YC labels can lag, so they are treated as a second observer, not as ground truth.
3. **Comparison: RightAIChoice "Product Hunt Graveyard"** (CC BY 4.0, 2,291 products). Used only for comparison and credited; not pooled with our sample.

**Unit:** one website host per product. Posts linking to the same host are merged; the earliest 2024 post is kept.

**Excluded from the primary analysis, reported separately:** posts with no URL, and products hosted on large platforms where the host says nothing about the product's life (github.com, gitlab.com, apps.apple.com, play.google.com, chromewebstore/chrome.google.com, npmjs.com, pypi.org, huggingface.co, youtube.com, x.com/twitter.com, medium.com, substack.com, news.ycombinator.com, docs.google.com, notion.site and similar). Products on their own subdomain of a hosting platform (for example `name.vercel.app`) are kept and checked at that subdomain.

## 4. Outcome definitions

Applied in this order; the first match wins.

1. **INDETERMINATE.** Bot wall or challenge page, timeout, geo-block, or the two required observations disagree. Removed from the denominator; its share is shown in every table.
2. **DEAD.** Seen in **two observations at least 7 days apart** (and, where available, from two networks): (a) no DNS record; (b) connection refused or reset; (c) invalid or expired TLS with no working plain-HTTP site; (d) 404, 410 or 5xx at the root; (e) parked or for-sale page; (f) an explicit shutdown notice; (g) the host now serves content unrelated to the 2024 product.
3. **ABSORBED / ACQUIRED.** The host redirects to another company's domain, or the page announces the team "joined" or "was acquired by" another company. Labelled *Acquired (confirmed)* only with a public confirmation (press release, acquirer's post, YC "Acquired"); otherwise *Absorbed (unconfirmed)*. A rebrand to the same company's new domain counts as alive.
4. **PIVOT.** Same owner and host (or confirmed rebrand), but the main product now serves a clearly different user or problem than the 2024 post described.
5. **ZOMBIE.** The page still presents the product, but there is no sign of activity in the last 12 months (changelog, blog, release notes, commits, store update, dated content).
6. **ALIVE-ACTIVE.** The page presents the 2024 product and shows at least one sign of activity in the last 12 months.

**Headline metrics (fixed now):**
- **Primary: "gone"** = DEAD ÷ (all − INDETERMINATE).
- **Secondary: "no longer an independent product"** = (DEAD + ABSORBED/ACQUIRED + PIVOT) ÷ (all − INDETERMINATE).
- ZOMBIE is reported separately and is never added to the headline.

## 5. Definition of "AI"

A Show HN post is AI if its title or text matches, case-insensitively, any of:
`AI` (as a word), `A.I.`, `artificial intelligence`, `machine learning`, `ML model`, `LLM`, `GPT`, `ChatGPT`, `OpenAI`, `Claude`, `Anthropic`, `Gemini`, `Llama`, `Mistral`, `generative`, `GenAI`, `chatbot`, `AI agent`, `agentic`, `copilot`, `RAG`, `embeddings`, `vector database`, `diffusion`, `Stable Diffusion`, `Midjourney`, `text-to-`, `speech-to-text`, `neural`, `deep learning`, `fine-tune`, `fine-tuning`, `prompt`.

A YC company is AI if any of its tags contains `AI`, `Artificial Intelligence`, `Machine Learning`, `Generative`, `LLM`, `Deep Learning`, `Computer Vision` or `NLP`.

## 6. Hypotheses

- **H1 (descriptive, primary).** We report the "gone" share for the AI group with a Wilson 95% interval. Our expectation before seeing data: **25–40%**. Reason: RightAIChoice found 24.4% among Product Hunt *leaderboard* products; a full cohort including posts that got little attention should be higher.
- **H2 (replication).** The AI and non-AI "gone" shares differ by less than 5 percentage points (equivalence, two one-sided tests).
- **H3.** More attention at launch (log of HN points) is associated with a lower chance of being gone, controlling for launch month and AI status.
- **H4.** Among YC 2024 companies, the website-based "gone" share is higher than YC's own "Inactive" share.
- **H5.** Products launched with a pricing page are less likely to be gone than products with none (pricing page presence taken from the 2024 Wayback snapshot where available; exploratory if coverage is below 50%).

**Exploratory only (not hypotheses):** categories (writing, chat, image, video, agents, developer tools, vertical B2B), open-source repository at launch, reliance on a single named model API, approximate time of death from archive snapshots, comparison with RightAIChoice.

## 7. Analysis

- Shares with Wilson 95% intervals.
- H2: two one-sided tests with a ±5-point margin.
- H3 and H5: one logistic regression (outcome DEAD yes/no) with AI status, log(points + 1), launch month, and pricing page where available; odds ratios with robust 95% intervals.
- H4: difference in shares within the same YC companies (McNemar test).
- Subgroups only where n ≥ 150; Benjamini–Hochberg correction across subgroup tests.
- **Sensitivity checks:** all INDETERMINATE counted as dead; all counted as alive; ZOMBIE counted as dead; single-observation results.

## 8. Validation of the classification

- 400 products, stratified by group and outcome, labelled independently by two people who do not see the automatic label, using the same guide.
- We report human–human and automatic–human agreement (Cohen's κ) and per-class precision and recall.
- If automatic–human κ is below 0.70, the published results use the human-corrected labels.

## 9. What we will not claim

- That anything *causes* a product to die.
- That results describe all AI companies. They describe products launched on Show HN and companies in three YC batches.
- That a dead product means a failed founder. Side projects are often closed on purpose.

## 10. Openness

Code, the sample lists, the raw check results (no personal data: no names, usernames or emails), the labelling guide and any model prompts will be published. Any change from this plan will be listed in a "Deviations" table with the reason.

## 11. Interests

Kanesh Research is a publication of Ekofi Capital LLC. It does not sell website monitoring, closure services or any product that benefits from a particular result.
