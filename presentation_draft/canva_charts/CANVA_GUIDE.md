# Morgan Stanley PPNR charts for Canva

Use the **slides** folder for complete 1920 × 1080 slides. Use **transparent** for chart-only PNGs when keeping your own Canva headings and slide numbers. The PNGs are ready to place as images. The slide titles and takeaway lines can be copied from the full-slide versions if you want them as separate Canva text.

The colors were sampled from your export. The presentation uses warm ivory `#FAF7F0`, dark brown `#331B0D`, olive `#8C7753`, and sand `#E3CAAB`. The benchmark lines use the lighter `#A39275` from the methodology slide. Align titles and figures to the same left margin as slide 4, approximately 6% of the slide width.

## Suggested order

| Chart | Where it fits | What to say |
|---|---|---|
| **01 Rate cycles** | After the data and model-search slides | Show the earlier hiking cycle and the sharper 2022–23 episode. Shading marks the later forecast starts, and their targets extend into the hikes. |
| **02 Component benchmarks** | When explaining the hybrid choice | For the illustrated model, interest expense and net interest had higher MAPE than repeating their last values. The two compact non-interest forecasts had a small edge. |
| **03 Hybrid training** | Before opening the holdout | The hybrid gained on the later seven origins. The advantage was small across all 20 origins. |
| **04 Hybrid holdout** | Main validation slide | The hybrid fell below actual PPNR as revenue rebounded. The right panel shows six individual paths, one each for lengths 9 through 4. |
| **05 Holdout components** | Immediately after 04 | Non-interest income was the larger miss. Higher actual non-interest expense offset part of the revenue surprise. |
| **06 Fed stress paths** | Introduce the 2026 scenario exercise | The split trading, fees and costs model projects $33.84bn baseline and $28.54bn severe over nine quarters. The Fed publishes the severe total. |
| **07 Fed PPNR gap** | After 06 | The net-interest gap dominates. The higher supervisory expense projection offsets part of the difference in revenue. |
| **08 GDP-gap revenue** | Research appendix | The GDP-gap variant improved non-interest income MAPE across all 20 starts. The later-seven mean was nearly identical to the eight-quarter blend. |
| **09 Archived-input challenger** | Research appendix | The newer model reached 19.16% on training. Its later-start quarter-nine error is 28.54%. Its holdout score is pending. |
| **10 Stress drivers** | Stress research appendix | This is the newer model’s sensitivity to adding scenario links, separate from the split model on charts 06–07. The result depends heavily on how credit enters the forecast. |

For a short presentation, use **01, 02, 04, 06 and 07**. Keep **03** if the audience wants to see why the hybrid advanced from training to the holdout, and **05** if you want to explain the holdout miss.

## Check slide 4 before presenting

The template currently says **64 quarterly observations, 2009 Q1–2024 Q4**. The training and holdout charts use **62 training quarters, 2009 Q1–2024 Q2**, followed by **nine holdout quarters, 2024 Q3–2026 Q3**. Label the 64-quarter figure with the specific dataset it describes if you need to retain it.

## Sources in the project

- **01** — `data_splits/training_macro/FEDFUNDS_2017_2024Q2_monthly.csv`.
- **02–03** — `results/ppnr_component_repeat_training`, component comparison and assembled forecasts.
- **04–05** — `results/ppnr_repeat_interest_holdout`, saved forecasts and path scores.
- **06–07** — `results/ppnr_fed_2026`, quarterly paths and comparison with [Fed Table A.20](https://www.federalreserve.gov/publications/files/2026-dfast-results-20260624.pdf).
- **08** — `results/ppnr_frozen_nir_gdp_gap/forecasts.csv`.
- **09–10** — `research_training_20261122/followup`, archived-control forecasts and scenario channel contributions.

Rebuild the images from the project root with `Rscript --vanilla presentation_draft/canva_charts/render_canva_charts.R`.
