# BloodBridge AI — Data Directory

This directory strictly separates **real public benchmark data** from **synthetic demonstration data**. They are never silently mixed.

## Directory Structure

- `sample/transfusion.data` — **Real Public Benchmark Dataset**  
  Blood Transfusion Service Center dataset (Hsin-Chu City, Taiwan), originally donated by Prof. I-Cheng Yeh (2008) to the UCI Machine Learning Repository and used in `Predict_Blood_Donations.ipynb`.  
  - 748 anonymized donor records, 5 integer columns (`Recency`, `Frequency`, `Monetary`, `Time`, March 2007 return indicator).  
  - **Supported Engine:** Engine 1 (Donor Intelligence — return propensity prediction & RFM segmentation).  
  - **Not Supported:** Blood group inventory, hospital demand forecasting, expiry tracking, or clinical eligibility.

- `synthetic/` — **Clearly Labelled Synthetic Demonstration Datasets**  
  Generated deterministically via `src/data/synthetic_generator.py` (`seed=42`) to demonstrate end-to-end blood supply analytics when real hospital/blood-bank records are unavailable:
  - `synthetic_demand.csv` — Daily hospital blood issue/demand records by blood group (`O+`, `O-`, `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`) across 365 days with weekday and seasonal effects.
  - `synthetic_inventory.csv` — Current blood-unit batch snapshot with collection date, expiry date, shelf-life days remaining, storage location, and configurable minimum thresholds.
  - `synthetic_inventory_movements.csv` — Incoming (collections/transfers) and outgoing (hospital issues/expired) stock movements over 90 days.
  - `synthetic_campaigns.csv` — Historical and planned donation camp records with invitations, attendance, and collected units.

## Privacy Notice

No real patient, donor, hospital, or clinical data is stored anywhere in `data/synthetic/` or in repository screenshots/logs.
