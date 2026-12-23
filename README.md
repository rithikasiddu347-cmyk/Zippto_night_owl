# Zippto Night Owl

Dashboard analysing Zippto's night delivery, launched on 28 Sep 2026.

**Live app:** https://zipptonightowl-ikkcg7tcpanhsfpouembpl.streamlit.app

## Features
- KPIs: Orders, GMV, AOV, Margin per order, Repeat rate, On-time %
- Weekly trend chart
- Filters: City, Hour band, Week, Experiment group
- Drill-down: City → Store → Orders

## Files
- app.py: Streamlit dashboard
- build_data.py: data preparation
- analysis.py: analysis
- experiment.py, experiment_results.txt: experiment
- answers.md: answers

## Run locally
pip install -r requirements.txt
streamlit run app.py
