# DiDung PA5 Final Presentation Guide & Speaker Notes (English)

**Presentation files:**
- [DiDung-PA5-Presentation-EN.pptx](./DiDung-PA5-Presentation-EN.pptx) — 16-slide 16:9 English deck designed for **direct Canva import** (`Noto Sans`, native shapes/tables/text/PNG only — no PowerPoint Charts or SmartArt).
- [DiDung-PA5-Presentation-EN.pdf](./DiDung-PA5-Presentation-EN.pdf) — offline PDF fallback preserving exact fonts and layout on any projection machine.
- [Group 10 Demo Video · 6 min 59 s](https://youtu.be/aGbkBDe1i1k) — forecast `01:42`, FloodNet V7 `02:22`, thresholds `04:12`, simulated notice `05:28`, error handling `05:46`.

---

## 1. Time Allocation (15 min + up to 10 min Q&A)

Target rehearsal finish: **14:30** (every member speaks ≥ 3 minutes, exceeding the PA5 ≥ 2-minute rule).

| Slides | Speaker | Window | Core Focus |
|---|---|---|---|
| 1–4 | **Tiến** (BA) | 0:00–3:15 (3:15) | Cover, Problem & Users, 3-Step Solution, Scope & NFRs |
| 5–8 | **Đạt** (Design/Demo) | 3:15–7:40 (4:25) | Thủ Đức → Bến Thành journey, Forecast +1…+6 h, Thresholds & Bell, UX Reliability & FloodNet V7 |
| 9–11 | **Hiếu** (PM) | 7:40–10:55 (3:15) | MVVM Architecture, 3 Core ADRs, Plan vs. Actual & Risks |
| 12–16 | **Hào** (QA) | 10:55–15:00 (4:05) | Testing Strategy & CI, 33 Must Results, Defects & Coverage, Retrospective & AI, Release Decision |

---

## 2. Canva Import Tips

1. Drag and drop `DiDung-PA5-Presentation-EN.pptx` onto [canva.com](https://www.canva.com/) (**Create / Upload → Import file**).
2. Because Canva does not always preserve PowerPoint speaker notes on import, copy the slide scripts below directly into Canva's **Notes** panel.
3. Keep `DiDung-PA5-Presentation-EN.pdf` on hand as an offline projection backup in case the classroom computer lacks `Noto Sans`.

---

## 3. Slide-by-Slide Speaker Notes (English)

- **Slide 1 (0:00–0:35 · Tiến):** Good morning/afternoon, Professor. I'm Tiến from Group 10, presenting DiDung — our web application that helps commuters in Ho Chi Minh City decide when to go out. We will start with the real-world problem and product solution, walk through a live user journey, and then examine our architecture and verification evidence.
- **Slide 2 (0:35–1:30 · Tiến):** When deciding whether to leave early or bring a mask in Ho Chi Minh City, commuters juggle several apps. Weather apps lack personal air thresholds; navigation apps focus on traffic; local news reacts after the fact. The biggest gap is transparency: users cannot tell whether a number is modeled, fresh, or relevant to their personal sensitivity.
- **Slide 3 (1:30–2:30 · Tiến):** Before diving into the demo, here is DiDung in three steps: check current air and weather across 168 Ho Chi Minh City areas, inspect 7-day history and the 6-hour PM2.5 forecast anchored to the model issue time, and save areas with spam-free personal alerts. Our core differentiator is honesty about data provenance and limits.
- **Slide 4 (2:30–3:15 · Tiến):** We committed to 12 Must-have use cases and three measurable quality targets — all three passed: P95 latency between 1.20 and 1.92 seconds against a 2-second cap, 5 of 5 new users completing the core task in 48 seconds on average, and strict HTTP 401 isolation between accounts. *Transition:* "Next, Đạt will walk through the product journey."
- **Slide 5 (3:15–4:30 · Đạt):** Hello Professor, I'm Đạt. I'll follow a single commuter journey: heading from Thủ Đức to a meeting in Bến Thành. From the public landing page, the user signs in and lands on `/app`. One compact screen shows US AQI 62 (Moderate), PM2.5 18.4 µg/m³, 15% rain chance, 74% humidity, 3.3 km/h wind, and Open-Meteo · CAMS provenance in the footer.
- **Slide 6 (4:30–5:35 · Đạt):** To answer "is leaving earlier cleaner?", the Overview opens directly on the PM2.5 forecast. Crucially, the +1 to +6 hour window is anchored to the CAMS run issue time rather than our server fetch time, preventing shifted hours whenever a sync job reruns.
- **Slide 7 (5:35–6:40 · Đạt):** Nobody remembers to open an app every day, so users save Bến Nghé and set a US AQI 100 threshold. When an eligible reading reaches 100 or above, the evaluator creates one notice in the header bell per Vietnam calendar day. Marking it read persists, while another user attempting to touch it receives HTTP 401.
- **Slide 8 (6:40–7:40 · Đạt):** Trustworthy UX also depends on handling failures honestly: loading, missing, stale over 3 hours, and error-with-retry are visually distinct. On the right, FloodNet V7 is our experimental extension outside Must-have scope — redesigned as area pins showing the peak uncalibrated estimate within 1 km. *Transition:* "Next, Hiếu will explain the architecture behind it."
- **Slide 9 (7:40–8:45 · Hiếu):** Hello Professor, I'm Hiếu. Behind that experience is a strict MVVM boundary. Pure View components in `src/app` and `src/components` never fetch external sources. Requests flow through Zustand and ViewModel hooks to Next.js API routes in the Model layer, backed by Supabase with RLS. Hourly `pg_cron` jobs act purely as HTTP triggers while all business logic stays testable in TypeScript.
- **Slide 10 (8:45–9:40 · Hiếu):** Three ADRs define our trade-offs: Supabase Cloud with RLS protects personal records at the database layer; trigger-only cron keeps domain logic unit-testable in TypeScript; and switching from OpenAQ to Open-Meteo solved Ho Chi Minh City's lack of live ground sensors, which is why every reading carries an explicit modeled-estimate label.
- **Slide 11 (9:40–10:55 · Hiếu):** On project management, all four roles carried through from PA4 and our `ccc1446` test baseline to merging PRs #24 through #28 green on `main@6b7d006` on 23 December. Data risks R1 and R3 kept our scope grounded in real data. R5 remains monitored: the AI advice gateway returned 401 across 169 Cloud runs, so the card displays a safe empty state, while Open-Meteo sync retries twice on transient failures. *Transition:* "Next, Hào will walk through our verification evidence."
- **Slide 12 (10:55–11:55 · Hào):** Hello Professor, I'm Hào. PA4 defines 33 Must cases across four levels and four release gates. On `main@6b7d006`, GitHub Actions passed 137 of 137 Vitest checks and 36 Chromium smoke tests with 1 skipped; the build job took 2 minutes 41 seconds (2 minutes 49 seconds total). Outside CI, local R7 reruns on `6b7d006` passed 17 PA4 API tests with 1 skipped for missing staging credentials and 13 of 13 PA4 Web tests. Cloud and VoiceOver checks last ran on `4dba6a0`.
- **Slide 13 (11:55–12:50 · Hào):** Aggregated across our verified builds, all 33 Must cases passed with zero failed, blocked, or unexecuted cases. In TC-Q-02 usability testing, all 5 invited users picked an area and read AQI unaided within 60 seconds, averaging 48 seconds. CI on `main@6b7d006` provides supplemental automated confirmation.
- **Slide 14 (12:50–13:45 · Hào):** All eight defects were fixed via pull requests. D4 closed on the live site after PR #26: at 20:58 ICT on 23 December, `/auth` returned 200 and `/app` redirected guests to sign-in with HTTP 307, though the exact deployed SHA and a signed-in session remain unverified. D7 awaits BA confirmation on skipping the entire row when PM2.5 is null. Model-layer V8 coverage on `ccc1446` is 47.09% statements and 43.69% branches.
- **Slide 15 (13:45–14:25 · Hào):** Three key lessons stand out: first, a green test run can still miss what the user sees on initial load, as defect D3 showed under D-07; second, Scrum would have caught drift earlier by shipping vertical slices on preview URLs each sprint; third, AI accelerated reconciliation, but every denominator — such as separating 29 unit checks from API/service tests — had to be verified by hand.
- **Slide 16 (14:25–15:00 · Hào / Hiếu):** All four PA4 exit criteria are satisfied: 33 of 33 Must cases executed, 100% pass rate against the 90% target, zero open Critical or High defects, and BA, QA, and PM sign-off on 23 December. `main@6b7d006` is approved GO, untagged, with D7 pending BA confirmation on null PM2.5 handling. Thank you, Professor — we welcome your questions.

---

## 4. Demo Fallbacks & Top 6 Q&A Answers

- **Network or OAuth outage during live demo:** switch to `DiDung-PA5-Presentation-EN.pdf` (Slides 5–8) or the backup video (`https://youtu.be/aGbkBDe1i1k`).
- **Mapbox tile outage:** continue seamlessly with the accent-insensitive area dropdown (`TC-UI-12`).
- **Hourly alert job not firing during demo:** display a prepared alert and explain the hourly `pg_cron` trigger.
- **6 likely Q&A questions:**
  1. *Why drop OpenAQ?* — Live probing within 25 km of HCMC found only 1 active low-cost sensor (ADR-004); we switched to Open-Meteo CAMS and explicitly label all readings as modeled estimates.
  2. *Why anchor forecasts to `issue_time` instead of `fetched_at`?* — Retried sync jobs can download the same CAMS run later; D-07 always anchors `+1…+6 h` to verified model `issue_time`.
  3. *What happens when AQI equals the threshold (e.g., 100)?* — D-08 uses `>=` on fresh readings (`≤ 3 h`) with at most 1 notice per rule per `Asia/Ho_Chi_Minh` calendar day (`17:00 UTC` boundary).
  4. *Is green CI sufficient to release?* — No. PA4 §2.6 requires 33/33 Must execution, `≥ 90%` pass rate, zero open Critical/High defects, and BA/QA/PM sign-off. Aggregated results reach 33/33 with sign-off on 23 Dec; `main@6b7d006` is untagged; D4 closed on live; D7 awaits BA confirmation on null PM2.5. [CI #51344590089](https://github.com/entidy06/DiDung-Air-quality-assessment-service/actions/runs/51344590089) passed 137/137 Vitest and 36 Chromium smoke (+1 skip); local R7 passed 17 PA4 API (+1 skip) and 13/13 PA4 Web; Cloud & VoiceOver passed on `4dba6a0`.
  5. *Is FloodNet V7 part of the Must-have MVP?* — No; it is an isolated research extension showing the peak uncalibrated estimate within 1 km, and an empty layer never certifies dry roads.
  6. *What would change under Scrum instead of Waterfall?* — Each sprint would ship one vertical slice to a preview URL with a recorded SHA, reviewed immediately by the BA on the first rendered screen.
