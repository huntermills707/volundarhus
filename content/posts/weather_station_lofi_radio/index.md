+++
author = 'Hunter Mills'
categories = ['Homelab', 'Creative Coding']
date = '2026-12-29'
description = 'My backyard weather station now turns temperature, wind, rain, and other sensor readings into an endlessly evolving lofi radio station.'
draft = false
series = ['Backyard Weather Station']
tags = ['weather-station', 'raspberry-pi', 'embedded', 'generative-music', 'lofi']
title = 'My Weather Station Became a Lofi Radio Station'
+++

My backyard weather station has started a band.

It has one member, no discernible ambition, and refuses to play the same song twice. It is now a **lofi radio station**, procedurally generating music from the weather outside my office.

This is probably the natural endpoint of any sensor project. First you measure temperature. Then you add wind, rain, humidity, pressure, and air quality. Then you build a dashboard. Then, eventually, you look at all those numbers and think: *yes, but what if they had a little drum loop?*

## Listening to the backyard

The [original station]({{< relref "diy_weather_station" >}}) was already sending readings to a Raspberry Pi every five minutes. The [dashboard](https://weather.volundarhus.com) answers useful questions like "Do I need a jacket?" and "Is that smoke outside?"

The radio answers a much less useful question: **what does needing a jacket sound like?**

Each new weather reading becomes source material for a generative music system. The weather is not selecting a prerecorded "sunny day" or "rainy day" track. It is shaping the music as the music is being made. A cool, still morning can settle into something sparse and sleepy. A gusty afternoon has more movement. Rain gets to join the arrangement instead of merely appearing as a number on a chart.

The result is an endless, extremely local broadcast. Today's weather is not just the topic of the radio show; it is the performer.

## More radio, less spreadsheet

I wanted the output to feel like music rather than a scientific instrument with a sound card. There is a long and honorable tradition of mapping data directly to pitches, but I did not want the backyard to sound like an Excel spreadsheet falling down a staircase.

So the goal is **weather-shaped lofi**: an evolving musical backdrop with enough structure to listen to and enough variation to remain tied to the conditions outside. The weather supplies the gestures and constraints; the generator turns them into something you can leave playing while you work.

This gives the sensors a second job. A change in atmospheric pressure is still a change in atmospheric pressure. Now it also gets a tiny say in the vibe.

## The inspirations

Two projects sent me down this particular rabbit hole.

The first is [Instruo's Pocket Scion](https://www.instruomodular.com/product/pocketscion/), which turns biofeedback from plants and other living things into evolving music. I loved the idea of an organism quietly playing an instrument just by being itself. My backyard is not directly plugged into a synthesizer, but its little microclimate can now perform through the weather station.

The second is **Benn Jordan's _Skating Alone_ patch for the ZOIA**. It captures the appeal of a self-playing patch: a small musical world with its own behavior, rather than a fixed recording. That was the feeling I wanted here. Not a robot randomly mashing keys, but a tiny radio station with a sense of mood.

## A forecast with a rhythm section

The fun part is that weather already behaves a little like generative music. There are broad conditions, small fluctuations, sudden events, and long stretches where not much happens. A high-pressure afternoon can be pleasantly uneventful. A storm front has strong opinions.

Turning that into sound makes the station feel different. The dashboard is something I check. The radio is something I can spend time with. One tells me what the backyard is doing; the other lets me hang out with it.

Somewhere between a solar-powered ESP32, a Raspberry Pi, and a fence full of sensors, I accidentally built the world's most locally focused lofi station. Its musical range is limited. Its knowledge of the weather directly outside my house is excellent.

And unlike every other radio station, when it plays rain music, it is because it is actually raining.
