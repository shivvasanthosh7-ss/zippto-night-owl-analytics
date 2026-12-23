
# 🌙 ZIPPTO — Night Owl Intelligence Hub

### End-to-End Business Analytics, Experimentation, Demand Forecasting & AI-Powered Decision Intelligence

**Developed by Shivva Santhosh**  
Data Analyst (Gen AI) — Round 2

---

## 1. Project Overview

The ZIPPTO Night Owl Intelligence Hub is an end-to-end analytical solution designed to evaluate the operational performance, customer behaviour, financial sustainability and growth potential of late-night quick-commerce operations.

The project transforms raw transactional data into actionable business intelligence through data engineering, SQL analytics, statistical experimentation, demand forecasting and an interactive AI-enabled dashboard.

### Core Business Objective

Determine whether late-night delivery operations are financially sustainable and whether free-delivery incentives should be expanded, optimised or discontinued.

---

## 2. Executive Summary

The analysis reveals that strong customer engagement and increasing order frequency do not necessarily translate into sustainable profitability.

| Key Performance Indicator | Result |
|---|---:|
| Raw transactional records | 340,249 |
| Cleaned delivered orders | 316,981 |
| Post-launch delivered orders | 173,726 |
| Post-launch net GMV | ₹9.51 Crore |
| Night orders | 29,343 |
| Night net GMV | ₹1.36 Crore |
| Average night order value | ₹475.08 |
| Day contribution per order | ₹97.17 |
| Night contribution per order | −₹21.52 |
| Total night contribution | −₹6.32 Lakh |
| Night repeat rate | 85.72% |
| Night on-time delivery | 80.31% |
| Free-delivery order frequency lift | 14.85% |
| Estimated incremental total variable contribution | −₹1.57 Lakh |

Post-launch metrics cover dataset weeks 9–16 unless otherwise specified.

### Key Business Decision

**Do not expand blanket free delivery under the existing cost structure.**

Prioritise targeted incentives, store-level operational efficiency and contribution-margin improvement before pursuing aggressive expansion.

---

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Database Analytics | SQL, DuckDB |
| Statistical Analysis | SciPy |
| Machine Learning & Forecasting | Scikit-learn, statistical forecasting |
| Data Visualisation | Matplotlib, Plotly |
| Interactive Dashboard | Streamlit |
| Generative AI | Optional OpenAI API integration |
| Offline Intelligence | Rule-based analytical intent routing |
| Data Storage | CSV, JSON, Parquet |
| Development | VS Code |
| Version Control | Git, GitHub |

---

## 4. Project Architecture

```mermaid
flowchart TD
    A[Raw Business Data] --> B[Data Inspection]
    B --> C[Data Cleaning and Validation]
    C --> D[Processed Parquet Data]
    D --> E[Unit Economics]
    E --> F[SQL Business Analytics]
    E --> G[AB Experiment Analysis]
    E --> H[Demand Forecasting]
    F --> I[Analytical Outputs]
    G --> I
    H --> I
    I --> J[Streamlit Dashboard]
    I --> K[AI Business Copilot]
    J --> L[Business Decision Intelligence]
    K --> L
```

---

## 5. Data Engineering & Quality Assurance

The data-cleaning pipeline addresses multiple real-world data quality challenges.

- Exact and logical duplicate removal
- Test transaction exclusion
- City-name standardisation
- UTC-to-IST timestamp conversion
- Refund identification and reconciliation
- Cancelled order exclusion
- Missing promotional code handling
- Analytical time-feature engineering
- Order-level uniqueness validation
- Store and city consistency checks

### Data Cleaning Results

| Metric | Result |
|---|---:|
| Original records | 340,249 |
| Exact duplicates removed | 1,133 |
| Logical duplicates removed | 2,558 |
| Total duplicates removed | 3,691 |
| Test records removed | 911 |
| Original city variants | 13 |
| Standardised cities | 4 |
| Cleaned delivered orders | 316,981 |
| Unmatched refund IDs | 0 |

Data quality audits and validation metrics are exported as reproducible analytical outputs.

---

## 6. Unit Economics & Profitability

The financial analysis evaluates the sustainability of daytime and late-night operations.

### Financial Model

```
Net Revenue = 22% × (GMV − Discount) + Delivery Fee

Variable Contribution =
Net Revenue − Rider Cost − Packaging Cost

Contribution Margin =
Variable Contribution − Allocated Night Store Cost
```

### Cost Assumptions

- Gross margin on goods: 22%
- Packaging cost: ₹7 per order
- Night store operating cost: ₹2,300 per enabled store per night
- Night operating window: 00:00–04:00 IST

### Day vs Night Performance

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Average order value | ₹575.30 | ₹475.08 |
| Contribution per order | ₹97.17 | −₹21.52 |
| Total contribution | ₹1.40 Crore | −₹6.32 Lakh |

Night operations exhibit positive aggregate variable contribution before fixed night store costs, but become contribution-margin negative after those costs are included.

Contribution margin should not be interpreted as company-wide net profit.

---

## 7. City Intelligence

The analysis covers four major operating markets:

- Bengaluru
- Mumbai
- Gurugram
- Hyderabad

City-level analysis evaluates order demand, contribution margin, delivery performance and operational sustainability.

### Key Finding

Hyderabad recorded the weakest night contribution margin at approximately **−₹52.14 per order**, making it a priority market for operational review.

---

## 8. SQL Business Analytics

The project addresses all 12 prescribed business questions using reproducible analytical queries.

The SQL analysis covers operational performance, customer behaviour, financial metrics, experiment outcomes and strategic decision support.

### Deliverables

- SQL query file
- Consolidated business answers
- Individual question-level CSV outputs
- JSON-formatted analytical results
- Markdown business answers

Each answer is supported by underlying analytical evidence.

---

## 9. A/B Experiment Analysis

The free-delivery experiment evaluates whether removing delivery charges improves customer engagement and financial outcomes.

### Experiment Design

| Group | Assigned Customers |
|---|---:|
| Control | 20,902 |
| Free Delivery | 21,098 |
| Total | 42,000 |

### Experimental Results

| Metric | Control | Free Delivery |
|---|---:|---:|
| Night conversion | 21.18% | 21.53% |
| Night orders per assigned user | 0.6501 | 0.7467 |
| Night repeat conversion | 17.63% | 18.97% |
| Night average order value | ₹474.54 | ₹475.54 |
| Night variable margin per order | ₹61.99 | ₹37.26 |
| Night fully loaded margin per order | −₹8.31 | −₹32.91 |

### Incremental Business Impact

- Night order frequency lift: 14.85%
- Estimated incremental night orders: 2,038
- Estimated incremental night variable contribution: −₹2.63 Lakh
- Estimated incremental total variable contribution: −₹1.57 Lakh
- 95% confidence interval for total impact: −₹2.91 Lakh to −₹24,431

### Statistical Methodology

The experiment incorporates:

- Sample ratio mismatch testing
- Baseline balance assessment
- Confidence interval estimation
- Hypothesis testing
- Holm multiple-testing correction
- Novelty and treatment-effect decay analysis
- Daytime spillover assessment
- Incremental financial impact estimation

### Recommendation

Although free delivery increases night order frequency, its estimated incremental financial impact is negative. Blanket expansion is therefore not recommended.

---

## 10. Demand Forecasting

The forecasting module estimates late-night demand over the subsequent 28-day period.

Forecasting models are evaluated through historical backtesting using:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Weighted Absolute Percentage Error (WAPE)

### Forecast Results

| City | Previous 28 Days | Forecast Next 28 Days | Change |
|---|---:|---:|---:|
| Bengaluru | 4,844 | 4,754 | −1.85% |
| Gurugram | 2,567 | 2,512 | −2.14% |
| Hyderabad | 2,451 | 2,254 | −8.02% |
| Mumbai | 4,418 | 4,404 | −0.32% |
| Overall | 14,280 | 13,924 | −2.49% |

The forecast suggests a modest overall demand decline, with Hyderabad experiencing the largest projected reduction.

Forecasts are estimates rather than guaranteed future outcomes.

---

## 11. Interactive Business Intelligence Dashboard

The Streamlit dashboard provides a centralised analytical interface for exploring business performance.

### Dashboard Modules

1. Executive Overview
2. Unit Economics
3. City Intelligence
4. Experiment Lab
5. Demand Forecast
6. Data Quality
7. AI Business Copilot
8. Business Questions

### Dashboard Features

- Interactive KPI cards
- City-level filtering
- Day and night segmentation
- Dataset week selection
- Experiment group filtering
- Profitability visualisations
- Demand trends and forecasts
- Statistical experiment results
- Downloadable analytical tables

The dashboard is designed to support both technical analysts and business decision-makers.

---

## 12. AI Business Copilot

The AI Business Copilot provides a natural-language interface for exploring approved business analytics.

### Hybrid Intelligence Architecture

```mermaid
flowchart TD
    A[Business Question] --> B{Intelligence Mode}
    B --> C[Offline Rule-Based Router]
    B --> D[Optional Gen AI Router]
    C --> E[Approved Analytical Intent]
    D --> E
    E --> F[Predefined SQL and Analytical Outputs]
    F --> G[Data-Backed Response]
    G --> H[Supporting Evidence]
    G --> I[Visualisation]
    G --> J[Analytical SQL]
```

### Example Questions

- Why are night orders losing money?
- Should we expand free delivery?
- Which city has the weakest profitability?
- What is the expected night demand?
- What are the data quality findings?

### Responsible AI Design

- Numerical answers are derived from project analytical outputs.
- AI selects from approved analytical intents.
- Arbitrary user-generated SQL is not executed.
- Unsupported questions are rejected.
- Supporting evidence and analytical SQL are displayed.
- Offline mode operates without API costs.
- Optional Gen AI mode requires an API key.
- API credentials must not be committed to version control.

Offline mode is rule-based rather than generative AI. Copilot answers use fixed project analytical outputs and are independent of dashboard sidebar filters.

---

## 13. Project Structure

```text
zippto-night-owl-analytics/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
├── outputs/
│   ├── figures/
│   └── question_results/
│
├── reports/
├── sql/
│   └── 12_business_questions.sql
│
├── src/
│   ├── 01_data_inspection.py
│   ├── 02_data_cleaning.py
│   ├── 03_unit_economics.py
│   ├── 04_business_questions.py
│   ├── 05_experiment_analysis.py
│   ├── 06_demand_forecasting.py
│   └── ai_assistant.py
│
├── tests/
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 14. Installation & Execution

### Create a Virtual Environment

```powershell
python -m venv .venv
```

### Activate the Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Execute the Analytics Pipeline

```powershell
python src/01_data_inspection.py
python src/02_data_cleaning.py
python src/03_unit_economics.py
python src/04_business_questions.py
python src/05_experiment_analysis.py
python src/06_demand_forecasting.py
```

### Launch the Dashboard

```powershell
python -m streamlit run app.py
```

Open the local URL displayed in the terminal.

The offline AI Business Copilot can be used without an OpenAI API key.

---

## 15. Strategic Business Recommendations

### 1. Avoid Blanket Free-Delivery Expansion

Replace broad subsidies with controlled, targeted incentive experiments focused on incremental profitability.

### 2. Optimise Night Store Operations

Review store-level demand, fixed operating costs and break-even order volumes.

### 3. Prioritise City-Specific Strategies

Avoid applying identical operating policies across markets with different demand and profitability characteristics.

### 4. Improve Order Economics

Evaluate minimum order thresholds, basket-building incentives and delivery-cost optimisation.

### 5. Adopt Forecast-Driven Planning

Use predicted demand to support staffing, rider allocation and operational planning.

### 6. Monitor Profitability Alongside Growth

Evaluate contribution margin, retention, incremental revenue and customer behaviour rather than order volume alone.

---

## 16. Limitations

- Findings are specific to the supplied project dataset and observation period.
- Forecasting is constrained by available historical demand.
- Contribution margin does not represent complete company profitability.
- The free-delivery experiment does not establish the causal effect of closing night stores.
- Forecast uncertainty and operational changes may affect future performance.
- The optional online Gen AI mode requires separate API access and validation.

---

## 17. Conclusion

The ZIPPTO Night Owl Intelligence Hub demonstrates how data engineering, SQL, statistical experimentation, predictive analytics, business intelligence and responsible AI can be combined into a unified decision-support solution.

The central finding is that customer engagement and order growth must be balanced against financial sustainability.

The project recommends a profitability-first approach to late-night operations, supported by targeted experimentation, city-specific strategies and forecast-driven operational planning.

---

## Author

**Shivva Santhosh**

B.Tech — Computer Science and Engineering 

GITAM (Deemed to be University)

Interests: Data Analytics | Business Intelligence | Artificial Intelligence | Machine Learning | SQL

---

*Transforming raw data into intelligence, and intelligence into business decisions.*
