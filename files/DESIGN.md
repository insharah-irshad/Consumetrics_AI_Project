# Consumetrics Design

This document describes the visual and interaction design of the Consumetrics desktop app (Tkinter). For the technical structure see `ARCHITECTURE.md`, and for requirements see `PRD.md`.

All numbers shown in the example layouts below are placeholders. Real values come from the House 31 data after the model runs.

## 1. Design goals

1. **A householder should understand it without technical knowledge.** Plain words, no ML jargon on the main screens.
2. **Show first, explain second.** Charts and summary cards first, details on click.
3. **Honest.** Every insight says it is a statistical anomaly, never a confirmed fault or theft.
4. **Simple to build.** Standard `tkinter` and `ttk` widgets and Matplotlib only. No custom widget libraries.
5. **Never freeze.** Slow work runs in the background with a visible status.

## 2. Window and layout

- Default window size: 1200 x 750, minimum 1000 x 650, resizable.
- Title: `Consumetrics: Electricity Usage Analysis`.
- Structure from top to bottom:
  1. **Header bar:** app name, loaded dataset name, date range.
  2. **Tab area:** `ttk.Notebook` with the tabs below.
  3. **Status bar:** one line of text (for example "Ready", "Training model...", "Explanation unavailable, showing facts") and a progress bar during long tasks.

### Tabs

| Order | Tab | Priority |
|---|---|---|
| 1 | Data | MVP |
| 2 | Dashboard | MVP |
| 3 | Patterns | Extra |
| 4 | Model | Extra |
| 5 | Anomalies | MVP |
| 6 | Evaluation | Extra |
| 7 | Insights and Report | MVP |

The tabs are meant to be used left to right: load data, view the dashboard, review anomalies, then read insights.

## 3. Screen designs

### 3.1 Data tab

```
+--------------------------------------------------------------+
| Dataset                                                      |
|  [ House 31 (Karachi), bundled ]      [ Browse other CSV ]   |
|                                                              |
| Validation                                                   |
|  Rows: ____   Period: ____ to ____   Missing values: ____    |
|  Columns found: OK / missing: ____                           |
|                                                              |
| Analysis period                                              |
|  Training: May to Aug 2024      Test: Sep 2024               |
|                                                              |
|  [ Run preprocessing ]                                       |
+--------------------------------------------------------------+
```

- Bundled data loads automatically at startup, so the app is usable immediately.
- "Run preprocessing" is disabled until the file passes validation.
- Validation problems are shown in plain text, for example "Column 'Usage (kW)' not found".

### 3.2 Dashboard tab

```
+--------------------------------------------------------------+
| [Total kWh] [Average kW] [Peak hour] [Anomalies found]       |
|                                                              |
|  Main chart: usage over time, anomalies in red               |
|                                                              |
|  [Train model]  [Analyze test month]                         |
+--------------------------------------------------------------+
```

- Four **summary cards** across the top, each with a small label and a large number.
- The main chart takes most of the space.
- Buttons are disabled until the previous step is done (train, then analyze). A disabled button shows a tooltip or status text saying what to do first.

### 3.3 Anomalies tab

```
+--------------------------------------------------------------+
| Filter: [Severity v]  [Date range]                           |
|                                                              |
| Date/time        Actual kW   Usual kW   Score   Severity     |
| ---------------------------------------------------------    |
| (rows)                                                       |
|                                                              |
| Selected row -> short detail panel + "Open insight" button   |
+--------------------------------------------------------------+
```

- `ttk.Treeview` table, sortable by clicking column headers.
- Severity cell is colour-coded (see section 4).
- Selecting a row highlights that hour on a small chart and opens its insight card in the Insights tab.

### 3.4 Insights and Report tab

**Insight card layout (one card per selected anomaly):**

```
+--------------------------------------------------------------+
| [Severity badge]  Date and time                              |
|                                                              |
| Observed usage     |  Usual usage                            |
| (large number)     |  (large number)                         |
|                                                              |
| What was detected                                            |
|  ...                                                         |
| Possible explanation                                         |
|  ...                                                         |
| Suggestion                                                   |
|  ...                                                         |
|                                                              |
| Note: This is a statistical anomaly, not a confirmed         |
| appliance fault or electricity theft.                        |
+--------------------------------------------------------------+
```

- The three text sections come from the AI explanation (see `ARCHITECTURE.md`, section 6). If the AI service is unavailable, they show plain facts from our code and the status bar says so.
- The safety note is always visible and cannot be hidden.
- Below the card: a **Patterns** list (for example "Repeated at about the same hour on several days") and an **Export** button.

### 3.5 Extra tabs

- **Patterns:** four small charts in a 2x2 grid (usage by hour of day, by weekday, daily totals, AC share).
- **Model:** training status, when it was trained, the training and test periods, saved model path.
- **Evaluation:** a table of precision, recall and F1 from the synthetic test, with a short text explaining how the synthetic anomalies were created.

## 4. Visual style

### Colours

| Use | Hex | Notes |
|---|---|---|
| Background | `#F5F7FA` | Light grey-blue |
| Card / panel | `#FFFFFF` | White with a thin border `#DDE3EA` |
| Primary text | `#1F2933` | Dark grey, not pure black |
| Secondary text | `#5B6770` | Labels, hints |
| Accent | `#1F6FEB` | Buttons, selected tab |
| Normal usage line | `#4A6FA5` | Main chart |
| Anomaly marker | `#D64545` | Red dots on the chart |
| Severity Low | `#E0A800` | Amber |
| Severity Medium | `#E67E22` | Orange |
| Severity High | `#D64545` | Red |

Do not use colour alone to show severity. Always include the severity word (Low, Medium, High) in the table and the badge.

### Typography

- Font family: system default sans-serif (`TkDefaultFont`), so it works on any Ubuntu setup without installing fonts.
- Sizes: header 16 bold, card big numbers 22 bold, body 11, labels 10, status bar 10.

### Spacing

- 12 px padding around panels, 8 px between related elements, 16 px between sections.
- Use `ttk` styles (`ttk.Style`) for consistent buttons, tabs and tables.

## 5. Chart design

- Created in `visualization.py`, returned as Matplotlib `Figure` objects, embedded with `FigureCanvasTkAgg`.
- Every chart has a title, labelled axes with units (kW or kWh) and a readable date format.
- Main chart: usage line in the normal colour, anomalies as red dots, and a light shaded band for the training/test boundary when both are visible.
- Include a legend only when more than one series is shown.
- Include the Matplotlib navigation toolbar (zoom, pan, save) on the main chart.
- Keep line widths and marker sizes consistent. Avoid gridlines heavier than 0.5 px.
- Charts use the same colours as the table severity colours.

## 6. Interaction states

Every screen should handle these states:

| State | Behaviour |
|---|---|
| Empty | Show a short message, for example "No anomalies found in this period". |
| Loading | Progress bar in the status bar, relevant buttons disabled, window still responsive. |
| Success | Status bar says what finished, for example "Model trained". |
| Error | A message box with a readable sentence and what to do next. No Python traceback shown to the user. |
| AI unavailable | Status bar: "Explanation service unavailable, showing computed facts." The card still works. |

## 7. Wording guidelines

Use plain, careful language everywhere:

- Say "unusual compared to this household's normal pattern", not "abnormal" or "faulty".
- Say "possible explanation", not "cause".
- Say "review", "check" and "consider", not "you must".
- Never write "theft", "meter fault" or "appliance is broken" as a conclusion.
- Never promise savings ("this will reduce your bill").
- Avoid ML jargon on the main screens. Explain scores simply, for example "Higher score means more unusual".

## 8. Accessibility and usability

- Text contrast should be readable on the chosen backgrounds. Check the secondary text colour on white.
- All actions reachable by keyboard (Tab and Enter) using standard widgets.
- Don't rely on colour alone (see section 4).
- Font sizes are adjustable in one place (a constants file or dictionary at the top of `gui.py`) so they can be increased for the demo projector.

## 9. Implementation notes for the GUI developer

- Use `ttk` widgets rather than classic `tk` where possible for a cleaner look.
- Keep the colour and font constants in one place (a `THEME` dictionary) so the style is easy to change.
- One class per tab (for example `DataTab`, `DashboardTab`), each in its own frame, keeps `gui.py` readable. If `gui.py` becomes long, split tabs into a `src/gui/` package.
- The GUI calls backend functions and never contains ML code.
- Run long tasks in a worker thread and update widgets only from the main thread (poll a queue with `after()`).
- Build the MVP tabs first. Add the extra tabs only after everything else works.

## 10. Design checklist before the demo

- [ ] App opens with the bundled data and no errors
- [ ] Every button has a clear label and is disabled when it can't be used
- [ ] The safety note appears on every insight card
- [ ] Severity shown by word and colour
- [ ] Charts are readable when projected
- [ ] Status bar updates during every long task
- [ ] App still works with no internet (fallback card)
- [ ] No traceback or technical error text shown to the user
