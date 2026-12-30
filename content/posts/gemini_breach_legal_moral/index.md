+++
author = 'Hunter Mills'
categories = ['Machine Learning', 'Technology Policy']
date = '2026-12-30'
description = "Google's Gemini code theft raises an uncomfortable question: when training can be fair use even though acquiring the data is infringement, how should we judge a breach of the model itself?"
draft = false
tags = ['gemini', 'ai-security', 'copyright', 'fair-use', 'training-data']
title = "Google's Gemini Breach: Illegal Does Not Settle the Moral Question"
+++

Over Christmas, someone broke into a Google cloud testing environment and copied code associated with two Gemini models. The intrusion was illegal. I am not personally shedding any tears over it.

Those two statements are easy to make together. They become more interesting when placed next to the AI industry's long-running fight over training data. Labs have built enormously valuable models by ingesting human expression at planetary scale, sometimes from sources their own lawyers should have flagged immediately. Now one of those labs is the party complaining that its valuable digital assets were taken without permission.

The situations are not legally identical. They are morally adjacent.

## What actually happened

According to [Google's disclosure](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/) and [Alphabet's SEC filing](https://www.sec.gov/Archives/edgar/data/1652044/000165204426000091/goog-20261224.htm), an attacker exploited a vulnerability involving an employee credential on December 24 and 25, entered a standalone testing environment, and obtained copies of code from versions of **Gemini 4 Hydrogen** and **Gemini 4 Carbon**.

Google says it blocked the attacker's access and found no signs of model tampering, insider involvement, unauthorized access to customer or training data, or access to unreleased next-generation models. Those are the company's findings so far, and the investigation is ongoing.

The confirmed theft concerns **code**. Code is the software that defines, trains, serves, or surrounds a model. The **weights** are the learned numerical parameters that give a trained model its behavior. Code without weights generally does not let someone recreate the model's capabilities. Weights are usually the larger and more consequential prize.

Google has not said whether weights were included. [Reuters](https://www.nbcnews.com/tech/tech-news/google-says-hacker-stole-code-two-gemini-ai-models-data-breach-rcna616960) and [CyberScoop](https://cyberscoop.com/google-sec-disclosure-gemini-4-carbon-hydrogen-code-theft-breach/) both noted that omission. A supposed 5.02 TB torrent called `gemini-5p1-rev27-carbon` began circulating through an X screenshot and [a 4chan thread](https://boards.4chan.org/g/thread/110735078/lmg-local-models-general), but a filename and a directory listing are not authentication. I have seen no credible technical analysis establishing that this torrent contains Gemini weights, Gemini code, or anything connected to the breach.

So the responsible summary is boring but clear: **a real intrusion and code theft occurred; a public weights leak remains unverified.**

## Google was already part of the training-data fight

The breach landed after years of controversy over what AI companies used to build their models.

Google's own [Gemini 1 technical report](https://arxiv.org/html/2312.11805v4) says its pretraining data included "web documents, books, and code." Google also offers publishers [Google-Extended](https://blog.google/innovation-and-ai/products/an-update-on-web-publisher-controls/), a `robots.txt` control for keeping their content from improving Bard, Gemini, and related models. Web-scale ingestion is therefore not a rumor. Whether particular uses were authorized is a different question.

The December 2025 [Carreyrou complaint](https://chatgptiseatingtheworld.com/wp-content/uploads/2025/12/COMPLAINT-Carreyrou_et_al_v_Anthropic_et_al_Complaint_1766445680.pdf) names Google alongside OpenAI, Meta, Anthropic, xAI, and Perplexity. It alleges that Gemini and Imagen relied on datasets incorporating Z-Library and OceanofPDF, and that Google's C4 web dataset contained material scraped from Z-Library.

In July 2026, Hachette, Cengage, Elsevier, and author Scott Turow brought [another set of allegations](https://publishers.org/news/publishers-and-authors-file-class-action-lawsuit-against-google-for-willful-copyright-infringement-to-develop-gemini-ai-models/): that Google trained Gemini on works obtained through Google Books, Play Books, and Scholar beyond their permitted uses, as well as unauthorized web scrapes involving pirate sources and paywalled material.

These are allegations, not adjudicated facts. The public evidence that Google itself ran torrent downloads is also less concrete than the records that emerged in Meta's litigation. But Google is plainly part of the same argument: who gets to turn other people's work into a commercial model, under what conditions, and with how much consent?

Open-source developers have a parallel grievance. The Software Freedom Conservancy's [Give Up GitHub campaign](https://sfconservancy.org/blog/2022/jun/30/give-up-github-launch/) argued that Copilot absorbed free and open-source software into a commercial product while treating license obligations as somebody else's problem. It asked why, if training on any code regardless of its license was permissible, Microsoft's own Windows and Office code was not in the training set. Its accusation was that GitHub valued its own intellectual property more highly than the FOSS it exploited.

Individual developers used equally blunt language. After Copilot produced code closely matching Tim Davis's LGPL-licensed work without attribution, System76 engineer Jeremy Soller called it ["illegal source code laundering, automated by GitHub"](https://www.devclass.com/ai-ml/2022/10/17/github-copilot-under-fire-as-dev-claims-it-emits-large-chunks-of-my-copyrighted-code/1621842). That captures why parts of the open-source community felt swindled: they shared code under specific licenses, then watched it get swallowed into a proprietary model as though "public" meant "license-free."

## Fair use is a legal conclusion, not a moral blessing

My expectation is that **LLM training will most often ultimately be treated as fair use in the United States**, particularly when a model does not reproduce meaningful portions of the underlying works and the plaintiffs cannot demonstrate market substitution. That is a prediction, not a statement of settled nationwide law.

Two influential district-court decisions point in that direction:

- In [*Bartz v. Anthropic*](https://www.courtlistener.com/docket/69058235/231/bartz-v-anthropic-pbc/), Judge William Alsup called training on books "exceedingly transformative" and held that the training use was fair use.
- In [*Kadrey v. Meta*](https://www.copyright.gov/fair-use/summaries/Kadrey-v-Meta-Platforms-Inc-788-F-Supp-3d-1028-ND-Cal-2025.pdf), the question expressly included training on books obtained from shadow libraries. The court still granted Meta summary judgment on fair use for the named plaintiffs on the record before it.

That second point surprises people. **Fair use for training does not necessarily certify that the source material was lawfully obtained.** Acquisition and subsequent use can be separate legal questions.

*Bartz* makes that distinction especially clear. The court rejected fair use for Anthropic's downloading and retention of millions of pirated books to build a permanent, general-purpose central library. Training could be transformative while building the underlying pirate library remained infringing. *Kadrey* and *Bartz* do not draw identical boundaries around every download, so neither should be compressed into "piracy is fine if training comes afterward." The narrower lesson is that fair use is not a certificate of lawful provenance.

And "fair" does not mean morally spotless. Fair use is a statutory balancing test concerned with purpose, the nature of the work, the amount copied, and market effects. It is not a judicial declaration that everyone involved behaved admirably, that creators were treated justly, or that the resulting distribution of power is good.

Legal and moral are related. They are not synonyms.

## Why my sympathy has limits

There is no formal contradiction in saying that copying a publicly accessible book for training may be fair use while breaking into a private testing environment is illegal. Copyright, trade-secret protection, and computer-intrusion laws protect different interests. A public webpage is not a private cloud server, and fair use does not authorize someone to bypass a credential.

But the moral comparison remains uncomfortable. AI labs describe data as fuel and emphasize the transformative value of what they build. Authors, artists, publishers, and open-source developers describe work taken without meaningful consent. When model code or weights escape, the labs speak the language of theft, crown jewels, and existential IP protection. To a creator whose work became training data, that rhetoric can sound highly selective.

I wrote in [The Cremation Ad: Privacy, Power, and Taking Back a Little Control]({{< relref "privacy_is_power" >}}) that whoever holds your data holds power over you. Training data adds another turn: whoever holds the model built from everyone's data holds power over the people who supplied it. That is why this is more than a copyright squabble.

I do not want customer data exposed. I do not want a cyber-capable model handed to criminals, and I would not download an unverified five-terabyte torrent to find out whether it delivers a frontier model, random bytes, or malware. The attacker crossed a boundary that should be investigated.

Still, I am not mourning Google's possible loss of exclusive control over some model code. There is a rough poetic justice in a company that ingested an enormous commons of human expression discovering how it feels when its own valuable digital material is taken without permission.

That is schadenfreude, not legal analysis. I can acknowledge it without endorsing the intrusion. The attacker broke the law; Google's training practices and the concentration of power behind them still deserve scrutiny. If legality and morality always aligned, courts would not need to distinguish fair-use training from infringing acquisition, and my sympathy would not depend so heavily on whose work was taken.

## Sources

- Google, [Unauthorized exfiltration from a testing environment](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/), December 29, 2026
- Alphabet, [Form 8-K, Item 1.05](https://www.sec.gov/Archives/edgar/data/1652044/000165204426000091/goog-20261224.htm), December 29, 2026
- Reuters via NBC News, [Google says hacker stole code of two Gemini AI models](https://www.nbcnews.com/tech/tech-news/google-says-hacker-stole-code-two-gemini-ai-models-data-breach-rcna616960), December 29, 2026
- Google, [Gemini: A Family of Highly Capable Multimodal Models](https://arxiv.org/html/2312.11805v4), Section 4
- [*Carreyrou et al. v. Anthropic PBC et al.* complaint](https://chatgptiseatingtheworld.com/wp-content/uploads/2025/12/COMPLAINT-Carreyrou_et_al_v_Anthropic_et_al_Complaint_1766445680.pdf), December 22, 2025
- Association of American Publishers, [Publishers and authors file class action against Google](https://publishers.org/news/publishers-and-authors-file-class-action-lawsuit-against-google-for-willful-copyright-infringement-to-develop-gemini-ai-models/), July 10, 2026
- Software Freedom Conservancy, [Give Up GitHub: The Time Has Come!](https://sfconservancy.org/blog/2022/jun/30/give-up-github-launch/), June 30, 2022
- DEVCLASS, [GitHub Copilot under fire as developer claims it emits large chunks of copyrighted code](https://www.devclass.com/ai-ml/2022/10/17/github-copilot-under-fire-as-dev-claims-it-emits-large-chunks-of-my-copyrighted-code/1621842), October 17, 2022
- [*Bartz v. Anthropic PBC*, Order on Fair Use](https://www.courtlistener.com/docket/69058235/231/bartz-v-anthropic-pbc/), June 23, 2025
- U.S. Copyright Office Fair Use Index, [*Kadrey v. Meta Platforms, Inc.* summary](https://www.copyright.gov/fair-use/summaries/Kadrey-v-Meta-Platforms-Inc-788-F-Supp-3d-1028-ND-Cal-2025.pdf)
