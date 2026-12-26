# Zippto Night Owl

Night orders lose ₹21.52 each (day: +₹97.17). Recommendation: end the fee waiver and test fewer night stores in Hyderabad and Gurugram.

- Report: [docs/report.pdf](docs/report.pdf) · CFO memo: [docs/cfo_memo.pdf](docs/cfo_memo.pdf)
- Live dashboard: ADD STREAMLIT LINK HERE
- SQL: `sql/` · experiment, unit economics, bonus: `analysis/`

## Reproduce
Download the dataset and unzip its files into `data/raw/`, then:

    pip install -r requirements.txt
    python run.py                  # clean, answer the 12 questions, export dashboard data
    python analysis/experiment.py
    python analysis/crosscheck.py
    python build_report.py         # needs DejaVu fonts (standard on Linux)
    streamlit run app.py
