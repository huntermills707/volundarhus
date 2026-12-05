+++ 
draft = false
date = 2021-06-11T20:42:18-08:00
title = "Impact of Different Approaches to Preparing Notes for Analysis With Natural Language Processing on the Performance of Prediction Models in Intensive Care"
seoTitle = "Clinical Note Preprocessing for ICU Prediction Models"
description = "How text preprocessing affects ICU mortality prediction: TF-IDF beat raw, cleaned, and stemmed notes across logistic regression, NNs, and random forests."
abstract = "This study evaluates how text-preprocessing choices affect ICU mortality-prediction performance. Testing raw, cleaned, stemmed, TF-IDF, and n-gram pipelines across logistic regression, neural networks, and random forests, TF-IDF consistently delivered the highest AUROC gains. The advantage persisted across all three algorithm families, suggesting the benefit stems from representation rather than architecture. The practical recommendation: adopt at least cleaning plus TF-IDF (optionally with n-grams) as a computationally cheap but effective baseline for clinical note modeling."
slug = ""
authors = ["Hunter Mills"]
tags = ["icu", "nlp", "machine-learning", "clinical-notes"]
categories = ["Publications"]
externalLink = ""
enableDisqus = false
paper = "https://pubmed.ncbi.nlm.nih.gov/34136824/"
+++
{{< app_demo site="paper" url="https://pubmed.ncbi.nlm.nih.gov/34136824/" description="Abstract via PubMed" >}}
## Why This Matters
Predictive models built on intensive-care unit (ICU) clinical notes are increasingly used to forecast patient mortality. But the pre-processing of those free-text notes (cleaning, tokenizing, stemming, TF-IDF weighting, n-gram creation, etc.) is usually treated as a routine step. This study asks a simple question: does the choice of note-preparation strategy actually matter for model performance?

## Core Objectives

1. Evaluate several common text-pre-processing pipelines (raw, cleaned, stemmed, TF-IDF, n-grams).
2. Quantify their impact on the discriminative ability (AUROC) of mortality-prediction models.
3. Test robustness across three algorithm families: penalized logistic regression, feed-forward neural networks, and random-forest classifiers.


## Data & Experimental Design
* **Cohort:** Adult ICU admissions from the University of California, San Francisco (UCSF), and externally validated on Beth Israel Deaconess Medical Center (BIDMC).
* **Outcome:** In-hospital mortality.
* **Features:** Unstructured clinical note text (e.g., progress notes, discharge summaries).
* **Pre-processing variants:**
  * Raw text (no processing)
  * Cleaned text (removing PHI, punctuation, stop-words)
  * Stemming (Porter stemmer)
  * TF-IDF vectorization
  * N-gram generation (bi-/tri-grams).
* **Model training:** 10-fold cross-validation on the UCSF dataset.
* **Evaluation metric:** Area Under the Receiver Operating Characteristic curve (AUROC).

## Key Findings
AUROC of models trained on UCSF and validated on BIDMC.
|Pre-processing (Stacked) |Logistic-Regression AUROC|Neural-Network AUROC|Random-Forest AUROC
|:---|:---|:---|:---|
Raw text|0.72|0.76|0.67
Cleaned text|0.75|0.78|0.68
Stemming|0.77|0.80|0.71
TF-IDF|0.83|0.81|0.79
N-grams|0.80|0.78|0.77

Takeaway: TF-IDF vectorization consistently yielded the highest AUROC improvement across all three model families.

## Interpretation
TF-IDF works here because weighted term frequencies capture both term importance and sparsity, which helps linear models and tree-based ensembles alike. The gain held across penalized logistic regression, deep neural nets, and random forests, so the benefit comes from the input representation, not the architecture. In practice: if your pipeline consumes clinical notes, run at least a cleaning step followed by TF-IDF (optionally with bi-/tri-grams) before the data hits the model.


## Limitations & Future Directions

* **Trained on single-center data:** Results are derived from UCSF ICU records; external validation on other hospitals is needed to confirm generalizability.
* **Scope of outcomes:** The study focused solely on mortality; other clinically relevant predictions (e.g., length of stay, sepsis onset) may respond differently to preprocessing choices.

## Bottom Line for Practitioners
If you’re building a predictive model that ingests free-text ICU notes, don’t settle for "just clean the text." Use TF-IDF (with optional n-grams) as your baseline preprocessing pipeline. It gives a measurable AUROC lift across all three algorithm families and costs almost nothing compared to deep contextual embeddings.

