# Zippto Night Owl

**Verdict:** night orders lose ₹21.52 each as run. See `cfo_memo.pdf` and `report.pdf`.

- Dashboard: (https://zippto-night-owl-uwunnw2nyghv9yxy5n3iny.streamlit.app/) 
- SQL: `sql/` (cleaning, 12 questions, unit economics)
- Experiment, scenarios, forecast: `run.py`

```
pip install -r requirements.txt
python run.py            # rebuilds outputs/ and data/orders_clean.parquet
streamlit run app.py
```
`make_report.py` also needs `matplotlib`, `reportlab` and the DejaVu fonts.


Note: data/raw/orders.csv (37 MB) is not in this repo. 
Download the dataset from https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip and copy orders.csv into data/raw/ before running run.py.
