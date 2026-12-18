# EnviroHealth Analyst

A web app that helps people with chronic conditions (asthma, migraines, eczema) find out what triggers their symptoms.

## The problem

People with chronic conditions often suspect that pollution, heat or UV make their symptoms worse, but it is hard to prove from memory alone.

## How it works

1. **Every evening (20 seconds):** the user logs symptom intensity, sleep and time spent outdoors.
2. **Automatic environment data:** air quality, temperature and UV for the user's city are added from the free [Open-Meteo](https://open-meteo.com/) API.
3. **After 30 days:** specialized analysis agents, written in Python, apply statistical methods to find factors that are really linked to symptoms.
4. **Personalized advice:** for example, avoiding outdoor exercise on a high-pollution day.
5. **Honest by design:** with fewer than 30 days of data, or when no reliable link exists, the app refuses to conclude instead of inventing a result.
6. **Transparency tab:** every step of the AI analysis is visible to the user.

## Why a general AI assistant is not enough

A general assistant knows neither your personal data nor the air quality in your city. EnviroHealth Analyst uses your own information to answer one precise question: *what triggers my symptoms?*

## Medical disclaimer

This app does **not** provide medical diagnoses and does **not** recommend medication. It is not a substitute for a healthcare professional.

## Built with

- Python
- Open-Meteo API (air quality, temperature, UV)

## Installation

```bash
git clone https://github.com/YOUR-USERNAME/envirohealth-analyst.git
cd envirohealth-analyst
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

## Demo data

The demo uses **fictional** data covering 30 days. No real health data is stored in this repository.

## Team

- saaki aya
- hiba chemchame

Created for GenHacks 2026.
