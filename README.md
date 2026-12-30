# HDFC Retail Banking Analytics

Semester 3 OJT, Data Analyst.

## Question

Which customers is the bank likely to lose, which loans are likely to go bad,
and what should the bank do first?

## Data

The data is synthetic: files built to look like a retail bank's records.
It is not HDFC Bank's data and holds no real person.

## Project Contents

- `data/` - raw and processed datasets
- `notebooks/` - analysis notebooks
- `sql/` - SQL transformations and feature queries
- `reports/` - data dictionary and entity-relationship documentation
- `dashboard/` - dashboard application files

## Setup

Create a Python environment, install the dependencies, and run the dashboard:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run dashboard/dashboard.py
```

The dashboard expects the processed SQLite database at
`data/proccesed/hdfc_clean.db`. Database and CSV files are excluded from Git
because they are generated data artifacts.
