+++ 
draft = false
date = 2026-02-23T17:34:46-08:00
title = "Visualizing Social Determinants of Health at the County Level"
description = "An interactive Plotly/Dash map comparing county-level deprivation indexes with CDC health outcomes like stroke and diabetes prevalence."
abstract = "A Plotly/Dash visualizer for exploring county-level deprivation indexes next to CDC health outcomes: synchronized choropleth maps, state selectors, and hover-over details. Juxtapose the Principled Deprivation Index against stroke or diabetes prevalence without wading through spreadsheets."
slug = ""
authors = ["Hunter Mills"]
tags = ["plotly-dash", "python", "geospatial", "health-equity"]
categories = ["Data Science"]
externalLink = ""
series = ["Principled Deprivation Index"]
images = ["preview.png"]
+++

Social determinants of health (SDoH) shape outcomes just as much as clinical care, but most public-health data is hard to grok as a table or a static chart. The granular patterns that drive disparities get lost. I recently built a Plotly/Dash visualizer for the Principled Deprivation Index that lets anyone explore a suite of deprivation indexes alongside CDC-reported condition rates, all mapped to U.S. counties.

{{< app_demo site="render" url="https://pdi-visualizer.onrender.com/" title="PDI Visualizer live demo" description="Explore county deprivation indexes and health outcomes on Render" >}}

![Preview](preview.png)

## Features
* **Two synchronized choropleth maps**: Allows easier exploration
* **State Selector**: Centers viewport and normalizes colormap for greater visual variance
* **Index and Outcome Selectors**: Select different combinations to compare and contrast.
* **Hover-over details**: Yields exact values for easier reading.
* **Responsive layout**

## What Makes the “Principled Deprivation Index” Worth Mentioning?

The PDI is a composite metric that blends income, education, housing stability, adverse weather, public safety, and food access into a single score. While the code doesn’t compute it (the CSV already contains the values), the visualizer treats it exactly like any other index:

* Higher PDI → Higher deprivation (the scale is inverted compared to typical wealth indices).
* Because it’s normalized across all counties, you can spot outliers instantly: a county with a PDI of 0.85 versus the national mean of ~0.45 signals severe deprivation.

Seeing PDI side-by-side with, say, stroke_crudeprev lets you ask the right questions: “Is stroke prevalence driven by deprivation, or are there other factors at play?”

## Bottom Line

The visualizer is a bare-bones, data-driven dashboard that does one thing well: it juxtaposes county-level deprivation indexes with CDC health outcomes and keeps the two viewports in sync. It’s not a polished commercial product, but it’s a solid foundation for anyone who wants to explore SDoH patterns without wading through spreadsheets.

If you’re a public-health analyst, policy maker, or just a data nerd, fire it up, pick a state, and let the maps tell you where the biggest gaps lie. Then decide whether you need to dig deeper: maybe with a predictive model, maybe with community outreach. Either way, you’ve got a visual starting point.

Happy mapping!