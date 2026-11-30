"""Generate the Scania APS Complete Study Guide PDF and Concise Presentation PPTX."""

from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT_DIR = Path(__file__).resolve().parent
CHARTS_DIR = Path(
    r"C:\Users\PC\.gemini\antigravity\brain\74d34fd0-e9d6-4cb2-9ebe-0bb1b098413b\scratch\verify_pngs"
)
PDF_PATH = OUT_DIR / "Scania_APS_Complete_Study_Guide.pdf"
PPTX_PATH = OUT_DIR / "Scania_APS_Presentation.pptx"


def build_study_pdf() -> None:
    html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Scania APS Failure Prediction — Complete Study Guide</title>
<style>
  @page {
    size: A4;
    margin: 12mm 13mm 12mm 13mm;
    @bottom-left {
      content: "Scania APS Failure Prediction — Complete Study & Onboarding Guide";
      font-size: 7.8pt;
      color: #64748b;
      font-family: "Segoe UI", Arial, sans-serif;
    }
    @bottom-right {
      content: "Page " counter(page) " of " counter(pages);
      font-size: 7.8pt;
      color: #64748b;
      font-family: "Segoe UI", Arial, sans-serif;
    }
  }
  * { box-sizing: border-box; }
  body {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif;
    color: #0f172a;
    line-height: 1.42;
    font-size: 8.9pt;
    margin: 0;
  }
  a { color: #0369a1; text-decoration: underline; word-break: break-word; }
  code {
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    padding: 0.5px 3.5px;
    border-radius: 3px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 8pt;
    color: #0f172a;
  }
  pre {
    background: #0f172a;
    color: #f8fafc;
    padding: 8px 10px;
    border-radius: 6px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 7.9pt;
    line-height: 1.38;
    white-space: pre-wrap;
    margin: 6px 0 9px;
  }
  .cover {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    color: #f8fafc;
    padding: 16px 20px;
    border-radius: 9px;
    border-left: 7px solid #f59e0b;
    margin-bottom: 11px;
  }
  .cover .tag {
    color: #fbbf24;
    font-size: 8pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 4px;
  }
  .cover h1 {
    margin: 0 0 6px;
    font-size: 18.5pt;
    line-height: 1.15;
  }
  .cover p {
    margin: 0;
    color: #cbd5e1;
    font-size: 9.3pt;
  }
  .kpi-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }
  .kpi {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-top: 3px solid #0369a1;
    border-radius: 6px;
    padding: 6px 8px;
    text-align: center;
  }
  .kpi .val { font-size: 13pt; font-weight: 800; color: #0f172a; }
  .kpi .lbl { font-size: 7pt; color: #475569; text-transform: uppercase; font-weight: 600; }
  h2 {
    font-size: 12pt;
    color: #0f172a;
    border-bottom: 2px solid #0369a1;
    padding-bottom: 3px;
    margin: 12px 0 7px;
    page-break-after: avoid;
  }
  h3 {
    font-size: 10pt;
    color: #0369a1;
    margin: 10px 0 5px;
    page-break-after: avoid;
  }
  .callout {
    background: #fffbeb;
    border: 1px solid #fde68a;
    border-left: 4px solid #d97706;
    border-radius: 5px;
    padding: 7px 10px;
    margin: 8px 0;
  }
  .callout-blue {
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-left: 4px solid #0284c7;
    border-radius: 5px;
    padding: 7px 10px;
    margin: 8px 0;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 10px;
    font-size: 8pt;
  }
  th {
    background: #0f172a;
    color: #f8fafc;
    text-align: left;
    padding: 5px 7px;
    font-weight: 700;
  }
  td {
    border: 1px solid #cbd5e1;
    padding: 4.5px 7px;
    vertical-align: top;
  }
  tr:nth-child(even) td { background: #f8fafc; }
  tr, .callout, .callout-blue, .script-box { break-inside: avoid; }
  .script-box {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 5px solid #0f172a;
    border-radius: 6px;
    padding: 12px 14px;
    margin: 10px 0;
  }
  .script-box h4 {
    margin: 0 0 4px;
    color: #b45309;
    font-size: 9.5pt;
    text-transform: uppercase;
  }
  .page-break { page-break-before: always; }
  ol, ul { margin: 5px 0 10px 18px; padding: 0; }
  li { margin-bottom: 4px; }
</style>
</head>
<body>

<div class="cover">
  <div class="tag">Complete Zero-to-Hero Study Guide &amp; Engineering Reference</div>
  <h1>Scania APS Failure Prediction</h1>
  <p>Everything you need to understand, install from GitHub, study every tool, answer viva questions in one line, and deliver the 3-minute pitch — written assuming zero prior background.</p>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="val">94.67%</div><div class="lbl">Failures Caught (Recall)</div></div>
  <div class="kpi"><div class="val">13,190</div><div class="lbl">Verified Test Cost</div></div>
  <div class="kpi"><div class="val">93.0%</div><div class="lbl">Savings vs No Model</div></div>
  <div class="kpi"><div class="val">0 Leakage</div><div class="lbl">Quarantined Test Set</div></div>
</div>

<h2>1. Project Overview (Assuming Zero Prior Knowledge)</h2>
<p>Imagine managing thousands of heavy Scania commercial trucks. Every truck depends on an <strong>Air Pressure System (APS)</strong> to power critical components like brakes and gear shifts. If the APS fails unexpectedly on a highway, the breakdown is dangerous and expensive.</p>
<p>In the official UCI benchmark dataset (<strong>60,000</strong> training trucks and <strong>16,000</strong> test trucks, each measured across <strong>170</strong> anonymised sensor channels), two mistakes carry completely different business penalties:</p>
<ul>
  <li><strong>False Positive (FP, Cost = 10 units):</strong> The model warns a healthy truck has an APS problem, so a mechanic performs a quick precautionary workshop check. Cheap and safe.</li>
  <li><strong>False Negative (FN, Cost = 500 units):</strong> The model clears a failing truck as healthy, causing an unplanned roadside breakdown. <strong>50 times more expensive</strong> than a false alarm.</li>
</ul>
<div class="callout">
  <strong>Why Normal Accuracy Fails Here:</strong> Only <strong>1.67%</strong> (<code>1,000 / 60,000</code>) of training trucks fail. A lazy classifier that predicts <em>"every truck is healthy"</em> scores <strong>98.33% accuracy</strong> while incurring <strong>500,000</strong> training breakdown cost (<code>1,000 × 500</code>) and <strong>187,500</strong> test cost (<code>375 × 500</code>). Instead of optimizing raw accuracy at a default <code>0.50</code> cutoff, our pipeline minimizes <code>Total Cost = 10 × FP + 500 × FN</code>.
</div>

<h2>2. How the Pipeline Works Step by Step</h2>
<ol>
  <li><strong>Load &amp; Quarantine:</strong> Auto-detect line <code>20</code> CSV headers (skipping the GPL license text), convert <code>"na"</code> strings into <code>NaN</code>, confirm 170 numeric features match between train and test, and lock the <code>16,000</code>-truck test set away until Section 10.</li>
  <li><strong>Train-Only Cleaning Inside Pipelines:</strong> Split the 60k training set 80/20 stratified (<code>48,000</code> train / <code>12,000</code> validation). Inside scikit-learn <code>Pipeline</code> objects: drop <code>7</code> ultra-sparse sensors (&gt;70% missing), drop constant <code>cd_000</code>, prune <code>21</code> collinear duplicate sensors (<code>|r| &gt; 0.95</code>), and median-impute the surviving <strong>141</strong> features (<code>0</code> NaNs left).</li>
  <li><strong>Validation &amp; Imbalance Handling:</strong> Compare class-weighted <strong>Logistic Regression</strong>, <strong>Random Forest</strong>, and <strong>HistGradientBoosting</strong> using 3-fold <code>RandomizedSearchCV</code> (optimizing PR-AUC) inside <code>X_train</code> and 5-fold <code>StratifiedKFold</code> CV.</li>
  <li><strong>Cost-Driven Threshold Tuning (Validation Only):</strong> Sweep probability thresholds <code>0.01 → 0.99</code> on <code>X_val</code>. <strong>Random Forest</strong> won validation selection (<code>5,860</code> val cost, <code>0.8439</code> PR-AUC) and locked threshold <strong><code>t = 0.135</code></strong> (<code>13.5%</code> failure risk).</li>
  <li><strong>Unseal Official Test Set Once:</strong> Evaluate all tuned models on the <code>16,000</code> test trucks (<code>375</code> failures). Calibrated Random Forest (<code>t=0.135</code>) catches <strong>355 of 375 failures (94.67% recall)</strong> with <code>97.88%</code> accuracy, <code>52.67%</code> precision, <code>0.6768</code> F1, and <strong><code>13,190</code> total test cost</strong> — saving <code>43,180</code> vs default <code>0.50</code> (<code>56,370</code>) and <code>174,310</code> (<code>93.0%</code>) vs no screening (<code>187,500</code>). HistGradientBoosting (<code>t=0.165</code>) scored <code>12,340</code> (<code>96.00%</code> recall) and Logistic Regression (<code>t=0.510</code>) scored <code>16,580</code>.</li>
</ol>

<div class="page-break"></div>
<h2>3. All Tools &amp; Libraries Explained in Depth</h2>
<p>Below is every programming language, package, ML algorithm, and developer tool used in <code>scania_aps_failure_prediction</code>, what it does, and why it appears in the codebase.</p>

<table>
  <thead>
    <tr><th style="width:19%;">Tool / Library</th><th style="width:27%;">What It Is &amp; General Purpose</th><th style="width:54%;">Exact Role &amp; Why Used in This Project</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Python 3.13</strong><br>(3.11+ compatible)</td><td>High-level general-purpose programming language dominating data science and ML.</td><td>Executes all data loading, custom scikit-learn transformers, vectorized NumPy operations, modeling, visualization, and automated audits.</td></tr>
    <tr><td><strong>Git &amp; GitHub</strong><br>(<code>v2.55.0</code> verified)</td><td>Distributed version control (Git) and remote repository platform (GitHub).</td><td>Tracks notebook, CSV, script, and doc revisions on branch <code>scania-aps-prediction</code> of <code>rahat4528/prohori-ai</code> so clean clones reproduce everything identically.</td></tr>
    <tr><td><strong>venv &amp; pip</strong></td><td>Built-in Python virtual environment isolator and package installer.</td><td>Isolates project dependencies inside <code>.venv/</code> (<code>requirements.txt</code>) so system Python packages never clash.</td></tr>
    <tr><td><strong>NumPy</strong><br>(<code>&gt;=1.26</code>)</td><td>Fast C-backed N-dimensional numerical array library.</td><td>Computes <code>log1p</code> skew transforms, NaN masks, seeded demo sampling (<code>default_rng(42)</code>), and vectorized BLAS pairwise correlation (<code>M.T @ M</code>, ~5× faster than pandas).</td></tr>
    <tr><td><strong>pandas</strong><br>(<code>&gt;=2.1</code>)</td><td>Tabular DataFrame engine for structured CSVs and analytics.</td><td>Auto-detects the 20-line header preamble, converts <code>"na"</code> to <code>NaN</code> across 60k/16k rows, builds EDA/validation/test tables, and verifies schema parity.</td></tr>
    <tr><td><strong>Matplotlib</strong><br>(<code>&gt;=3.8</code>)</td><td>Core Python 2D plotting library for figures, bars, curves, and subplots.</td><td>Generates projector-ready plots for class imbalance, 50:1 error costs, PR/cost curves, model comparisons, and feature importances.</td></tr>
    <tr><td><strong>Seaborn</strong><br>(<code>&gt;=0.13</code>)</td><td>Statistical plotting library layered atop Matplotlib with clean themes.</td><td>Renders colorblind-safe themes, class-separated boxplots, Pearson correlation heatmaps, and multi-panel confusion matrices (counts, % total, % row).</td></tr>
    <tr><td><strong>scikit-learn</strong><br>(<code>&gt;=1.4</code>)</td><td>Industry-standard Python ML framework for preprocessing, pipelines, CV, models, and metrics.</td><td>Powers <code>Pipeline</code>, <code>VarianceThreshold</code>, <code>SimpleImputer</code>, <code>StandardScaler</code>, <code>StratifiedKFold</code>, <code>RandomizedSearchCV</code>, all 3 classifiers, and metric evaluators.</td></tr>
    <tr><td><strong>Custom Transformers</strong><br>(<code>HighMissingDropper</code>, <code>HighCorrelationDropper</code>)</td><td>User-defined scikit-learn estimators inheriting <code>BaseEstimator, TransformerMixin</code>.</td><td>Learns <code>&gt;70%</code> missingness and <code>|r| &gt; 0.95</code> collinearity masks strictly on training folds inside <code>Pipeline</code>, guaranteeing zero data leakage.</td></tr>
    <tr><td><strong>Logistic Regression</strong><br>(<code>class_weight="balanced"</code>)</td><td>Interpretable linear classification baseline producing calibrated probabilities.</td><td>With <code>StandardScaler</code> inside its pipeline, provides a fast linear baseline (<code>16,580</code> test cost, <code>93.07%</code> recall at <code>t=0.510</code>).</td></tr>
    <tr><td><strong>Random Forest</strong><br>(<code>balanced_subsample</code>)</td><td>Ensemble of decorrelated decision trees averaging votes across subsampled features.</td><td>Top validation model (<code>0.8439</code> PR-AUC, <code>5,860</code> val cost); handles missing-value patterns and skewed sensor scales cleanly (<code>13,190</code> test cost, <code>94.67%</code> recall at <code>t=0.135</code>).</td></tr>
    <tr><td><strong>HistGradientBoosting</strong><br>(<code>class_weight="balanced"</code>)</td><td>Fast histogram-binned gradient boosted tree model inspired by LightGBM.</td><td>High-capacity nonlinear tree comparator inside pure scikit-learn (<code>12,340</code> test cost, <code>96.00%</code> recall at <code>t=0.165</code>).</td></tr>
    <tr><td><strong>Jupyter, ipykernel &amp; nbconvert</strong></td><td>Interactive notebook specification (<code>.ipynb</code>), execution kernel, and CLI batch runner.</td><td>Packages narrative Markdown, code, tables, and 10 PNG plots together and executes all 17 code cells top-to-bottom cleanly via <code>python -m nbconvert</code> on <code>python3</code>.</td></tr>
    <tr><td><strong>Ruff</strong></td><td>High-speed Python &amp; Jupyter notebook linter written in Rust.</td><td>Validates clean syntax and sorted import blocks across all <code>.py</code> and <code>.ipynb</code> cells (<code>ruff check .</code> passes with 0 errors).</td></tr>
    <tr><td><strong>imbalanced-learn, XGBoost, LightGBM</strong> <em>(Optional)</em></td><td>External SMOTE oversampling and gradient boosting libraries.</td><td>Guarded with <code>try/except</code> blocks for optional comparison; <strong>skipped and not tested live</strong> in this core 5-library environment.</td></tr>
  </tbody>
</table>

<h2>4. Project File Map &amp; Key Configurations</h2>
<table>
  <thead><tr><th style="width:32%;">File Name</th><th style="width:68%;">Purpose in <code>scania_aps_failure_prediction/</code></th></tr></thead>
  <tbody>
    <tr><td><code>scania_aps_failure_prediction.ipynb</code></td><td>Executed 37-cell notebook (15 Markdown sections + 17 sequential code cells + 10 charts).</td></tr>
    <tr><td><code>aps_failure_training_set.csv</code></td><td>Official UCI training dataset (<code>60,000</code> rows, <code>171</code> columns, <code>44.7 MB</code>).</td></tr>
    <tr><td><code>aps_failure_test_set.csv</code></td><td>Quarantined official UCI test dataset (<code>16,000</code> rows, <code>171</code> columns, <code>11.9 MB</code>).</td></tr>
    <tr><td><code>aps_failure_description.txt</code></td><td>Official Scania CV AB challenge notes, IDA 2016 leaderboard context, and GPLv3 license.</td></tr>
    <tr><td><code>requirements.txt</code></td><td>Pins the 5 core required libraries (<code>numpy</code>, <code>pandas</code>, <code>matplotlib</code>, <code>seaborn</code>, <code>scikit-learn</code>).</td></tr>
    <tr><td><code>README.md</code></td><td>Complete clone, setup, environment, config, maintenance, and troubleshooting guide.</td></tr>
    <tr><td><code>PITCH_SCRIPT.md</code> &amp; <code>SLIDE_OUTLINE.md</code></td><td>Verified 3-minute hackathon pitch script (366 spoken words) and 6-slide presentation structure.</td></tr>
  </tbody>
</table>
<p><strong>Zero Environment Variables Required:</strong> No <code>.env</code> file or API keys are needed. All 8 tunable constants live in Section 2 of the notebook: <code>TRAIN_PATH</code>, <code>TEST_PATH</code>, <code>RANDOM_STATE=42</code>, <code>COST_FP=10</code>, <code>COST_FN=500</code>, <code>MISSING_THRESHOLD=0.70</code>, <code>VARIANCE_THRESHOLD=1e-5</code>, and <code>CORR_THRESHOLD=0.95</code>.</p>

<div class="page-break"></div>
<h2>5. Step-by-Step Installation from GitHub</h2>
<div class="callout-blue">
  <strong>Git Verification Check:</strong> Tested locally on this PC: <code>git --version</code> returned <code>git version 2.55.0.windows.3</code>, <code>git ls-remote</code> verified branch <code>scania-aps-prediction</code> on GitHub, and a fresh clean clone executed the full notebook end-to-end with zero errors.
</div>
<ol>
  <li><strong>Install Git &amp; Python:</strong> Install Git (<a href="https://git-scm.com/downloads">git-scm.com/downloads</a>) and Python 3.11+ (<a href="https://www.python.org/downloads/">python.org/downloads</a>, checking <em>"Add python.exe to PATH"</em> on Windows). Verify with <code>git --version</code> and <code>python --version</code>.</li>
  <li><strong>Clone the Specific Branch from GitHub:</strong> Because <code>scania_aps_failure_prediction/</code> lives on branch <code>scania-aps-prediction</code> (not <code>main</code>), clone with <code>-b</code>:
<pre>git clone -b scania-aps-prediction https://github.com/rahat4528/prohori-ai.git
cd prohori-ai/scania_aps_failure_prediction</pre>
  </li>
  <li><strong>Create Virtual Environment &amp; Install Dependencies:</strong>
<pre># Windows PowerShell:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install ipykernel nbconvert

# macOS / Linux:
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install --upgrade pip &amp;&amp; pip install -r requirements.txt ipykernel nbconvert</pre>
  </li>
  <li><strong>Execute the Complete Notebook from CLI (Portable <code>python3</code> Kernel):</strong>
<pre># Windows PowerShell (invoke -m nbconvert directly so global PATH Python is bypassed):
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb

# macOS / Linux:
.venv/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb</pre>
  </li>
</ol>

<h2>6. Relevant Clickable URL Links</h2>
<table>
  <thead><tr><th style="width:34%;">Resource</th><th style="width:66%;">Direct Clickable Link</th></tr></thead>
  <tbody>
    <tr><td>GitHub Repository</td><td><a href="https://github.com/rahat4528/prohori-ai">https://github.com/rahat4528/prohori-ai</a></td></tr>
    <tr><td>Scania APS Branch</td><td><a href="https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction">https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction</a></td></tr>
    <tr><td>Scania Project Folder</td><td><a href="https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction/scania_aps_failure_prediction">https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction/scania_aps_failure_prediction</a></td></tr>
    <tr><td>Pull Request Review URL</td><td><a href="https://github.com/rahat4528/prohori-ai/pull/new/scania-aps-prediction">https://github.com/rahat4528/prohori-ai/pull/new/scania-aps-prediction</a></td></tr>
    <tr><td>Official UCI Dataset (ID 421)</td><td><a href="https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks">https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks</a></td></tr>
    <tr><td>Git &amp; Python Downloads</td><td><a href="https://git-scm.com/downloads">https://git-scm.com/downloads</a> &bull; <a href="https://www.python.org/downloads/">https://www.python.org/downloads/</a></td></tr>
    <tr><td>Core Libraries</td><td><a href="https://numpy.org/doc/">NumPy</a> &bull; <a href="https://pandas.pydata.org/docs/">pandas</a> &bull; <a href="https://matplotlib.org/stable/">Matplotlib</a> &bull; <a href="https://seaborn.pydata.org/">Seaborn</a> &bull; <a href="https://scikit-learn.org/stable/">scikit-learn</a></td></tr>
    <tr><td>Tooling &amp; Optional Docs</td><td><a href="https://nbconvert.readthedocs.io/">nbconvert</a> &bull; <a href="https://docs.astral.sh/ruff/">Ruff</a> &bull; <a href="https://imbalanced-learn.org/stable/">imbalanced-learn</a> &bull; <a href="https://xgboost.readthedocs.io/">XGBoost</a> &bull; <a href="https://lightgbm.readthedocs.io/">LightGBM</a></td></tr>
  </tbody>
</table>

<div class="page-break"></div>
<h2>7. Complete Speaking Script (3-Minute Hackathon Pitch)</h2>
<p><em>Target pacing: ~125 words/min | Exact spoken length: 366 words (~2.9 minutes) | Source: <code>PITCH_SCRIPT.md</code></em></p>

<div class="script-box">
  <h4>1. Hook &amp; Problem (0:00 – 0:40)</h4>
  <p>Heavy commercial trucks rely on the Air Pressure System (APS) for braking and gear shifts. On the official UCI Scania dataset (<code>60,000</code> training trucks, <code>16,000</code> test trucks), missing an APS failure costs <strong>500 units</strong>, while a precautionary workshop check costs just <strong>10 units</strong>—a 50-to-1 asymmetry. Yet only <strong>1.67%</strong> of training trucks fail, so predicting all trucks healthy hits <strong>98.33% accuracy</strong> while costing <strong>500,000</strong> in training breakdowns and <strong>187,500</strong> on the test fleet.</p>
</div>
<div class="script-box">
  <h4>2. Leakage-Free Approach (0:40 – 1:30)</h4>
  <p>We built a leakage-free, cost-calibrated triage pipeline using only five required Python libraries (<code>numpy</code>, <code>pandas</code>, <code>matplotlib</code>, <code>seaborn</code>, and <code>scikit-learn</code>). We quarantined the <code>16,000</code>-truck test set until final evaluation and embedded all cleaning inside training-only pipelines (<code>random_state=42</code>): dropping 7 sensors above 70% missingness, removing constant <code>cd_000</code>, pruning 21 collinear sensors above <code>0.95</code> correlation, and median-imputing the <strong>141</strong> remaining sensors. Using stratified <code>80/20</code> validation (<code>12,000</code> trucks) and 5-fold CV, we compared class-weighted Logistic Regression, Random Forest, and HistGradientBoosting via <code>RandomizedSearchCV</code>, tuning probability cutoffs strictly on validation predictions to minimize <code>Total Cost = 10 × FP + 500 × FN</code>.</p>
</div>
<div class="script-box">
  <h4>3. Verified Results &amp; Impact (1:30 – 2:25)</h4>
  <p>On validation data, <strong>Random Forest</strong> won with <strong>5,860</strong> cost and <strong>0.8439</strong> PR-AUC, locking an inspection threshold at <strong>13.5%</strong>. When unsealed on the <code>16,000</code>-truck test set:</p>
  <ul>
    <li>Default <code>0.50</code> Random Forest missed <strong>112</strong> failures (<code>56,370</code> cost).</li>
    <li>Calibrated <code>13.5%</code> Random Forest caught <strong>355 of 375 failures (94.67% recall)</strong> with <strong>97.88% accuracy</strong>, <strong>52.67% precision</strong>, and <strong>0.6768 F1</strong> (<code>20</code> missed failures, <code>319</code> false alarms), cutting total test cost to <strong>13,190</strong>—a <strong>93.0% reduction</strong> vs. reactive maintenance.</li>
    <li>Validation runner-up <strong>HistGradientBoosting</strong> (<code>t=0.165</code>) scored <strong>12,340</strong> (<code>96.00%</code> recall), and <strong>Logistic Regression</strong> scored <strong>16,580</strong>.</li>
  </ul>
  <p>In our 10-truck live demo, the winner flagged all 5 true failures (<code>42.6%–78.2%</code> risk) while clearing all 5 healthy trucks (<code>0.0%–3.9%</code> risk).</p>
</div>
<div class="script-box">
  <h4>4. Honest Limitations &amp; Next Steps (2:25 – 3:00)</h4>
  <p>We present this strictly as a <strong>maintenance decision-support prototype</strong>, not an autonomous safety guarantee. Scania sensor identifiers such as <code>ck_000</code>, <code>aq_000</code>, and <code>aa_000</code> remain anonymised, the benchmark lacks timestamps or odometer metadata for drift testing, and optional <code>imbalanced-learn</code> (<code>SMOTE</code>), <code>xgboost</code> (<code>XGBClassifier</code>), and <code>lightgbm</code> (<code>LGBMClassifier</code>) libraries were gracefully skipped and <strong>not tested live</strong> in this core environment. Next, we recommend time-ordered fleet validation, local depot cost calibration, and shadow trials alongside experienced maintenance teams. Thank you!</p>
</div>

<div class="page-break"></div>
<h2>8. One-Line Answers for Viva &amp; Oral Q&amp;A (What / Why / Where Used)</h2>
<table>
  <thead><tr><th style="width:22%;">Tool / Concept</th><th style="width:78%;">One-Line Answer (What It Does + Why Used + Why It Appears Here)</th></tr></thead>
  <tbody>
    <tr><td><strong>Git</strong></td><td>Version-control system that tracks project edits and isolates our <code>scania-aps-prediction</code> branch so fresh clones stay identical.</td></tr>
    <tr><td><strong>GitHub</strong></td><td>Remote Git platform hosting <code>rahat4528/prohori-ai</code> so reviewers can clone both datasets, notebook, and docs in one command.</td></tr>
    <tr><td><strong>Python 3.13 &amp; venv</strong></td><td>Core runtime and virtual environment isolator keeping the 5 required ML libraries reproducible inside <code>.venv/</code> without host conflicts.</td></tr>
    <tr><td><strong>pip &amp; requirements.txt</strong></td><td>Package manager and manifest installing exact compatible versions of <code>numpy</code>, <code>pandas</code>, <code>matplotlib</code>, <code>seaborn</code>, and <code>scikit-learn</code>.</td></tr>
    <tr><td><strong>NumPy</strong></td><td>Fast numerical array engine powering <code>log1p</code> skew transforms, seeded demo sampling, and vectorized BLAS correlation (~5× faster than pandas).</td></tr>
    <tr><td><strong>pandas</strong></td><td>Tabular DataFrame engine used to skip the 20-line CSV preamble, parse <code>"na"</code> missing tokens, check schemas, and format evaluation tables.</td></tr>
    <tr><td><strong>Matplotlib &amp; Seaborn</strong></td><td>Visualization libraries generating all 10 high-DPI charts, heatmaps, boxplots, PR curves, and row-normalized confusion matrices.</td></tr>
    <tr><td><strong>scikit-learn Pipeline</strong></td><td>Encapsulates cleaning, imputation, scaling, and classifiers so transformers learn strictly from training folds with zero test leakage.</td></tr>
    <tr><td><strong>HighMissingDropper &amp; VarianceThreshold</strong></td><td>Training-fold filters that drop 7 sparse sensors (&gt;70% missing) and constant <code>cd_000</code> so noisy uninformative columns never distort models.</td></tr>
    <tr><td><strong>HighCorrelationDropper</strong></td><td>Greedy vectorized correlation filter removing 21 redundant collinear sensors (<code>|r| &gt; 0.95</code>) to leave 141 clean features.</td></tr>
    <tr><td><strong>SimpleImputer (median)</strong></td><td>Fills remaining missing sensor values using training medians because extreme right-skewed counters would bias mean imputation.</td></tr>
    <tr><td><strong>StandardScaler</strong></td><td>Standardizes features exclusively inside the Logistic Regression pipeline so linear regularization converges cleanly without scaling trees.</td></tr>
    <tr><td><strong>StratifiedKFold &amp; 80/20 Split</strong></td><td>Preserves the exact 1.667% failure rate across training, validation, and 5 CV folds while keeping the 16k test set locked away.</td></tr>
    <tr><td><strong>RandomizedSearchCV</strong></td><td>Tunes Logistic Regression, Random Forest, and HistGradientBoosting hyperparameters via 3-fold CV optimizing PR-AUC (<code>average_precision</code>).</td></tr>
    <tr><td><strong>RandomForestClassifier</strong></td><td>Balanced decision-tree ensemble that won validation selection (5,860 cost, 0.8439 PR-AUC) and achieved 13,190 cost and 94.67% recall on test.</td></tr>
    <tr><td><strong>HistGradientBoosting</strong></td><td>Fast histogram boosted tree baseline built into scikit-learn that served as our strong nonlinear comparator (12,340 cost, 96.00% recall).</td></tr>
    <tr><td><strong>LogisticRegression</strong></td><td>Balanced linear classifier baseline benchmarking linear separability before nonlinear tree ensembles (16,580 test cost).</td></tr>
    <tr><td><strong>Threshold Sweep (10·FP + 500·FN)</strong></td><td>Cost-sensitive cutoff optimizer on validation data shifting Random Forest from 0.50 to 0.135 and cutting test cost by 76.6%.</td></tr>
    <tr><td><strong>Jupyter, ipykernel &amp; nbconvert</strong></td><td>Reproducible notebook format and headless CLI runner verifying all 17 code cells run cleanly top-to-bottom on portable <code>python3</code>.</td></tr>
    <tr><td><strong>Ruff</strong></td><td>Static Python and notebook linter ensuring clean sorted imports and zero lint errors across every code cell.</td></tr>
    <tr><td><strong>SMOTE / XGBoost / LightGBM</strong></td><td>Optional external resampling/boosting packages guarded with <code>try/except</code>, skipped gracefully and noted untested live in the core environment.</td></tr>
  </tbody>
</table>

</body>
</html>"""

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        page.pdf(
            path=str(PDF_PATH),
            format="A4",
            print_background=True,
            display_header_footer=False,
        )
        browser.close()
    print(f"PDF generated: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """Place image preserving exact aspect ratio inside bounding box."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_concise_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x0F, 0x17, 0x2A)
    SLATE = RGBColor(0x1E, 0x29, 0x3B)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
    AMBER = RGBColor(0xF5, 0x9E, 0x0B)
    DARK_AMBER = RGBColor(0xB4, 0x53, 0x09)
    BLUE = RGBColor(0x02, 0x84, 0xC7)
    MUTED = RGBColor(0x64, 0x74, 0x8B)
    TEXT = RGBColor(0x0F, 0x17, 0x2A)

    def set_bg(slide, color=NAVY):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()

    def add_header(slide, kicker: str, title: str, dark: bool = True):
        tb1 = slide.shapes.add_textbox(Inches(0.65), Inches(0.35), Inches(12.0), Inches(0.3))
        tf1 = tb1.text_frame
        tf1.margin_left = tf1.margin_top = tf1.margin_right = tf1.margin_bottom = 0
        p1 = tf1.paragraphs[0]
        p1.text = kicker.upper()
        p1.font.name = "Arial"
        p1.font.size = Pt(11)
        p1.font.bold = True
        p1.font.color.rgb = AMBER if dark else DARK_AMBER

        tb2 = slide.shapes.add_textbox(Inches(0.65), Inches(0.65), Inches(12.0), Inches(0.6))
        tf2 = tb2.text_frame
        tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
        p2 = tf2.paragraphs[0]
        p2.text = title
        p2.font.name = "Arial"
        p2.font.size = Pt(26)
        p2.font.bold = True
        p2.font.color.rgb = WHITE if dark else TEXT

    def add_notes(slide, txt: str):
        slide.notes_slide.notes_text_frame.text = txt

    def add_card(slide, x, y, w, h, fill=LIGHT, border=None):
        c = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        c.fill.solid()
        c.fill.fore_color.rgb = fill
        if border:
            c.line.color.rgb = border
            c.line.width = Pt(1.5)
        else:
            c.line.fill.background()
        return c

    def add_bullets(card, heading: str, bullets: list[str], h_size=13, b_size=15, space=12):
        tf = card.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = Inches(0.28)
        tf.margin_top = tf.margin_bottom = Inches(0.24)
        p0 = tf.paragraphs[0]
        p0.text = heading
        p0.font.name = "Arial"
        p0.font.size = Pt(h_size)
        p0.font.bold = True
        p0.font.color.rgb = BLUE
        p0.space_after = Pt(10)
        for b in bullets:
            p = tf.add_paragraph()
            p.text = f"• {b}"
            p.font.name = "Arial"
            p.font.size = Pt(b_size)
            p.font.color.rgb = TEXT
            p.space_after = Pt(space)

    # SLIDE 1: Title & Impact Snapshot
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    add_header(s1, "UCI Industrial Benchmark · Predictive Fleet Maintenance", "Scania APS Failure Prediction")

    tb_sub = s1.shapes.add_textbox(Inches(0.65), Inches(1.38), Inches(12.0), Inches(0.65))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    ps = tf_sub.paragraphs[0]
    ps.text = "Leakage-free, cost-calibrated ML triage catching 94.7% of truck Air Pressure System failures early."
    ps.font.name = "Arial"
    ps.font.size = Pt(17)
    ps.font.color.rgb = LIGHT

    kpis = [
        ("94.67%", "Failure Recall\n(355 / 375 Caught)"),
        ("13,190", "Test Total Cost\n(Random Forest @ 0.135)"),
        ("93.0%", "Cost Reduction vs.\nReactive Maintenance"),
        ("0 Leakage", "Test Set Quarantined\nUntil Final Scoring"),
    ]
    for idx, (val, lbl) in enumerate(kpis):
        kx = 0.65 + idx * 3.08
        kc = add_card(s1, kx, 2.55, 2.88, 2.5, fill=SLATE, border=AMBER)
        tfk = kc.text_frame
        tfk.word_wrap = True
        tfk.vertical_anchor = MSO_ANCHOR.MIDDLE
        tfk.margin_left = tfk.margin_right = Inches(0.2)
        pk1 = tfk.paragraphs[0]
        pk1.alignment = PP_ALIGN.CENTER
        pk1.text = val
        pk1.font.name = "Arial"
        pk1.font.size = Pt(34)
        pk1.font.bold = True
        pk1.font.color.rgb = AMBER
        pk1.space_after = Pt(8)
        pk2 = tfk.add_paragraph()
        pk2.alignment = PP_ALIGN.CENTER
        pk2.text = lbl
        pk2.font.name = "Arial"
        pk2.font.size = Pt(13)
        pk2.font.color.rgb = WHITE

    tb_ft = s1.shapes.add_textbox(Inches(0.65), Inches(6.25), Inches(12.0), Inches(0.5))
    pft = tb_ft.text_frame.paragraphs[0]
    pft.text = "Core Stack: Python 3.13  |  NumPy  |  pandas  |  Matplotlib  |  Seaborn  |  scikit-learn  |  Dataset: UCI ID 421"
    pft.font.name = "Arial"
    pft.font.size = Pt(12)
    pft.font.color.rgb = MUTED
    add_notes(s1, "Welcome. Today we present our leakage-free predictive maintenance model for heavy Scania truck Air Pressure Systems.")

    # SLIDE 2: 50:1 Breakdown Cost Problem
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, NAVY)
    add_header(s2, "01 · Problem & Business Penalty", "Why Accuracy Lies Under 50:1 Error Cost")
    c2_l = add_card(s2, 0.65, 1.5, 4.4, 5.3, fill=LIGHT)
    add_bullets(c2_l, "KEY FACTS", [
        "APS drives truck braking & gears",
        "60k train (1.67% fail) · 16k test (375 fail)",
        "False Alarm (FP) = 10 cost units",
        "Missed Failure (FN) = 500 units (50× worse)",
        "Predicting 'all healthy' = 98.33% accuracy, 187,500 test cost",
    ], b_size=14, space=14)
    add_card(s2, 5.25, 1.5, 7.43, 5.3, fill=WHITE)
    add_picture_fit(s2, CHARTS_DIR / "c6_o2.png", 5.35, 1.6, 7.23, 5.1)
    add_notes(s2, "Hook & Problem (0:00-0:40): Missing an APS failure costs 500 units vs 10 units for a check. Naive accuracy hits 98.33% while costing 500,000 in training and 187,500 on test.")

    # SLIDE 3: Leakage-Free Pipeline
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, NAVY)
    add_header(s3, "02 · Engineering Discipline", "Zero-Leakage Pipeline (170 -> 141 Features)")
    steps = [
        ("1. TEST QUARANTINE", "16,000 Test Trucks Sealed", [
            "Skip 20-line GPL CSV header",
            "Parse 'na' -> NaN safely",
            "Verify 170 numeric features",
            "Lock test set until Sec. 10",
        ]),
        ("2. TRAIN-ONLY CLEANING", "Embedded in scikit-learn Pipeline", [
            "Drop 7 sensors >70% missing",
            "Drop constant sensor cd_000",
            "Drop 21 collinear (|r| > 0.95)",
            "Median impute -> 141 features",
        ]),
        ("3. STRATIFIED VALIDATION", "80/20 Split + 5-Fold CV", [
            "48k train / 12k val (1.667% pos)",
            "StandardScaler only for LR",
            "Class weighting by default",
            "RandomizedSearchCV (PR-AUC)",
        ]),
    ]
    for i, (tag, head, blts) in enumerate(steps):
        cx = 0.65 + i * 4.1
        c = add_card(s3, cx, 1.65, 3.85, 5.05, fill=LIGHT, border=AMBER if i == 1 else None)
        add_bullets(c, f"{tag}\n{head}", blts, h_size=13, b_size=14, space=14)
    add_notes(s3, "Leakage-Free Approach (0:40-1:30): Only 5 core libraries. Test set quarantined. Pipeline drops 7 sparse, 1 constant, and 21 collinear sensors -> 141 median-imputed features.")

    # SLIDE 4: Validation Threshold Calibration
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, NAVY)
    add_header(s4, "03 · Validation Calibration Only", "Lowering Cutoff 0.50 -> 0.135 Cuts Val Cost 80%")
    c4_l = add_card(s4, 0.65, 1.5, 4.2, 5.3, fill=LIGHT, border=AMBER)
    add_bullets(c4_l, "VALIDATION WINNER", [
        "Random Forest wins PR-AUC (0.8439)",
        "Default 0.50 Val Cost: 29,370",
        "Cost-tuned t=0.135 Cost: 5,860",
        "Val recall rises 71% -> 97%",
        "Runner-up: HGB (t=0.165, 5,940)",
    ], b_size=14, space=14)
    add_card(s4, 5.05, 1.5, 7.63, 5.3, fill=WHITE)
    add_picture_fit(s4, CHARTS_DIR / "c22_o2.png", 5.15, 1.6, 7.43, 5.1)
    add_notes(s4, "On validation data alone (never touching test), Random Forest won with 5,860 cost and 0.8439 PR-AUC, locking inspection cutoff at 13.5%.")

    # SLIDE 5: Verified Test Performance & Confusion Matrices
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, NAVY)
    add_header(s5, "04 · Held-Out Test Proof (16,000 Trucks)", "Random Forest (t=0.135) Saves 93.0% vs No Model")
    c5_l = add_card(s5, 0.65, 1.5, 4.3, 5.3, fill=LIGHT)
    add_bullets(c5_l, "FINAL TEST METRICS", [
        "Total Cost: 13,190 (vs 187,500 reactive)",
        "Saves 43,180 vs default t=0.50 (56,370)",
        "Caught 355 / 375 failures (94.67% Rec)",
        "Only 20 FN · 319 FP · 15,306 TN",
        "Acc 97.88% · Prec 52.67% · F1 0.6768",
        "HGB (t=0.165): 12,340 · LR: 16,580",
    ], b_size=13.5, space=12)
    add_card(s5, 5.15, 1.5, 7.53, 5.3, fill=WHITE)
    add_picture_fit(s5, CHARTS_DIR / "c26_o0.png", 5.25, 1.58, 7.33, 5.14)
    add_notes(s5, "Verified Results (1:30-2:15): Unsealed once on 16,000 test trucks. Calibrated Random Forest cut missed failures from 112 down to 20, saving 93.0% vs reactive maintenance.")

    # SLIDE 6: Top Sensors & Live 10-Truck Triage Demo
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, NAVY)
    add_header(s6, "05 · Operational Triage & Key Signals", "Actionable Workshop Alerts + 10/10 Live Demo")
    c6_l = add_card(s6, 0.65, 1.5, 5.0, 5.3, fill=LIGHT, border=BLUE)
    add_bullets(c6_l, "LIVE TRIAGE DEMO (SEED=42)", [
        "Rule: INSPECT APS if risk >= 13.5%",
        "5/5 real failures flagged (42.6%–78.2%)",
        "5/5 healthy cleared (0.0%–3.9% risk)",
        ">95.7% of fleet stays in normal service",
        "Top signals: ck_000, aq_000, aa_000",
    ], b_size=14, space=15)
    add_card(s6, 5.85, 1.5, 6.83, 5.3, fill=WHITE)
    add_picture_fit(s6, CHARTS_DIR / "c30_o1.png", 5.95, 1.6, 6.63, 5.1)
    add_notes(s6, "In our 10-truck live demo, the winner flagged all 5 failures above 42% risk while clearing all 5 healthy trucks below 4% risk.")

    # SLIDE 7: Limitations & Next Steps
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, NAVY)
    add_header(s7, "06 · Responsible Engineering & Next Steps", "Honest Boundaries & Deployment Path")
    c7_l = add_card(s7, 0.65, 1.65, 5.8, 5.05, fill=LIGHT)
    add_bullets(c7_l, "HONEST LIMITATIONS", [
        "Decision-support prototype, not autonomous safety control",
        "Sensor IDs (ck_000, aq_000) are Scania-anonymised",
        "No timestamps/odometer IDs to test concept drift",
        "SMOTE / XGBoost / LightGBM skipped & not tested live",
    ], b_size=14, space=16)
    c7_r = add_card(s7, 6.75, 1.65, 5.93, 5.05, fill=LIGHT, border=AMBER)
    add_bullets(c7_r, "RECOMMENDED NEXT STEPS", [
        "Validate on time-ordered truck fleet telemetry",
        "Calibrate shop inspection vs breakdown costs locally",
        "Test probability calibration (Platt / isotonic)",
        "Run read-only shadow trials with fleet mechanics",
    ], b_size=14, space=16)
    add_notes(s7, "Limitations & Next Steps (2:25-3:00): Decision-support prototype only. Optional packages were skipped and not tested live. Next: temporal validation, depot cost calibration, and shadow trials.")

    prs.save(str(PPTX_PATH))
    print(f"PPTX generated: {PPTX_PATH} ({PPTX_PATH.stat().st_size:,} bytes, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build_study_pdf()
    build_concise_pptx()
