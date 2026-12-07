# Survey maps — water quality along a river, with Gaussian-process interpolation

A static website: no server code, no build step. Open `index.html` from any web
host and it reads `data/experiments.json` and the survey CSVs beside it.

- **Map:** satellite imagery (Esri World Imagery) or OpenStreetMap, via Leaflet 1.9.4.
- **Interpolate off:** every reading is a dot, coloured on a plasma scale.
- **Interpolate on:** a Gaussian process is fitted in the visitor's browser
  (a Web Worker) and predicts the value across the channel around the boat track.
  The **Uncertainty** view shows the model's ±1σ.
- **Prev Exp / Next Exp**, **River**, **Parameter**, **Download Data** (the run as CSV),
  **Download prediction grid** (lat, lon, mean, std).
- **Open files…** lets anyone view their own CSV or the Pi's `wq_spool.jsonl`
  without uploading it anywhere.

The three surveys in `data/` are **simulated** on an approximate track along the
Ganga at Varanasi. Replace them with real runs.

## Deploy

Any static host works. Two common ones:

**GitHub Pages**
```bash
cd wqmaps
git init && git add . && git commit -m "Survey maps"
git branch -M main
git remote add origin https://github.com/<you>/wq-survey-maps.git
git push -u origin main
# GitHub → repo → Settings → Pages → Source: "Deploy from a branch", main, / (root)
```
Live at `https://<you>.github.io/wq-survey-maps/` a minute later.

**Netlify:** drag the `wqmaps` folder onto app.netlify.com/drop.

**On the Pi** (same folder, served beside `pi_server.py`):
```bash
cd ~/wqmaps && python3 -m http.server 8080
```
Satellite tiles need internet. With no internet the readings and the
interpolation still draw on a plain background.

Opening `index.html` straight from disk (`file://`) can't read `data/`. Use a web
server, or use **Open files…**.

## Adding a survey

1. Save the run as CSV in `data/`:
   ```
   time,lat,lon,temp_c,ph,do_mg_l,turbidity_ntu,ec_us_cm
   2026-01-14T09:10:00+05:30,25.277869,83.006589,19.03,7.86,8.19,35.8,386
   ```
   `time` is optional. Any extra numeric column becomes a parameter.
2. Add an entry to `data/experiments.json`:
   ```json
   {"id": "yamuna-delhi-2026-04-02", "river": "River Yamuna", "place": "Delhi",
    "date": "2026-04-02", "file": "data/yamuna-delhi-2026-04-02.csv"}
   ```
   `river` fills the River list; Prev/Next step through runs of the chosen river.
   The `id` (letters, digits, hyphens) is also the page's bookmark, e.g. `…/#yamuna-delhi-2026-04-02`.
3. Labels and units for column names live under `"parameters"` in the same file.

A Pi log can be listed directly: `"file": "data/wq_spool.jsonl"`. Readings without
a position are placed by time against GPS records within 2 minutes.

`tools/make_sample_data.py` regenerates the sample files.

## The Gaussian process

For the chosen run and parameter:

- Positions become metres east/north of the run's centre. Up to 400 readings,
  evenly spaced along the run, are used for training.
- Values are standardised. Kernel: `k(a,b) = exp(-|a-b|² / 2ℓ²) + σn²·δ`.
- ℓ (15 m … 1.9 km, steps of √2) and σn² (0.003 … 0.3) are chosen by maximising
  the log marginal likelihood over that grid (Cholesky, exact).
- Prediction: the posterior mean and latent standard deviation on a grid of cells
  lying within the **channel half-width** of the track (sized to stay under ~7000 cells).
- "Fade where the model is unsure" lowers opacity as σ grows.

The implementation matches scikit-learn's `GaussianProcessRegressor` (same kernel,
fixed hyper-parameters) to 8 significant figures in mean, σ and log marginal likelihood.

**Limits worth knowing.** The kernel is isotropic: it does not know that water
mixes faster along the river than across it. Cells far from any reading show the
model's prior guess, which the uncertainty view makes visible. A single boat pass
gives little information across the channel, so read cross-channel structure
with care.
