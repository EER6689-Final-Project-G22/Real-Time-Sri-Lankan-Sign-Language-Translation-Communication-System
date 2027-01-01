# SignBridge SLSL – Real-Time Sri Lankan Sign Language ⇄ Sinhala

EER6689 Final Project (Software Engineering), Open University of Sri Lanka.

A browser application for a government service counter:

| Direction | Who | Pipeline |
|---|---|---|
| **SLSL → Sinhala** | Deaf visitor signs to the webcam | webcam → MediaPipe hands + pose + face → 220 features per frame → sequence model → Sinhala text (+ speech) |
| **Sinhala → SLSL** | Officer types Sinhala | preprocessing → LaBSE embedding → cosine retrieval (top-3) → negation/number/threshold checks → approved phrase → real SSL400 sign video |

The repository also contains `signbridge/` (Flutter UI, not connected yet) and
`signbridge-api/` (content/sync backend). This README covers the Python prototype
in the repository root.

---

## 1. Quick start (Windows 11)

```bat
run.bat
```

`run.bat` creates the virtual environment, installs the requirements, checks the
dataset, extracts landmarks and trains (only when no model exists yet), then
starts the server. Open **http://localhost:8000/app**.

Manual steps (same thing):

```bat
REM 1. Virtual environment. NOTE: the project folder name contains "–", which
REM    breaks "python -m venv" inside it, so create it at a plain path:
python -m venv %USERPROFILE%\.venvs\slsl
%USERPROFILE%\.venvs\slsl\Scripts\activate

REM 2. Dependencies
pip install -r requirements.txt

REM 3. Configure the dataset path
copy .env.example .env        &  REM then edit DATASET_PATH

REM 4. Prepare the selected dataset classes
python -m scripts.inspect_dataset --select &  REM shows classes, writes data/selected_signs.json
python -m scripts.prepare_dataset         &  REM landmarks + sign videos (about 15 min)

REM 5. Train + evaluate the recognition model
python -m scripts.train_selected

REM 6. (optional) Evaluate the Sinhala RAG
python -m slsl.rag.evaluate

REM 7. Start the application
python -m uvicorn main:app --host 0.0.0.0 --port 8000
REM    -> http://localhost:8000/app     (API docs: http://localhost:8000/docs)
```

## 2. Dataset

**SSL400 Dynamic Sri Lankan Sign Language Dataset** (Y. Abhishek et al., Informatics
Institute of Technology), Kaggle:
<https://www.kaggle.com/datasets/yohanabhishek/ssl400-dynamic-sri-lankan-sign-language-dataset>
(licence CC BY-NC-SA 4.0, 1.4 GB zip). The dataset itself is **not** stored in Git.

1. Download the zip from Kaggle (Download button, or
   `curl -L -o ssl400.zip https://www.kaggle.com/api/v1/datasets/download/yohanabhishek/ssl400-dynamic-sri-lankan-sign-language-dataset`).
2. Extract the folder **`Dataset - Original`** to a path **without special characters**,
   e.g. `D:\SLSL-Data\SSL400\Dataset - Original`. (OpenCV on Windows cannot open
   video files whose path contains non-ASCII characters such as "–".)
3. Set `DATASET_PATH` in `.env` to that folder.

Structure: `Dataset - Original/<Category>/<Sign>/<Sign>_<NNN>.mp4|.mov` —
4,236 videos, 383 signs, 16 categories. Every clip is 10 fps × 32 frames (3.2 s),
512×512. The zip also has `Dataset - MP - VID` and `Dataset - MP - CSV`
(the authors' MediaPipe renderings); they are not used, because the app extracts its own
landmarks with the same code it uses live. **SSL400 has no signer IDs and no official split.**

### Selected classes (28)

Rule: signs useful at a service counter with **≥ 20 videos each** (`scripts/inspect_dataset.py --select`).
See `data/selected_signs.json` and `artifacts/reports/dataset_summary.json`.

Thank you, Hello, Good, House, You, Money, Write, Today, Tell, Come, Hour, See, Go, Meet,
Help, I, Mother, Time, Monday, Day, Shop, Location, Fever, Cough, Telephone, Alright, Drink, Eat.

1,104 videos → **1,020 usable** (84 dropped: MediaPipe found hands in < 4 frames, mostly
signers far from the camera). Mean 21.5 frames with hands per video. Plus 178 videos of 30 other
classes, used only to test "unknown sign" rejection.

## 3. AI architecture

### A. SLSL recognition

```
webcam (10 fps) ──► MediaPipe Hand + Pose + Face landmarkers (per frame)
                    ├─ hands 130: 2 × (wrist x,y + 21 points relative to the wrist, scaled to hand size)
                    ├─ body   38: 17 upper-body points relative to the shoulders + wrists vs nose
                    └─ face   52: blendshape scores (facial expression)
                ──► frames with hands = one sign (timed 3.2 s capture, or until hands drop)
                ──► sequence → 16 resampled steps + motion (frame differences, wrist speed)
                ──► model → probabilities ──► top-5 + confidence
                ──► confidence ≥ calibrated threshold ? Sinhala phrase : "uncertain"
```

* **Same code for training and live use** (`slsl/recognition/features.py`), so features match.
* **Models compared** (`slsl/recognition/models.py`): ExtraTrees (randomised decision-tree ensemble on the
  fixed-length sequence vector) and a 2-direction **GRU** recurrent network on the resampled
  sequence. Each is tried with *hands-only* and *holistic* features; the best on the
  **validation** split is kept. CNN-LSTM/3D-CNN on pixels were not used: they need far more
  data and a GPU; landmarks already remove background, clothing and lighting.
* **Augmentation (training only):** left-right mirror (done on the features: swap hands, negate x,
  swap left/right body and face values), random start/end crop, small jitter.
* **Unknown / low confidence:** the threshold is calibrated on validation so that accepted
  answers reach 90 % precision. Below it the app says "not sure" and shows the top-5 – it
  never shows a guess as a result. Rejection is also tested on 30 sign classes the model has
  never seen.
* **Evaluation without leakage:** one video = one sample; split by video into
  train/validation/test (64/16/20, stratified, seed 1). Because SSL400 has no signer IDs,
  an extra **cross-session** test groups videos into approximate recording sessions
  (first-frame similarity) and holds out whole sessions.

### B. Sinhala → SLSL (RAG)

```
Sinhala text ─► preprocess (NFC, punctuation, spaces; keeps ZWJ for ්‍ය / ්‍ර)
             ─► LaBSE sentence embedding (cached index of all approved phrases + alternatives)
             ─► cosine similarity ─► best score per concept ─► top-3
             ─► validation: similarity thresholds · negation (එපා, නැහැ, බැහැ, නො-…)
                            · numbers (2, දෙකක්, පන්සියයයි …) · video exists?
             ─► optional Claude re-rank (picks one retrieved ID or NONE; never writes text)
             ─► match → play video   |   uncertain → officer confirms   |   no match
```

* **Knowledge base:** `slsl/rag/knowledge_base/concepts.json` – 48 approved concepts, each with the approved Sinhala
  phrase, alternative expressions, English gloss, SSL400 category and video file. Only these
  phrases and their real dataset videos can ever be shown.
* **"Generation" is constrained:** the output is always one approved entry; with
  `ANTHROPIC_API_KEY` set, Claude only chooses among retrieved IDs (`RAG_USE_LLM=off` disables it).
  Everything works offline without it.

## 4. Results (real runs on this machine)

### Recognition (28 classes, 204 held-out test videos)

| Model | Features | Validation acc. | Test acc. | Top-5 | Macro F1 |
|---|---|---|---|---|---|
| ExtraTrees | hands | 74.4 % | 78.4 % | 95.1 % | 0.739 |
| ExtraTrees | holistic | 81.7 % | 82.8 % | 98.0 % | 0.803 |
| GRU | hands | 87.2 % | 85.8 % | 94.6 % | 0.839 |
| **GRU (selected)** | **holistic** | **91.5 %** | **86.3 %** | **96.6 %** | **0.848** |

* Macro precision 0.87, recall 0.85. Weakest classes: Telephone (F1 0.50) and I (0.55).
  Per-class table + confusion matrix: `artifacts/reports/recognition_evaluation.json`,
  `confusion_matrix.png`, and the app's **Model & Evaluation** page.
* **Confidence threshold 0.66** (Youden J on validation + 15 unseen classes): answers 69.6 % of test
  signs with **100 % precision**; **94.4 %** of signs from 15 *other* unseen classes are refused.
* **Cross-session** (whole approximate recording sessions held out, 5 folds): **73.4 %** top-1,
  87.8 % top-5. This is the more realistic estimate for a new person/room.
* End-to-end over HTTP (frames → JPEG → API → prediction) on held-out videos: 11/12 correct.

### Sinhala → SLSL RAG (`slsl/rag/knowledge_base/rag_eval.json`: 71 sentences, dev/test halves)

LaBSE vs multilingual-E5-small (thresholds tuned on dev, reported on test):

| Metric (test half, 35 sentences) | LaBSE (selected) | E5-small |
|---|---|---|
| Retrieval top-1 / top-3 | 96.4 % / 100 % | 92.9 % / 100 % |
| No-match accuracy (negation, out of domain) | **85.7 %** | 0 % |
| Wrong automatic video | **0** | 4 |
| Safe outcomes | 91.4 % | 74.3 % |
| Mean top-1 similarity, positive / no-match | 0.733 / 0.608 | 0.895 / 0.871 |

E5 gives almost the same high score to every sentence, so it cannot separate "match" from
"no match". LaBSE thresholds: match ≥ 0.68, uncertain ≥ 0.52.

## 5. Web application

`http://localhost:8000/app`

* **Dashboard** – both directions, system status, recent conversation, clear.
* **SLSL → සිංහල** – live webcam, start/stop, timed or continuous capture, mirror option,
  status, recognised Sinhala text, confidence, top-5 (click to choose), text-to-speech, clear.
* **සිංහල → SLSL** – Sinhala input, translate, example phrases, RAG status, top-3 with
  similarity and rejection reasons, matched concept, sign video player, vocabulary list, clear.
* **Model & Evaluation** – the saved training and RAG reports (nothing is hard-coded).

Text-to-speech uses the browser's speech engine. Windows has no Sinhala voice by default;
the app says so instead of reading it wrongly.

## 6. API (`/docs` for details)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | service status (model loaded, RAG ready, dataset, videos) |
| GET | `/api/dataset` | dataset path, selected classes, processing summary |
| GET | `/api/model` | trained model information and test metrics |
| GET | `/api/evaluation` | recognition + RAG evaluation reports |
| GET | `/api/vocabulary` | approved concepts with video URLs |
| GET | `/api/vocabulary/{id}/video` | one concept's sign video |
| POST | `/api/recognition/landmarks` | one JPEG frame → 220 features (or no hand) |
| POST | `/api/recognition/predict` | frames of one sign → result, confidence, top-5 |
| POST | `/api/rag/query` | Sinhala text → status, top-3, best phrase, video |
| GET | `/api/rag/examples` | example sentences |
| GET | `/videos/<file>` | sign video files |

## 7. Project structure

```
main.py                         FastAPI entry point (/app, /api, /videos)
run.bat  requirements.txt  .env.example  README.md

slsl/                           application package
├── config.py                   all settings (.env / environment variables)
├── api.py                      HTTP routes
├── rag/                        Sinhala → SLSL (everything RAG lives here)
│   ├── service.py              RAG service: LaBSE retrieval, top-3, negation/number checks, Claude re-rank
│   ├── knowledge.py            knowledge base loader
│   ├── videos.py               sign video lookup + conversion to browser MP4
│   ├── evaluate.py             RAG evaluation   (python -m slsl.rag.evaluate [--compare|--tune])
│   └── knowledge_base/
│       ├── concepts.json       48 approved concepts (Sinhala phrase + sign video)
│       └── rag_eval.json       71 labelled Sinhala test sentences (dev/test)
└── recognition/                SLSL → Sinhala
    ├── service.py              prediction, top-5, threshold
    ├── features.py             MediaPipe frame features (training = live)
    ├── dataset.py              SSL400 indexing, extraction, storage, augmentation
    └── models.py               ExtraTrees and GRU sequence classifiers

scripts/                        command-line pipeline (run from the project root)
├── inspect_dataset.py          python -m scripts.inspect_dataset --select
├── prepare_dataset.py          python -m scripts.prepare_dataset
└── train_selected.py           python -m scripts.train_selected

web/                            index.html, app.css, app.js
assets/mediapipe/               hand / pose / face landmarker .task models
data/                           selected_signs.json, processed/ (generated), sign_videos/
artifacts/                      models/ (trained model), reports/, cache/ (generated)
prototype/                      the original v1 prototype (see below)
signbridge/  signbridge-api/    Flutter app and its API (unchanged)
```

**Older prototype:** `prototype/` holds the original files (`app.py`, `app_all.py` with
`/teach`, its own `rag.py`, `train*.py`, `extract_*.py`, `body.py`, `*.html`, `landmarks.csv`,
`model*.joblib`). Only their paths to the shared files (concepts.json, sign videos,
.task models) were updated. Start it with `run.bat legacy` (port 8001), which runs it from
inside `prototype/`. The new system reuses `prototype/extract_landmarks.py` and
`prototype/train_utils.py`.

## 8. Limitations

* **No signer IDs in SSL400.** The random split can put the same person in train and test;
  the cross-session score (73 %) is the more honest number. Real users will differ more.
* **Small data:** 20–100 videos per class. Telephone, I, Eat and Go are often confused.
* **Unknown signs are refused 94 %, not 100 %.** Below the threshold the app shows "not sure" and the top-5.
* **Speed:** about 85 ms per frame on CPU (hands + pose + face). That's why timed capture is the default;
  continuous mode lags on slow PCs.
* **Not tested with a live human signer on a webcam.** It was tested with real dataset clips used as a fake camera in Chromium.
* **RAG:** colloquial spellings (ඉස්පිරිතාලෙට), some polite forms ("කරුණාකර මෙතන නවතින්න") and
  sentences where one word dominates ("අද වැස්ස වගේ" → Today, uncertain) still fail. The
  negation/number rules are word lists, not a parser. Numbers are never auto-played.
* **TTS:** Windows has no Sinhala voice by default.
* **Only 48 approved phrases** (single signs). Sentences are not translated into sign sequences.
* The final model was trained once. The later re-run with the new calibration reproduced the same
  model and validation numbers (fixed seeds); only the threshold was replaced by the calibrated 0.66.
