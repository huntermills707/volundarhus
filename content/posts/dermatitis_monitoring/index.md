+++ 
draft = false
date = 2025-09-29T20:22:40-08:00
title = "Monitoring atopic dermatitis using mobile-app based photography and surveys"
seoTitle = "Remote Atopic Dermatitis Monitoring with a Mobile App"
description = "Smartphone photos and surveys tracked atopic dermatitis remotely, with app-vs-clinician EASI agreement above 0.90 and 97.6% photo compliance."
abstract = "A summary of a mobile-app study for atopic dermatitis remote monitoring. Twenty-eight volunteers completed an eight-week hybrid trial using smartphone photos, patient-reported outcomes, and Apple Watch data. Intraclass correlation coefficients between app and clinician-assessed EASI scores exceeded 0.90, with 97.6% photo compliance. The post discusses what worked (blur detection, phone check-ins) and what did not (voice diary, watch irritation), and argues that well-engineered remote photography can reduce trial costs and expand geographic reach."
slug = ""
authors = ["Hunter Mills"]
tags = ["dermatology", "mobile-health"]
categories = ["Publications"]
externalLink = ""
paper = "https://www.tandfonline.com/doi/full/10.1080/09546634.2025.2555983"
+++
{{< app_demo site="paper" url="https://www.tandfonline.com/doi/full/10.1080/09546634.2025.2555983" description="Published in the Journal of Dermatological Treatment" >}}

## Why we built SkinTracker
Clinical trials for atopic dermatitis (AD) still rely on in-person visits, which drive up costs, limit geographic diversity, and create barriers for patients who can’t easily travel. Our goal was simple: test whether a smartphone-based app could capture disease severity as reliably as a clinician-examined photograph or a DSLR-grade image, while keeping participants engaged over an eight-week hybrid study.


## Study design in a nutshell
|Item|Details|
|:---|:---|
|Population|28 volunteers (18 with physician-diagnosed AD, 10 healthy controls)|
|Duration|8 weeks (baseline + week 8 in-clinic visits; bi-weekly remote tasks)|
|Assessments| Eczema Area Severity Index (EASI), Investigator Global Assessment (IGA), Patient-reported outcomes (POEM, NRS itch)|
|Data capture|Mobile-app photos (34 standardized poses per session), DSLR photos (baseline & week 8), Apple Watch activity & sleep data|
|Compliance checks|Bi-weekly phone check-ins, push notifications, auto-quality detection on the app|

## Key quantitative findings

* **Agreement between modalities:** Intraclass correlation coefficients (ICCs) for the primary scores were excellent:
	* EASI ICCs ranged from 0.90–0.97 (app vs. in-person, app vs. DSLR).
	* IGA ICCs ranged from 0.88–0.94.
* **Component-level performance:** The four EASI sub-domains (erythema, edema/papulation, excoriation, lichenification) showed moderate-to-good agreement (ICCs ≈ 0.50 – 0.83).
* **Participant compliance:** 97.6% of scheduled photo tasks were completed; >95% of POEM and itch surveys were submitted.
* **User satisfaction:** On a 1-7 Likert scale, the convenience of the app versus an all-in-person protocol scored a mean of 6.7 (SD = 0.5).

## What worked (and what didn’t)
#### What worked
* Automatic blur/dark detection forced participants to retake unusable images, keeping data quality high.
* Bi-weekly phone check-ins were repeatedly cited as the biggest motivator for adherence. Human contact beats push notifications alone.

#### What fell short
* The voice-diary feature lacked prompts, so participants rarely used it.
* Apple Watch bands caused skin irritation for a subset of AD patients, highlighting the need for hypoallergenic accessories in future protocols.

## Limitations

* **Sample size:** Only 18 AD patients; statistical power is modest and the confidence intervals around ICCs are relatively wide.
* **Demographic skew:** Median age ~34 years; younger, tech-savvy participants may over-represent compliance compared with older or less digitally literate populations.
* **Device lock-in:** All participants needed an iPhone (the app currently runs only on iOS). This excludes Android-only users and amplifies the “digital divide” we already warned about.

#### Implications for remote dermatology research

The data show that a well-engineered mobile-photography workflow can deliver clinically acceptable severity scores. For sponsors, this means:

1. **Cost reduction:** Fewer in-clinic visits translate directly into lower travel reimbursements and staff time.
2. **Broader reach:** With proper device provisioning (e.g., loaner phones, cross-platform apps), trials could tap under-represented communities that are traditionally excluded by geography.
3. **Hybrid designs:** Even with perfect remote data, occasional in-person checkpoints remain valuable for safety monitoring and calibration.

## Next steps

* Expand the app to Android and web interfaces.
* Integrate a structured voice-diary prompt library.
* Conduct a larger, multisite validation that deliberately oversamples older adults and non-English speakers.
