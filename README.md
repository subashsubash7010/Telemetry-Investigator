# 🚀 Spacecraft Telemetry Anomaly Investigation

**AI-Based Spacecraft Telemetry Anomaly Detection and Root-Cause Analysis**

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-Vite-61DAFB.svg)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688.svg)](https://fastapi.tiangolo.com/)
[![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Anomaly%20Detection-orange.svg)]()
[![Status](https://img.shields.io/badge/Status-Testing%20Completed-success.svg)]()

An interactive AI-powered application for analyzing spacecraft telemetry data, detecting abnormal patterns, identifying anomaly intervals, and ranking possible root-cause candidates.

---

## 📌 Table of Contents

- [Quick Start](#-quick-start)
- [Project Status](#-project-status)
- [Project Overview](#-project-overview)
- [Abstract](#-abstract)
- [I. Introduction](#i-introduction)
- [II. Related Work](#ii-related-work)
- [III. Proposed Methodology](#iii-proposed-methodology)
- [IV. Results and Discussion](#iv-results-and-discussion)
- [V. Conclusion](#v-conclusion)
- [Dataset](#-dataset)
- [Project Structure](#-project-structure)
- [References](#-references)
- [Team Members](#-team-members)
- [Contributing](#-contributing)
- [License](#-license)
- [Disclaimer](#-disclaimer)

---

## ⚡ Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/subashsubash7010/Telemetry-Investigator.git
cd Telemetry-Investigator
```

### 2. Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

### 4. Open the Application

Open the frontend URL displayed in your terminal, usually:

```text
http://localhost:5173
```

---

## 📊 Project Status

| Module | Status |
|---|---|
| Telemetry Data Upload | ✅ Completed |
| CSV Data Processing | ✅ Completed |
| Data Preprocessing | ✅ Completed |
| Machine Learning Anomaly Detection | ✅ Completed |
| Anomaly Score Calculation | ✅ Completed |
| Anomaly Interval Detection | ✅ Completed |
| Root-Cause Candidate Ranking | ✅ Completed |
| Severity Classification | ✅ Completed |
| Interactive Dashboard | ✅ Completed |
| Anomaly Report Generation | ✅ Completed |
| Application Testing | ✅ Completed |

**Current Status:** All implemented application modules and tested outputs are working correctly.

---

## 🛰️ Project Overview

Spacecraft telemetry systems continuously generate operational data from different sensors and subsystems. Monitoring these parameters is important for identifying abnormal behaviour and supporting spacecraft health investigation.

This project develops an interactive telemetry investigation platform that uses machine learning to identify unusual patterns in telemetry data and highlight possible contributing channels.

The application supports CSV uploads, automated preprocessing, anomaly detection, anomaly interval identification, root-cause candidate ranking, and interactive visualization.

### Key Features

- Upload spacecraft telemetry datasets in CSV format.
- Process multiple telemetry channels.
- Detect abnormal telemetry patterns using machine learning.
- Calculate anomaly scores and identify abnormal intervals.
- Classify anomaly severity.
- Rank possible root-cause candidates.
- Visualize telemetry trends and detected anomalies.
- Generate investigation reports.

---

## 📝 Abstract

Spacecraft generate large volumes of telemetry data through onboard sensors and subsystems. Monitoring these data streams is essential for identifying abnormal operating conditions and supporting spacecraft health investigation. This project presents an interactive spacecraft telemetry anomaly investigation system that applies machine learning techniques to detect unusual patterns across multiple telemetry channels.

The proposed application supports CSV-based telemetry data ingestion, preprocessing, anomaly score calculation, anomaly interval identification, and root-cause candidate ranking. An interactive dashboard provides visual representations of telemetry behaviour and detected anomalies, helping users investigate unusual events.

The system is designed to support telemetry anomaly investigation by identifying abnormal intervals and highlighting potentially contributing telemetry channels. The reported root-cause candidates represent analytical indicators rather than confirmed physical causes.

**Index Terms—** Spacecraft Telemetry, Anomaly Detection, Machine Learning, Time-Series Analysis, Root-Cause Investigation, Isolation Forest.

---

## I. Introduction

Spacecraft rely on telemetry systems to monitor their operational health and performance. Parameters such as temperature, voltage, current, and sensor readings provide important information about spacecraft subsystems.

Unexpected variations in these parameters may indicate abnormal operating conditions. Manual monitoring of large telemetry datasets can be time-consuming and may make it difficult to identify unusual patterns.

This project addresses this challenge by developing an automated telemetry investigation application using machine learning. The system analyzes uploaded telemetry data, identifies anomalies, groups them into intervals, and highlights possible contributing channels.

The main objectives are:

- To develop a telemetry data analysis platform.
- To implement machine learning-based anomaly detection.
- To identify abnormal telemetry intervals.
- To rank possible root-cause candidates.
- To provide an interactive dashboard and investigation report.

---

## II. Related Work

Previous research has explored machine learning and statistical techniques for identifying anomalies in time-series data.

Chandola et al. presented a comprehensive survey of anomaly detection techniques and their applications.

Hundman et al. investigated spacecraft telemetry anomaly detection using Long Short-Term Memory networks and dynamic thresholding.

Munir et al. proposed DeepAnT, a deep learning approach for unsupervised time-series anomaly detection.

These studies provide the research foundation for developing automated telemetry anomaly investigation systems.

---

## III. Proposed Methodology

The proposed system follows a sequence of data processing and anomaly investigation stages.

### 3.1 System Architecture

The application consists of the following components:

1. Telemetry CSV Upload
2. Data Preprocessing
3. Machine Learning Anomaly Detection
4. Anomaly Score Calculation
5. Anomaly Interval Identification
6. Root-Cause Candidate Ranking
7. Severity Classification
8. Interactive Dashboard
9. Investigation Report Generation

### 3.2 Telemetry Data Processing

The system accepts CSV telemetry data containing timestamp information and multiple sensor channels.

The implemented dataset includes:

- Temperature
- Voltage
- Current
- Sensor Reading

Uploaded data is processed before being passed to the anomaly detection model.

### 3.3 Anomaly Detection

The system uses the Isolation Forest algorithm to identify unusual telemetry observations.

The model configuration used in the completed test is:

| Parameter | Value |
|---|---:|
| Contamination | 0.02 |
| Number of Estimators | 200 |
| Window Size | 5 |
| Training Fraction | 1 |
| Random State | 42 |
| Merge Gap | 6 |
| Minimum Interval Length | 3 |
| Channels | All Channels |

### 3.4 Root-Cause Candidate Ranking

After identifying abnormal observations, the system analyzes the telemetry channels to rank possible contributing factors.

The highest-ranked channel is displayed as the top candidate for each detected anomaly interval.

These rankings support investigation but do not establish physical causation.

### 3.5 Anomaly Severity Classification

Detected anomaly intervals are assigned severity levels:

- Critical
- High
- Medium
- Low

This classification helps users prioritize abnormal intervals for investigation.

### 3.6 Interactive Dashboard

The dashboard displays telemetry information, anomaly statistics, detected intervals, severity classifications, and root-cause candidates.

The system also supports investigation report generation.

---

## IV. Results and Discussion

The application was tested successfully using an uploaded telemetry CSV dataset named `3_telemetry_messy.csv`.

All tested application outputs were displayed correctly, including dataset information, model configuration, anomaly statistics, anomaly intervals, severity classifications, and root-cause candidate rankings.

### 4.1 Dataset Information

| Description | Result |
|---|---|
| Dataset Name | 3_telemetry_messy |
| Dataset Source | Uploaded CSV |
| Total Records | 1,992 |
| Number of Channels | 4 |
| Channels | Temperature, Voltage, Current, Sensor Reading |
| Start Time | 20 Dec 2026, 00:00 |
| End Time | 21 Dec 2026, 09:19 |

### 4.2 Anomaly Detection Summary

| Metric | Result |
|---|---:|
| Total Records | 1,992 |
| Normal Records | 1,952 |
| Anomalous Records | 40 |
| Anomaly Percentage | 2.01% |
| Anomaly Intervals | 8 |
| Score Threshold | 0.5466 |

### 4.3 Detected Anomaly Intervals

The system identified eight anomaly intervals during the test.

| ID | Start | End | Severity | Top Candidate |
|---:|---|---|---|---|
| 1 | 20 Dec 2026, 08:36 | 20 Dec 2026, 08:38 | Medium | Current |
| 2 | 20 Dec 2026, 10:46 | 20 Dec 2026, 10:51 | Critical | Temperature |
| 3 | 20 Dec 2026, 11:00 | 20 Dec 2026, 11:07 | High | Current |
| 4 | 20 Dec 2026, 23:41 | 20 Dec 2026, 23:44 | High | Voltage |
| 5 | 20 Dec 2026, 23:52 | 20 Dec 2026, 23:55 | High | Voltage |
| 6 | 21 Dec 2026, 02:23 | 21 Dec 2026, 02:35 | High | Sensor Reading |
| 7 | 21 Dec 2026, 05:40 | 21 Dec 2026, 05:42 | Medium | Current |
| 8 | 21 Dec 2026, 06:00 | 21 Dec 2026, 06:04 | Low | Current |

## Output 
## Temperature and Voltage
<img width="1919" height="963" alt="image" src="https://github.com/user-attachments/assets/c18d7ca5-1e59-4a09-9bd7-c63c11b57309" />
## Current , Anamoly Score and SensorReading
<img width="1919" height="954" alt="image" src="https://github.com/user-attachments/assets/df5affe2-5221-4e3b-a04b-3a7affbdc78a" />
## Recent Anamolies Report
<img width="1902" height="950" alt="image" src="https://github.com/user-attachments/assets/1f711fb6-7ed3-4a80-a970-c452c67dfb27" />


### 4.4 Testing Outcome

The application was tested using the uploaded CSV dataset. The following outputs were verified:

- Successful CSV upload and dataset processing.
- Correct display of telemetry records and channels.
- Successful machine learning anomaly detection.
- Correct calculation of anomaly statistics.
- Identification of eight anomaly intervals.
- Display of anomaly severity levels.
- Generation of root-cause candidate rankings.
- Successful display of the investigation report.

**Testing Status:** All checked outputs were generated correctly.

The reported results describe this particular dataset and model configuration. They should not be interpreted as a general accuracy measurement or proof of physical spacecraft faults.

---

## V. Conclusion

This project presents an interactive spacecraft telemetry anomaly investigation platform using machine learning. The application processes uploaded telemetry datasets, detects abnormal patterns, identifies anomaly intervals, and ranks possible root-cause candidates.

The completed testing demonstrates that the application successfully processes the selected CSV dataset and generates the expected anomaly investigation outputs.

The system provides an accessible approach to telemetry anomaly investigation through an interactive dashboard and report generation. Future improvements may include additional real-world spacecraft datasets, advanced time-series models, and more extensive validation against labelled telemetry events.

---

## 📂 Dataset

**Test Dataset:** `3_telemetry_messy.csv`

**Source:** Uploaded CSV file.

**Records:** 1,992

**Telemetry Channels:** Temperature, Voltage, Current, Sensor Reading.

The dataset was used to test the application's telemetry processing and anomaly investigation workflow.

---

## 📁 Project Structure

```text
Telemetry-Investigator/
├── .vscode/                # VS Code configuration
├── backend/                # Backend API, ML models and telemetry processing
├── docs/                   # Project documentation and figures
├── e2e/                    # End-to-end testing
├── frontend/               # React + Vite dashboard
├── scripts/                # Utility and automation scripts
├── .gitignore              # Git ignored files configuration
├── README.md               # Project documentation
└── root_structure.txt      # Root directory listing
```


---

## 📚 References

1. V. Chandola, A. Banerjee, and V. Kumar, "Anomaly Detection: A Survey," *ACM Computing Surveys*, vol. 41, no. 3, Art. no. 15, Jul. 2009, doi: 10.1145/1541880.1541882.

2. K. Hundman et al., "Detecting Spacecraft Anomalies Using LSTMs and Nonparametric Dynamic Thresholding," in *Proceedings of the 24th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, 2018, pp. 387–395, doi: 10.1145/3219819.3219845.

3. M. Munir et al., "DeepAnT: A Deep Learning Approach for Unsupervised Anomaly Detection in Time Series," *IEEE Access*, vol. 7, pp. 1991–2005, 2019, doi: 10.1109/ACCESS.2018.2886457.

---

## 👥 Authors

| **Name** | **Department** | **Affiliation** | **Contact** |
|---|---|---|---|
| **Premkumar K** | Assistant Professor , AI & DS | Saveetha Engineering College, Chennai, India | premkumark@saveetha.ac.in |
| **Subash M** | Information Technology | Saveetha Engineering College, Chennai, India | subashmuruan7418@gmail.com |
| **Naveen R** | CSE(IOT) | Saveetha Engineering College, Chennai, India | naveenblack444@gmail.com |
| **Bharanidharan R** | CSE(IOT) | Saveetha Engineering College, Chennai, India | bharanidharanr2007@gmail.com |

## 🤝 Contributing

Issues and pull requests are welcome. Please open an issue first to discuss larger changes.  


## 📄 License

This project is developed for academic and educational purposes. Add an appropriate open-source license file if you intend to distribute the code under a specific license.

---

## ⚠️ Disclaimer

This application is an academic research prototype for telemetry anomaly investigation. Root-cause candidates are analytical indicators and should not be treated as confirmed physical causes. Results depend on the uploaded dataset and selected model configuration. The application is not validated or certified for operational spacecraft flight decisions.
