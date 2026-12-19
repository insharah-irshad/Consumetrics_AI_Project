# Consumetrics Decision Log

This file records important project decisions and the reasons for them, so every team member can explain them in the viva. Add a new entry whenever the team decides something important. Do not delete old entries. If a decision changes, add a new entry and mark the old one **Superseded**.

**Status values:** Decided, Proposed (needs confirmation), Open (not decided yet), Superseded.

---

## Summary

| ID | Decision | Status |
|---|---|---|
| D1 | Unsupervised anomaly detection instead of a rule-based calculator | Decided |
| D2 | Isolation Forest as the main algorithm | Decided |
| D3 | One household (House 31, Karachi) | Decided |
| D4 | Hourly aggregation, mean of kW | Decided |
| D5 | Window May to September 2024; train May to Aug, test Sept | Proposed |
| D6 | Chronological split, baselines from training data only | Decided |
| D7 | Evaluation with synthetic anomalies, no real-accuracy claims | Decided |
| D8 | Local-first app, no cloud for the core | Decided |
| D9 | GUI has no ML code | Decided |
| D10 | AI-written explanations with a fallback | Decided (provider Open) |
| D11 | AI provider: Gemini or Ollama | Open |
| D12 | Forecasting and bill estimate | Open (extras) |
| D13 | Local Outlier Factor comparison | Open (extra) |
| D14 | Git workflow: private repo, branches, pull requests | Decided |
| D15 | Full dataset not committed to GitHub | Decided |

---

## D1: Unsupervised anomaly detection instead of a rule-based calculator

- **Status:** Decided
- **Context:** The first idea was a rule-based electricity analyzer. The teacher approved the topic but asked for something newer and more advanced. Chatbots and spam detection were rejected for other students.
- **Decision:** Build an unsupervised ML system that learns one household's normal behaviour and flags unusual hours, with explanations.
- **Reason:** It is a genuine ML project, it uses real Pakistani data, and it is not an overused topic.
- **Consequences:** We must be careful to claim only "statistically unusual", not faults or theft.

## D2: Isolation Forest as the main algorithm

- **Status:** Decided
- **Context:** The data has no verified anomaly labels.
- **Decision:** Use Isolation Forest from scikit-learn (unsupervised).
- **Reason:** It needs no labels, works on tabular features, is fast on a laptop, and has a simple idea: unusual points are easier to isolate with random splits.
- **Alternatives:** Local Outlier Factor (kept as an optional comparison), One-Class SVM (more tuning), autoencoders (too heavy for this scope).

## D3: One household (House 31, Karachi)

- **Status:** Decided
- **Context:** The dataset has 60 households across six cities. We downloaded one Karachi file.
- **Decision:** Use only House 31.
- **Reason:** Each home has different habits, so one household's normal pattern is easier to learn, explain and debug. It also keeps the project manageable for three students.
- **Consequences:** Results cannot be generalized to other homes. Multi-household comparison is future work.
- **Note:** The filename says Karachi. Cross-check with the dataset's metadata file if possible.

## D4: Hourly aggregation, mean of kW

- **Status:** Decided
- **Context:** The raw file has 525,600 one-minute readings in **kW (power)**, not cumulative energy.
- **Decision:** Aggregate to hourly records using the mean kW per hour. Hourly mean kW equals kWh for that hour.
- **Reason:** Minute data is very noisy and large. Hourly data captures daily habits and is fast to process.
- **Consequences:** Never sum minute kW values without dividing by 60.

## D5: Window May to September 2024; train May to Aug, test Sept

- **Status:** Proposed (confirm with the teacher)
- **Context:** The house uses about 300 kWh/month in winter and up to about 1,640 kWh/month in July. About half of the load is the three AC circuits. Training on Nov to Feb and testing on March would make the model flag normal seasonal change as anomalies.
- **Decision:** Use May to September 2024 (all hot season, all complete). Train on May to August, test on September.
- **Reason:** Stable season, no missing data, and the chronological split still works.
- **Consequences:** Usage drops from about 1,500 kWh in July to about 1,000 kWh in September, so some flags may reflect cooling trend. We state this as a limitation.
- **Alternative:** Use Nov to Mar. Rejected because of the winter to spring shift.

## D6: Chronological split, baselines from training data only

- **Status:** Decided
- **Context:** Time series data leaks information if shuffled randomly or if statistics are computed on all months.
- **Decision:** Split in time order. Compute all baselines, such as the typical kW per hour-of-week, from training months only, then apply them to the test month.
- **Reason:** Prevents future data from influencing training, which would make results look better than they are.

## D7: Evaluation with synthetic anomalies, no real-accuracy claims

- **Status:** Decided
- **Context:** The dataset has no verified labels for real anomalies.
- **Decision:** For real September data, inspect scores and charts only. Inject known spikes and drops into a copy of September and compute precision, recall and F1 on those known labels.
- **Reason:** Metrics are only valid where labels exist.
- **Consequences:** We state clearly that synthetic results depend on how the anomalies were created. We do not call any number "accuracy on real anomalies".

## D8: Local-first app, no cloud for the core

- **Status:** Decided
- **Decision:** The core pipeline (load, features, model, charts, GUI) runs offline on Ubuntu with free tools only.
- **Reason:** No keys, billing or internet dependency in the viva, and it shows that the ML part is ours.
- **Consequences:** Any AI service for explanations is an optional layer (see D10).

## D9: GUI has no ML code

- **Status:** Decided
- **Decision:** `gui.py` only builds the interface and calls functions from the other modules. Long tasks run in a background thread.
- **Reason:** Easier to test, easier to divide among three people, and easier to defend in the viva.

## D10: AI-written explanations with a fallback

- **Status:** Decided (provider is D11)
- **Context:** The team does not want fixed sentence templates. Isolation Forest outputs numbers, not text.
- **Decision:** Our code computes facts (observed kW, usual kW, AC share, score, patterns). A language model turns them into a plain-language explanation. If the AI service fails, the app shows a plain-facts card built by our code.
- **Reason:** Natural explanations without making the whole project depend on an external service.
- **Rules for the prompt:** use only the given facts, say "possible", never claim theft or faults, never promise savings.
- **Viva line:** The detection and feature work are ours. The language model only phrases the result.

## D11: AI provider: Gemini or Ollama

- **Status:** Open
- **Options:**
  - **Gemini API:** easy and good quality. A free tier exists for some models (check current models and limits in Google AI Studio). Needs internet and an API key. Free-tier content may be used by Google to improve its products.
  - **Ollama (local small model):** offline, no key, no data leaves the laptop. Needs several GB of RAM and is slower.
- **To decide:** check laptop RAM (`free -h`), check whether the viva room has reliable internet.
- **Rule either way:** hide the provider behind one function so it can be swapped, and keep the key in an environment variable, never in the repo.

## D12: Forecasting and bill estimate

- **Status:** Open (extras after the MVP)
- **Context:** Forecasting would make the project feel more advanced. A bill estimate needs current tariff rates, which we have not looked up.
- **Proposal:** Only start after the MVP works. Forecast with a regression model evaluated with MAE and RMSE on the holdout. Label any bill as "estimate only" and look up current tariffs first.

## D13: Local Outlier Factor comparison

- **Status:** Open (extra)
- **Proposal:** After the synthetic test works, run Local Outlier Factor on the same data and compare metrics.

## D14: Git workflow

- **Status:** Decided
- **Decision:** Private GitHub repo named `Consumetrics`. Each member works on their own branch (for example `feature/data`, `feature/model`, `feature/gui`), opens a Pull Request, and a teammate reviews and merges to `main`. Run `git pull` before starting work.
- **Reason:** Fewer merge conflicts, and the commit history shows each member's contribution.

## D15: Full dataset not committed to GitHub

- **Status:** Decided
- **Decision:** Keep the 39 MB `karachi_House31.csv` in `raw_data/` (git-ignored). Commit only the small trimmed hourly file in `data/`. Never commit API keys.
- **Reason:** Repo size, and the dataset belongs to LUMS. We cite LUMS REWD-P and check its usage terms.

---

## Entry template

```
## D__: Title

- **Status:** Decided / Proposed / Open / Superseded
- **Context:** What situation made us decide?
- **Decision:** What did we choose?
- **Reason:** Why this option?
- **Alternatives:** What else did we consider?
- **Consequences:** What does this mean for the project?
```
