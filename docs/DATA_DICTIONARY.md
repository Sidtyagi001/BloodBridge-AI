# BloodBridge AI — Data Dictionary

Real public benchmark data and synthetic demonstration data are stored separately and never silently mixed.

## 1. Donor History — Real Public Benchmark (`data/sample/transfusion.data`)

- **Source:** UCI Machine Learning Repository — Blood Transfusion Service Center Dataset (Yeh, I-Cheng, 2008; Hsin-Chu City, Taiwan).
- **Records:** 748 anonymized donor rows, 0 missing values.
- **Supported Engine:** Engine 1 (Donor Intelligence).

| Column | Canonical Name | Type | Description |
| :--- | :--- | :--- | :--- |
| `Recency (months)` | `recency` | `int` | Months since the donor's last donation. |
| `Frequency (times)` | `frequency` | `int` | Total number of prior donations. |
| `Monetary (c.c. blood)` | `monetary` | `int` | Total volume donated in c.c. (`= 250 × Frequency`; dropped from ML due to exact collinearity). |
| `Time (months)` | `time` | `int` | Months since the donor's first donation. |
| `whether he/she donated blood in March 2007` | `target` | `0 / 1` | Binary return indicator (`1` = donated in March 2007, `0` = did not). |

## 2. Blood Demand — Synthetic Demo (`data/synthetic/synthetic_demand.csv`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `date` | `YYYY-MM-DD` | Daily hospital demand/issue record date. |
| `blood_group` | `str` | ABO/Rh blood group (`O+`, `O-`, `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`). |
| `units_demanded` | `int` | Synthetic daily units requested/issued. |
| `data_origin` | `str` | Constant tag `SYNTHETIC_DEMO`. |

## 3. Blood Inventory — Synthetic Demo (`data/synthetic/synthetic_inventory.csv`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `batch_id` | `str` | Synthetic batch identifier (`SYN-...`). |
| `blood_group` | `str` | ABO/Rh blood group label. |
| `component` | `str` | Component label (illustrative: Whole Blood / Packed Red Cells). |
| `units_available` | `int` | Units available in the batch snapshot. |
| `collection_date` | `YYYY-MM-DD` | Synthetic collection date. |
| `expiry_date` | `YYYY-MM-DD` | Synthetic expiry date (42-day red-cell shelf-life illustration). |
| `storage_location` | `str` | Synthetic storage location label. |
| `data_origin` | `str` | Constant tag `SYNTHETIC_DEMO`. |

## 4. Stock Movements — Synthetic Demo (`data/synthetic/synthetic_inventory_movements.csv`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `date` | `YYYY-MM-DD` | Movement date. |
| `blood_group` | `str` | ABO/Rh blood group label. |
| `movement_type` | `str` | `Collection`, `Hospital Issue`, or `Expired`. |
| `direction` | `str` | `IN` or `OUT`. |
| `units` | `int` | Positive quantity of units moved. |
| `data_origin` | `str` | Constant tag `SYNTHETIC_DEMO`. |

## 5. Donation Campaigns — Synthetic Demo (`data/synthetic/synthetic_campaigns.csv`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `campaign_id` | `str` | Unique synthetic campaign ID. |
| `campaign_name` | `str` | Descriptive drive name. |
| `start_date` | `YYYY-MM-DD` | Campaign date. |
| `blood_group_focus` | `str` | Target focus label. |
| `invited_count` | `int` | Contacted donor count. |
| `attended_count` | `int` | Attended donor count. |
| `units_collected` | `int` | Synthetic units collected. |
| `response_rate` | `float` | `attended_count / invited_count`. |
| `collection_yield` | `float` | `units_collected / attended_count`. |
| `data_origin` | `str` | Constant tag `SYNTHETIC_DEMO`. |
