# 🌍 NEXUS – Mumbai Climate Watch
### AI-Powered Early Warning System for Water-Borne Diseases During El Niño-Induced Water Scarcity

<p align="center">
  <strong>Connecting Climate Intelligence, Water Security & Public Health Through AI</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-AI%20%2F%20ML-1B4332?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Region-Mumbai%2C%20India-D4A373?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Status-Under%20Development-orange?style=for-the-badge" />
</p>

---

## 📌 Overview

**NEXUS (Mumbai Climate Watch)** is an AI-driven early warning and decision-support system designed to monitor, analyze, and predict the risk of water-borne diseases across Mumbai during El Niño-induced climate variations and water scarcity.

The platform integrates climate data, water quality indicators, disease surveillance, and artificial intelligence to identify potentially high-risk areas and provide early warnings to support preventive public health action.

By combining **Spatio-Temporal Graph Neural Networks (STGNN)** and **Spatio-Temporal Transformers**, NEXUS aims to understand the relationship between Mumbai's geographical regions, changing climate conditions, water availability, and disease patterns.

### 🎯 Our Mission

To transform climate and public health data into actionable intelligence, enabling earlier detection of disease risks and better preparedness across Mumbai.

---

## 🚨 Problem Statement

El Niño can influence rainfall patterns, temperature, and water availability. These environmental changes can contribute to water scarcity and deteriorating water quality.

In densely populated urban areas like Mumbai, unsafe water conditions can increase the risk of water-borne diseases such as:

- **Cholera** – A bacterial infection commonly associated with contaminated water and food.
- **Typhoid** – An infectious disease transmitted through contaminated food and water.

Traditional disease surveillance systems often focus on reported cases rather than anticipating emerging risks.

NEXUS aims to bridge this gap through AI-powered climate and disease-risk forecasting.

---

## 💡 Proposed Solution

NEXUS combines multiple data sources and machine learning techniques to:

1. Monitor rainfall, temperature, and El Niño indicators.
2. Analyze water availability and contamination indicators.
3. Track historical cholera and typhoid patterns.
4. Identify geographical relationships between Mumbai wards.
5. Forecast potential disease risks using AI models.
6. Generate early warnings for potentially high-risk areas.
7. Provide explainable predictions and public health recommendations.

---

## ✨ Key Features

The platform consists of 22 integrated modules organized into six major categories.

### 1. Climate & Environmental Intelligence
- Main Dashboard
- El Niño Explainer
- Climate Monitoring
- Water Quality Monitoring
- Historical Playback

### 2. Public Health & Disease Surveillance
- Water-Borne Disease Education
- Disease Surveillance
- Public Health Recommendations

### 3. AI & Predictive Intelligence
- STGNN Model
- Spatio-Temporal Transformer
- AI Risk Prediction
- Explainable AI
- Model Performance

### 4. Geospatial Intelligence
- Mumbai Interactive Heatmap
- Ward Comparison
- 3D Mumbai Visualization

### 5. Early Warning & Simulation
- Early Warning Notifications
- Alert Management
- What-If Simulator

### 6. Data & Analytics
- Data Explorer
- Data Source Registry
- Reports & Analytics

---

## 🧠 AI & Machine Learning Architecture

NEXUS uses a hybrid spatio-temporal learning approach.

### 1. Spatio-Temporal Graph Neural Network (STGNN)

STGNN captures geographical relationships between Mumbai wards.

- Represents wards as graph nodes.
- Models geographical connectivity through graph edges.
- Learns spatial disease-risk patterns.
- Identifies how environmental changes in one area may relate to neighboring areas.

### 2. Spatio-Temporal Transformer

The Transformer analyzes temporal dependencies in environmental and disease data.

- Identifies historical trends.
- Learns temporal patterns in rainfall and temperature.
- Analyzes changing water availability.
- Supports future disease-risk forecasting.

### 3. Hybrid Risk Prediction

The combined architecture aims to leverage:

- Spatial relationships from STGNN.
- Temporal patterns from Transformers.
- Climate and water-quality indicators.
- Historical disease surveillance data.

**Expected Output:** Ward-level cholera and typhoid risk predictions categorized into:

| Risk Level | Interpretation |
|---|---|
| 🟢 Low | Normal risk conditions |
| 🟡 Moderate | Conditions require monitoring |
| 🟠 High | Increased risk; preventive action recommended |
| 🔴 Critical | Urgent public health attention required |

*Risk levels are model-generated estimates, not confirmed disease diagnoses.*

---

## 🗺️ Geographic Focus – Mumbai

The initial implementation focuses exclusively on Mumbai, Maharashtra, India.

The system is designed to support ward-level monitoring and spatial analysis.

Key geographical capabilities include:

- Interactive Mumbai ward maps.
- Ward-level disease-risk visualization.
- Rainfall and temperature distribution.
- Water availability and quality indicators.
- Spatial connectivity analysis.
- Historical risk visualization.
- 3D geographical representation.

---

## 📊 Data Sources

NEXUS is designed to integrate environmental and public health datasets from reliable sources.

| Data Source | Data Category |
|---|---|
| MCGM / BMC | Mumbai administrative and public health data |
| IMD | Rainfall and temperature |
| CPCB | Water quality and environmental indicators |
| NOAA | El Niño / Oceanic Niño Index (ONI) |
| Public Health Datasets | Historical disease surveillance |

Data availability, frequency, geographical resolution, and completeness may vary by source.

---

## 🛠️ Technology Stack

The platform is designed around the following technologies.

### Frontend
- React.js
- JavaScript
- Tailwind CSS
- Recharts
- Leaflet.js

### Backend
- Python
- FastAPI
- REST APIs

### AI / Machine Learning
- Python
- PyTorch
- PyTorch Geometric
- Pandas
- NumPy
- Scikit-learn

### Geospatial & Visualization
- Leaflet.js
- OpenStreetMap
- Interactive Heatmaps
- 3D Geospatial Visualization

### Development & Deployment
- Git
- GitHub
- Docker
- Netlify / Cloud Deployment

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Climate Data - IMD / NOAA] --> D[Data Collection & Processing]
    B[Water Quality Data - CPCB] --> D
    C[Disease Data - MCGM / Public Health] --> D

    D --> E[Data Cleaning & Integration]
    E --> F[Mumbai Ward-Level Dataset]

    F --> G[STGNN - Spatial Analysis]
    F --> H[Spatio-Temporal Transformer]

    G --> I[Hybrid Risk Prediction]
    H --> I

    I --> J[Ward-Level Risk Classification]
    J --> K[Early Warning System]
    J --> L[Interactive Mumbai Dashboard]
    J --> M[Public Health Recommendations]
```

---

## 📁 Project Structure

```text
NEXUS/
│
├── public/
│   ├── assets/
│   └── videos/
│
├── src/
│   ├── components/
│   ├── pages/
│   ├── layouts/
│   ├── navigation/
│   ├── maps/
│   ├── charts/
│   ├── simulations/
│   ├── services/
│   ├── hooks/
│   ├── data/
│   └── styles/
│
├── backend/
│   ├── app/
│   ├── api/
│   ├── models/
│   └── services/
│
├── ml/
│   ├── data_preprocessing/
│   ├── stgnn/
│   ├── transformer/
│   ├── prediction/
│   └── evaluation/
│
├── datasets/
│   ├── climate/
│   ├── water_quality/
│   └── disease_surveillance/
│
├── notebooks/
│
├── requirements.txt
├── package.json
└── README.md
```

*The directory structure represents the proposed project organization and may evolve during development.*

---

## ⚙️ Installation & Setup

Follow these steps to run the project locally.

### Prerequisites

- Node.js
- npm
- Python 3.10+
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/NakulBhatt10/pbl-Nexus.git
```

### 2. Navigate to the Project

```bash
cd pbl-Nexus
```

### 3. Install Frontend Dependencies

```bash
npm install
```

### 4. Start the Development Server

```bash
npm run dev
```

Open the local URL displayed in your terminal to access the application.

### 5. Backend Setup

If the backend is configured:

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

---

## 🔮 Future Scope

- Integration of real-time environmental datasets.
- Improved ward-level disease forecasting.
- Real-time water-quality monitoring.
- Automated alert delivery.
- Integration with additional public health datasets.
- Model optimization and validation.
- Expansion to other Indian metropolitan cities.

---

## 👥 Project Team

**Project:** NEXUS – Mumbai Climate Watch

**Domain:** Artificial Intelligence | Machine Learning | Climate Intelligence | Public Health

**Institution:** K. J. Somaiya Institute of Technology

**Department:** Artificial Intelligence & Data Science

---

## ⚠️ Disclaimer

NEXUS is an academic research and decision-support project. Its predictions are intended to support environmental monitoring and public health preparedness.

AI-generated risk estimates are not medical diagnoses or official government health alerts. Data quality, model validation, and independent verification are essential before operational use.

---

## ⭐ Support the Project

If you find this project interesting, consider giving the repository a ⭐ on GitHub.

**NEXUS – Connecting Climate, Water & Health Through Artificial Intelligence.**

