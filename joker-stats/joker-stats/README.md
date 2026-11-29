# Joker Stats | ჯოკერი
Read-only Streamlit dashboard for historical paper scoresheets.

## Run locally
```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Deploy
Create a GitHub repository named joker-stats. Upload the contents of this folder (including data and .streamlit). At https://share.streamlit.io sign in, create an app from that repository, choose the branch main and entrypoint app.py, then deploy. Public apps expose the included player names and game data; choose private access if desired.

## Add games
Append rows to data/results.csv and data/hands.csv, using a new integer game_id. Keep one result per player per game and one hand record per player per hand. Use consistent names. Scores are decimal: paper 100 = 1.0. Add pulka_4 column if needed for four-pulka games; leave unused stages blank. Keep recorded final totals even if raw hands do not reconcile. Use penalty=1 for a confirmed penalty, 0 for no penalty, blank for unknown. Use status=provisional for uncertain transcription and verified for checked records. Do not include bonus statistics. No game date was supplied for game 1.

The first game's hand transcription and penalty counts are provisional, and individual hands may not reconcile with written totals. The dashboard uses recorded game totals as the authority. Penalty statistics may be hidden with the provisional-data toggle. No photo is published by default. No credentials required in this repository.
