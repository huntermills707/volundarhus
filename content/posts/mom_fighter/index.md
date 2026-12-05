+++ 
draft = false
date = 2024-08-26T19:49:14-08:00
title = "'My Mom Is a Fighter' A Qualitative Analysis of the Use of Combat Metaphors in ICU Clinician Notes"
seoTitle = "'My Mom Is a Fighter': Combat Metaphors in ICU Notes"
description = "A qualitative analysis of nearly 6,000 combat metaphors in ICU notes, how they frame patients and families, and what that means for clinical NLP."
abstract = "A qualitative analysis of combat metaphors in over 200,000 ICU notes. Nearly 6,000 validated metaphors fell into identity frames (patient as fighter) and process frames (fighting the ventilator). While often well-intentioned, these metaphors can disempower families, justify invasive interventions, and obscure prognostic realities. Also covers how NLP lexicons built from FrameNet can support bias detection, sentiment analysis, and real-time documentation alerts in clinical text pipelines."
slug = ""
authors = ["Hunter Mills"]
tags = ["icu", "nlp", "clinical-notes"]
categories = ["Publications"]
externalLink = ""
paper = "https://pmc.ncbi.nlm.nih.gov/articles/PMC11638541/"
+++
{{< app_demo site="paper" url="https://pmc.ncbi.nlm.nih.gov/articles/PMC11638541/" description="Published in CHEST" >}}


## Why a Study About Metaphors Belongs in a Tech-Heavy Blog
You might wonder why a paper on linguistic flair in intensive-care notes shows up on a site that usually talks algorithms and model pipelines. Fair question. The answer is that data is data, whether it's a pixel map or a paragraph of clinical prose. Turning thousands of free-text notes into structured variables is the same signal-extraction problem as any other ML work, and here the patterns have real consequences for patient care.

## The Core Finding in Plain English
We scanned over 200k ICU notes from a major academic health system, looking for any word that belongs to a “combat” frame (think fight, battle, struggle, bout). After cleaning and human validation, nearly 6,000 genuine metaphors survived. They fell into two buckets:

|Bucket|What It Looks Like|Typical Example|
|:---|:---|:---|
|Identity|The patient (or family) is cast as a fighter or warrior.|“Mom is a fighter; she’ll pull through.”|
|Process|The note describes an ongoing action: fighting for something, fighting against something, or battling inner turmoil.|“Patient is fighting the ventilator” or “Family struggles with the decision to withdraw care.”|

## Good Intentions, Bad Consequences

On the surface, calling someone a “fighter” sounds uplifting. It signals hope, resilience, and agency. But the data also reveal a darker side:
* **Disempowerment:** When the metaphor hides the grim odds (e.g., “still fighting” despite multi-organ failure), families may cling to unrealistic expectations.
* **Clinical Pressure:** “Fighting the vent” can become a tacit justification for invasive interventions, even when the likelihood of benefit is low.
* **Emotional Burden:** Internal turmoil metaphors (“struggling to diagnose”) betray clinician stress, which can seep into the patient-family dialogue.

## What This Means for Machine-Learning Practitioners

1. **Feature Engineering:** Lexicons like the one we built (derived from FrameNet) are reusable assets for downstream NLP tasks (e.g., sentiment analysis, risk stratification).
2. **Bias Detection:** Metaphor frequency could serve as a proxy for cultural or departmental bias in documentation practices.
3. **Intervention Design:** Real-time alerts could flag notes that over-use combat language, prompting clinicians to rephrase for clarity and empathy.

## Takeaway
Combat metaphors are everywhere in ICU notes, and they cut both ways. They can inspire, but they can also mislead patients, families, and clinicians. If you’re building tools that ingest clinical text, treat these metaphors as signal, not fluff. They carry real implications for care pathways and ethical decision-making.

## Next Steps

* Validate the framework on other institutions and specialties.
* Quantify how metaphor density correlates with outcomes (mortality, length of stay, family satisfaction).
* Build an NLP pipeline that surfaces metaphor use in real time, giving clinicians a chance to reflect before the note becomes part of the permanent record.
