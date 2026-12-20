"""Builds reports/Consumetrics_slides.pptx (text skeleton; add real results later)."""
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

INK, ACCENT, MUTED = RGBColor(0x1F, 0x29, 0x33), RGBColor(0x1F, 0x6F, 0xEB), RGBColor(0x5B, 0x67, 0x70)
SLIDES = [
    ("Consumetrics", ["AI-based residential electricity anomaly detection",
                      "Programming for AI Lab, BS AI, Hamdard University",
                      "Aiman, Ashweena and the project lead"]),
    ("The problem", ["Household tools show totals and bills only",
                     "Fixed rules ignore time of day and habits",
                     "Goal: learn one house's normal pattern, flag unusual hours"]),
    ("Data", ["LUMS REWD-P, House 31 (Karachi)",
              "525,600 one-minute readings in kW, Nov 2023 to Oct 2024",
              "Window: May to Sep 2024 (one hot season, complete)",
              "Train May to Aug, test Sep, in time order"]),
    ("Pipeline", ["Minute kW to hourly mean kW (equals kWh)",
                  "Features with baselines from training months only",
                  "Isolation Forest scores September",
                  "Insights, then plain-language explanation"]),
    ("Isolation Forest in 3 lines", ["Random splits isolate unusual points quickly",
                                     "Fewer splits needed means a higher anomaly score",
                                     "Unsupervised: no labels required"]),
    ("Evaluation (honest)", ["Real September: scores and charts only, no accuracy claim",
                             "Synthetic spikes and drops injected into a copy of September",
                             "Precision, recall, F1 only on those known labels",
                             "[Add results table from the final run]"]),
    ("The app", ["Tkinter tabs: Data, Dashboard, Anomalies, Insights and Report",
                 "Summary cards and chart with anomalies in red",
                 "Background thread keeps the window responsive",
                 "Fallback facts card when the AI service is offline"]),
    ("Results", ["[Add flagged hours, severity counts and example insight card]",
                 "Use real data only, never the dummy files"]),
    ("Limitations", ["No verified labels, so real accuracy is unknown",
                     "One house, one period",
                     "Cooling trend July to September may cause some flags",
                     "Never claims theft, faults or exact causes"]),
    ("Future work and thanks", ["Forecasting, Local Outlier Factor, weather features, more houses",
                                "Dataset credit: LUMS REWD-P", "Questions?"]),
]

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
for i, (title, bullets) in enumerate(SLIDES):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bar = s.shapes.add_shape(1, 0, 0, Inches(0.25), prs.slide_height)
    bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT; bar.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.9), Inches(0.6), Inches(11.5), Inches(1.2)).text_frame
    tb.text = title
    tb.paragraphs[0].font.size = Pt(54 if i == 0 else 40)
    tb.paragraphs[0].font.bold = True
    tb.paragraphs[0].font.color.rgb = INK
    body = s.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(11.5), Inches(4.5)).text_frame
    body.word_wrap = True
    for j, b in enumerate(bullets):
        p = body.paragraphs[0] if j == 0 else body.add_paragraph()
        p.text = b if i == 0 else "\u2022  " + b
        p.font.size = Pt(26 if i == 0 else 28)
        p.font.color.rgb = MUTED if i == 0 else INK
        p.space_after = Pt(14)
prs.save("reports/Consumetrics_slides.pptx")
print("saved", len(SLIDES), "slides")
