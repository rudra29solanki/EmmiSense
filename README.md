# EmmiSense 🌱
### AI-Powered Carbon Emissions Estimation & Carbon Credit Decision-Support System

<p align="center">
  <strong>Making industrial carbon intelligence more accessible through Machine Learning and regulatory analytics.</strong>
</p>

<p align="center">
  <a href="https://emmisense.streamlit.app/">
    <img src="https://img.shields.io/badge/Live%20Demo-Streamlit-red?style=for-the-badge&logo=streamlit" alt="Live Demo"/>
  </a>
  <img src="https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python" alt="Python"/>
  <img src="https://img.shields.io/badge/Machine%20Learning-XGBoost-orange?style=for-the-badge" alt="XGBoost"/>
  <img src="https://img.shields.io/badge/Status-Prototype-success?style=for-the-badge" alt="Prototype"/>
</p>

<p align="center">
  <a href="https://emmisense.streamlit.app/"><strong>🚀 Explore the Live Application</strong></a>
</p>

---

## 📌 Overview

**EmmiSense** is a Machine Learning-powered carbon emissions estimation and carbon credit decision-support platform designed with Indian manufacturing industries in mind.

The platform combines solar energy forecasting, emissions calculations, and regulatory benchmarking to help users understand industrial energy performance and explore potential carbon compliance scenarios.

It brings together predictive analytics and India's evolving carbon market framework through an interactive Streamlit dashboard.

EmmiSense is designed as a public-data-driven prototype that demonstrates how Machine Learning and regulatory analytics can support more informed industrial sustainability decisions.

## 🏗️ System Architecture

![EmmiSense System Architecture](docs/images/emmisense_architecture.png)

## 🎯 Key Features

- **Solar Power Forecasting:** Predicts solar power generation using a trained XGBoost regression model.
- **Machine Learning Model Evaluation:** Compares Linear Regression and XGBoost using MAE, RMSE, and R².
- **Explainable AI:** Uses SHAP to understand the contribution of individual input features to model predictions.
- **Carbon Emissions Estimation:** Calculates Scope 1 and Scope 2 emissions using configurable emission factors.
- **Avoided Emissions Analysis:** Estimates potential avoided emissions associated with renewable electricity generation.
- **CCTS Compliance Analysis:** Provides indicative facility-level comparisons against available, verified sector-specific CCTS targets.
- **PAT Benchmarking:** Supports analysis using available PAT-specific energy performance information while keeping PAT SEC distinct from CCTS greenhouse-gas intensity.
- **Scenario Management:** Supports saving and retrieving analysis scenarios using SQLite.
- **Interactive Dashboard:** Presents energy, emissions, forecasting, and regulatory insights through Streamlit.

## 🧠 Machine Learning Approach

EmmiSense uses a supervised regression approach to estimate solar power generation.

### Models Implemented

| Model | Purpose |
|---|---|
| Linear Regression | Baseline regression model |
| XGBoost Regressor | Primary solar forecasting model |

### Model Performance

The following results were obtained during the restored model evaluation using a chronological training/testing split.

| Metric | Linear Regression | XGBoost |
|---|---:|---:|
| MAE | 405.63 kW | 295.15 kW |
| RMSE | 640.12 kW | 570.88 kW |
| R² Score | 0.99356 | 0.99488 |

**Dataset evaluation details:**
- Total joined records: 3,157
- Records after lag-feature preparation: 3,149
- Training samples: 2,519
- Testing samples: 630
- Train-test strategy: Chronological 80:20 split
- Input features: 17

XGBoost achieved lower MAE and RMSE than the Linear Regression baseline on the restored evaluation dataset.

### Explainable AI with SHAP

SHAP (SHapley Additive exPlanations) is used to interpret model behaviour and understand the contribution of individual features to solar generation predictions.

The analysis identifies the relative influence of features such as:
- Solar irradiance
- Previous power generation (lag feature)
- Module temperature
- Other weather and temporal features

### Model Visualizations

The repository includes the following model evaluation visualizations:

| Visualization | File |
|---|---|
| Actual vs Predicted | `plots/solar_model/actual_vs_predicted.png` |
| Prediction Error | `plots/solar_model/prediction_error.png` |
| Model Comparison | `plots/solar_model/model_comparison.png` |
| SHAP Summary | `plots/solar_model/shap_summary.png` |

## 🏭 Carbon Emissions & Regulatory Analytics

EmmiSense includes a modular emissions and regulatory analysis framework.

### 1. Scope 1 Emissions

Estimates direct greenhouse gas emissions from sources within a facility's operational boundary, subject to the availability of appropriate emission factors and activity data.

### 2. Scope 2 Emissions

Estimates indirect emissions associated with purchased electricity using a configurable grid emission factor.

Emission factors are treated as configurable inputs, with illustrative or unverified values clearly distinguished from verified values.

### 3. Avoided Emissions

Provides an estimate of emissions potentially avoided through renewable electricity generation.

### 4. Carbon Credit Trading Scheme (CCTS)

The CCTS module incorporates an entity-specific registry of available regulatory targets based on identified Bureau of Energy Efficiency (BEE) and Gazette notifications.

It supports indicative compliance-gap analysis where the applicable entity, sector, product, target year, and methodology are available.

**Important:** A facility's sector alone does not establish its CCTS applicability or compliance obligation. Unsupported facilities and targets are not assigned inferred regulatory obligations.

### 5. Perform, Achieve and Trade (PAT)

The PAT module treats Specific Energy Consumption (SEC) as a separate regulatory and performance metric.

PAT benchmarks are not treated as interchangeable with CCTS greenhouse-gas emission intensity targets.

## 🏗️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn, XGBoost |
| Explainable AI | SHAP |
| Visualization | Matplotlib, Streamlit |
| Database | SQLite |
| Application Framework | Streamlit |
| Development Environment | VS Code, Jupyter Notebook, Python Virtual Environment |
| Version Control | Git, GitHub |

## 📂 Project Structure

```text
EmmiSense/
│
├── app.py
├── config.py
├── requirements.txt
│
├── components/
│   └── Dashboard UI components
│
├── pages/
│   └── Streamlit application pages
│
├── modules/
│   ├── emissions.py
│   ├── solar_forecasting.py
│   ├── database.py
│   ├── ccts_compliance.py
│   ├── pat_benchmarking.py
│   ├── regulatory_mapping.py
│   ├── regulatory_dashboard.py
│   ├── regulatory_plots.py
│   └── dataset_validation.py
│
├── models/
│   ├── xgboost_solar_model.pkl
│   ├── model_metadata.json
│   ├── evaluation_metrics.json
│   └── features.json
│
├── data/
│   ├── raw/
│   ├── processed/
│   ├── benchmarks/
│   └── regulatory_sources/
│
├── database/
│
├── scripts/
│   └── Model training and utility scripts
│
├── plots/
│   └── solar_model/
│
├── reports/
│
├── tests/
│
├── docs/
│   ├── CCTS_METHODOLOGY.md
│   ├── BEE_PAT_METHODOLOGY.md
│   ├── PHASE2_IMPLEMENTATION.md
│   ├── PHASE3_IMPLEMENTATION.md
│   ├── PHASE4B1_IMPLEMENTATION.md
│   ├── PHASE4B2_MODEL_RESTORATION.md
│   └── PHASE4C_IMPLEMENTATION.md
│
├── CarbonSense.ipynb
├── CarbonSense_backup_phase1.ipynb
└── EmmiSense.ipynb
```

*Note: Raw datasets and the local Python virtual environment are excluded from version control.*

## ⚙️ Installation & Setup

Follow these steps to run EmmiSense locally.

### Prerequisites

- Python 3.11
- Git
- pip

### 1. Clone the repository

```bash
git clone https://github.com/rudra29solanki/EmmiSense.git
cd EmmiSense
```

### 2. Create a virtual environment

**Windows:**

```cmd
python -m venv .venv
```

Activate it:

```cmd
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Prepare the solar dataset

EmmiSense uses the publicly available **Solar Power Generation Data** dataset by Ani Kannal.

Dataset: https://www.kaggle.com/datasets/anikannal/solar-power-generation-data

Download the following Plant 1 files:

- `Plant_1_Generation_Data.csv`
- `Plant_1_Weather_Sensor_Data.csv`

Place them inside:

```text
data/raw/
├── Plant_1_Generation_Data.csv
└── Plant_1_Weather_Sensor_Data.csv
```

The raw dataset is not included in this GitHub repository.

### 5. Launch the application

```bash
streamlit run app.py
```

The application will be available locally at:

```text
http://localhost:8501
```

## 📊 Testing & Validation

The project includes automated tests covering key application modules.

Latest reported test results:

- **67 tests passed**
- 0 failures
- 0 skipped

Testing covers important areas including emissions calculations, database operations, forecasting validation, and regulatory functionality.

## 📚 Regulatory & Data Sources

The regulatory framework references official Indian regulatory publications and BEE documentation.

| Source | Reference |
|---|---|
| BEE CCTS sector-specific targets | [BEE Gazette Notification G.S.R. 739(E)](https://beeindia.gov.in/showfile.php?lang=1&level=2&lid=501&ls_id=717) |
| CCTS regulatory notification | [G.S.R. 25(E), 2026](https://egazette.gov.in/WriteReadData/2026/269375.pdf) |
| Updated sector schedules | [G.S.R. 794(E), 2026](https://egazette.gov.in/WriteReadData/2026/276352.pdf) |
| CCTS compliance procedure | [Bureau of Energy Efficiency](https://beeindia.gov.in/showfile.php?lang=1&level=2&lid=660&ls_id=763) |
| Solar generation and weather dataset | [Kaggle – Ani Kannal](https://www.kaggle.com/datasets/anikannal/solar-power-generation-data) |

The project maintains documentation describing the regulatory mapping, assumptions, and limitations.

## ⚠️ Limitations & Disclaimer

EmmiSense is an academic and technical prototype intended for research, demonstration, and decision-support purposes.

- It is not a certified Measurement, Reporting and Verification (MRV) system.
- Emissions estimates depend on the accuracy and availability of activity data and emission factors.
- Some emission factors remain illustrative or unavailable and must not be interpreted as verified regulatory values.
- CCTS coverage is limited to the regulatory schedules represented in the available registry.
- PAT benchmarks are subject to the availability and applicability of designated-consumer and cycle-specific information.
- The solar forecasting model performs one-step-ahead prediction using observed lag features. It should not be interpreted as an independently validated multi-day forecasting system.
- Model evaluation results are dataset-specific and do not guarantee equivalent performance in other facilities or operating environments.
- Indicative compliance gaps and estimated emissions do not establish actual carbon credit issuance, eligibility, or entitlement.

Users should consult applicable official regulations and qualified verification processes before making regulatory or financial decisions.

## 🔮 Future Scope

Potential areas for further development include:

- Expanding CCTS coverage as additional verified sector-specific schedules become available.
- Integrating validated fuel-specific and facility-specific emission factors.
- Incorporating additional renewable energy datasets.
- Developing independently validated multi-step solar forecasting.
- Improving facility-level energy consumption and emissions analytics.
- Expanding scenario comparison and downloadable reporting.
- Integrating more comprehensive industrial sustainability indicators.

## 👨‍💻 Author

**Rudra Solanki**

B.Tech – Computer Science and Engineering

Netaji Subhas University of Technology (NSUT), Delhi

GitHub: https://github.com/rudra29solanki

Project: **EmmiSense – AI-Powered Carbon Emissions Estimation & Carbon Credit Decision-Support System**

---

<p align="center">
  <strong>🌱 EmmiSense — Turning Energy Data into Carbon Intelligence.</strong>
</p>
