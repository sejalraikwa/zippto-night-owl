# Zippto Night Owl

**Verdict:** night orders lose ₹21.52 each as run. See `cfo_memo.pdf` and `report.pdf`.

- Dashboard: [ADD STREAMLIT URL]
- SQL: `sql/` (cleaning, 12 questions, unit economics)
- Experiment, scenarios, forecast: `run.py`

```
pip install -r requirements.txt
python run.py            # rebuilds outputs/ and data/orders_clean.parquet
streamlit run app.py
```
`make_report.py` also needs `matplotlib`, `reportlab` and the DejaVu fonts.
