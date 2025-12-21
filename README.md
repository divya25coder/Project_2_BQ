Olist End-to-End Data Engineering & Analytics Project
1. Project Overview
This project is developed as part of the Module 2 Data Engineering Assignment. The goal is to design and implement an end-to-end data pipeline and analytics workflow that transforms raw data into business-ready insights.
The solution demonstrates the full lifecycle expected from a data engineering team: - Ingesting raw data from an external source - Designing and implementing a data warehouse (star schema) - Building an ELT pipeline with transformations and validations - Ensuring data quality - Enabling analytics and insights using Python - Communicating findings to both business and technical stakeholders
Dataset Used: Brazilian E-Commerce Dataset by Olist (Kaggle)
________________________________________
2. Architecture Overview
The architecture is designed to be modular, scalable, and aligned with modern data engineering best practices.
High-Level Architecture Flow
Kaggle Dataset → Python Ingestion → Google Cloud Storage (Raw Layer) → BigQuery External Tables → dbt Staging Models → dbt Fact & Dimension Tables → Python / Streamlit Analytics

Technology Stack & Justification

Layer	Tool	Reason for Choice
Ingestion	Python + Kaggle API	Flexible, reproducible, widely used
Storage	Google Cloud Storage	Cheap, scalable object storage
Warehouse	BigQuery	Serverless, scalable, SQL-based analytics
Transformation	Dbt	Version-controlled ELT, testing support
Orchestration	Meltano	Lightweight orchestration and dbt integration
Analytics	Python (pandas)	Exploratory analysis and metrics
Visualization	Streamlit	Rapid interactive dashboards
________________________________________
3. Environment Setup
3.1 Conda Environment
All project dependencies are managed using Conda.
conda env create --file prj-environment.yml
conda activate prj
________________________________________
4. Data Extraction (Kaggle → GCS)
4.1 Prerequisites
1.	Kaggle API Key
Kaggle → Account Settings → Create New Token → kaggle.json
2.	GCP Service Account Key
GCP Console → IAM → Service Accounts → Create Key (JSON)
3.	Google Cloud Storage Bucket
Example bucket name:
 	dsai2-olist-raw-dataaa
 	IAM Role required:
o	Storage Object Admin
________________________________________
4.2 Save Kaggle Credentials
mkdir -p ~/.kaggle
cp kaggle/kaggle.json ~/.kaggle/kaggle.json
________________________________________
4.3 Extract & Load Script Configuration
Update ingest_olist.py with your credentials:
# --- CONFIGURATION ---
KAGGLE_DATASET = "Olist_kaggle"
LOCAL_DOWNLOAD_PATH = "./temp_data"
GCS_BUCKET_NAME = "dsai2-olist-raw-dataaa"
GCS_DESTINATION_FOLDER = "raw/olist/"
GCP_KEY_PATH = "/home/divya/Project_2_BQ/project2-dsai-a84ab3bc90ea.json"


Run the command mentioned below to ingest data in GCS bucket:
python ingest_olist.py
Result: All CSV files are uploaded to GCS (Bucket) under raw/olist/.
________________________________________
5. Load Layer (GCS → BigQuery using Meltano + dbt)
5.1 Initialize Meltano
meltano init
cd Melt
meltano add utility dbt-bigquery

meltano invoke dbt-bigquery:initialize
•	This creates: - dbt project structure - dbt_project.yml - BigQuery profiles
•	It creates transform/profiles/bigquery/profiles.yml.
•	It sets up the basic folder structure (models etc.).
________________________________________
5.2 dbt External Tables Package
•	Right-click transform/ -> New File -> Name it packages.yml. (If package.yml is not available in \Melt\transform). Paste this content into transform/packages.yml:
•	packages:
  - package: dbt-labs/dbt_external_tables
    version: 0.12.0
________________________________________
5.3 dbt_project.yml Configuration 
Paste below content into transform/dbt_project.yml:
name: my_meltano_project
version: '1.0'
profile: meltano
config-version: 2
require-dbt-version: [">=1.0.0", "<2.0.0"]
flags:
  send_anonymous_usage_stats: False
  use_colors: True
model-paths:
- models
analysis-paths:
- analysis
test-paths:
- tests
seed-paths:
- data
macro-paths:
- macros
snapshot-paths:
- snapshots
target-path: target
log-path: logs
packages-install-path: dbt_packages
clean-targets:
- target
- dbt_packages
- logs
models:
  my_meltano_project: null
________________________________________
5.4 BigQuery Profile Configuration
Create transform/profiles/bigquery/profiles.yml(if does not exists)
Paste below content into transform/profiles/bigquery/profiles.yml:
•	Replace 'project: project2-dsai’ With your bigquery project id
•	Replace " /home/divya/Project_2_BQ/ project2-dsai-a84ab3bc90ea.json”
# transform/profiles/bigquery/profiles.yml
meltano:
  target: dev
  outputs:
    dev:
      type: bigquery
      method: service-account
      # These env_vars are standard for Meltano dbt-bigquery
      project: project2-dsai
      dataset: dbt_dev
      keyfile: /home/divya/Project_2_BQ/ project2-dsai-a84ab3bc90ea.json
      threads: 1
      timeout_seconds: 300
      location: US
      priority: interactive
________________________________________
________________________________________
5.5 Verify Setup
meltano invoke dbt-bigquery:debug
If you see "All checks passed!", you are ready to proceed with the next step
________________________________________
5.6. Install the dependencies:
•	Run this command in your terminal to download that package
       meltano invoke dbt-bigquery:deps
•	Success Indicator: You should see a message saying: Installing dbt-labs/dbt_external_tables Installed from version 0.12.0
________________________________________
5.7. Update /Melt/meltano.yml
•	Update only below block in /Melt/meltano.yml
•	Replace keyfile: project2-dsai-a84ab3bc90ea.json on with Google c loud keyfile
•	Replace project: project2-dsai with your bigquery project
version: 1
default_environment: dev
project_id: bc2fc2e0-77c9-4883-be67-a236b19c331f
environments:
- name: dev	
- name: staging
- name: prod
plugins:
  utilities:
  - name: dbt-bigquery
    variant: dbt-labs
    pip_url: dbt-core dbt-bigquery meltano-dbt-ext~=0.3.0
    config:
      keyfile: project2-dsai-6735d0357b0c.json
      project: project2-dsai
      dataset: dbt_dev
    commands:
      run-operation:
        args: run-operation
        description: Run a specific dbt operation macro

________________________________________
________________________________________
5.8 Define External Sources
•	create Melt/transform/models/staging/src_olist.yml (if not exist) (make sure to replace the projectid)
•	transform/models/staging/src_olist.yml
version: 2

sources:
  - name: olist_raw
    database: project2-dsai # <--- Replace with your GCP Project ID
    schema: olist_raw          # The dataset in BigQuery
    loader: gcs_external
    
    tables:
      # 1. Orders
      - name: orders
        description: "Raw orders data from GCS"
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_orders_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1
            allow_jagged_rows: true
            quote: '"'

      # 2. Customers (Repeat for other files in your screenshot)
      - name: customers
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_customers_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1
      
      # 3. Geolocation (Repeat for other files in your screenshot)
      - name: geolocation
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_geolocation_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1

      # 4. Order_items (Repeat for other files in your screenshot)
      - name: order_items
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_order_items_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1

      # 5. Payments (Repeat for other files in your screenshot)
      - name: payments
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_order_payments_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1

      # 6. Reviews (Repeat for other files in your screenshot)
      - name: reviews
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_order_reviews_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1
            allow_quoted_newlines: true  # <--- THIS IS THE MISSING LINE
            quote: '"' # Ensures it knows what quote character to use

      # 7. Products (Repeat for other files in your screenshot)
      - name: products
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_products_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1

      # 8. Sellers (Repeat for other files in your screenshot)
      - name: sellers
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/olist_sellers_dataset.csv"
          options:
            format: csv
            skip_leading_rows: 1

      # 9. Product Category Name Translation (Repeat for other files in your screenshot)
      - name: category_translation
        external:
          location: "gs://dsai2-olist-raw-dataaa/raw/olist/product_category_name_translation.csv"
          options:
            format: csv
            skip_leading_rows: 1
(Repeated for all 9 datasets)
Stage external tables:
Then, run below command to load data in BigQuery.
meltano invoke dbt-bigquery:run-operation stage_external_sources --args "{select: olist_raw}"
________________________________________
6. DBT Setup
6.1 Initialize dbt Project
md dbt
cd dbt
dbt init olist_analytics
Configuration
Database: Choose bigquery.
•	  Auth: Choose auth (recommended for local dev) or service_account.
•	  Project ID: Enter your GCP Project ID.
•	  Dataset: Enter the name of the target dataset where dbt will build your models (e.g., analytics or dbt_prod).
Response
` 14:02:47 Setting up your profile.
Which database would you like to use? [1] bigquery
(Don't see the one you want? https://docs.getdbt.com/docs/available-adapters)
Enter a number: 1

/Users/govindandhanasekaran/miniconda3/envs/prj/lib/python3.11/site-packages/google/cloud/aiplatform/models.py:52: FutureWarning: Support for google-cloud-storage < 3.0.0 will be removed in a future version of google-cloud-aiplatform. Please upgrade to google-cloud-storage >= 3.0.0.

from google.cloud.aiplatform.utils import gcs_utils
[1] oauth
[2] service_account

Desired authentication method option (enter a number): 1
project (GCP project id): stellar-verve-478012-n6
dataset (the name of your dbt dataset): olist_raw
threads (1 or more): 1
job_execution_timeout_seconds [300]:
[1] US
[2] EU
Desired location option (enter a number): 1

14:06:18 Profile olist_analytics written to /Users/govindandhanasekaran/.dbt/profiles.yml using target's profile_template.yml and your supplied values. Run 'dbt debug' to validate the connection.
________________________________________
6.2 Staging Models
Define Your Sources (Staging Layer)
We need to tell dbt where your raw Meltano data lives.
•	Create a file models/staging/sources.yml.
•	Define your raw tables (adjust database and schema to match your BigQuery setup).

Copy-paste the below content into sources.yml
sources:
  version: 2
sources:
  - name: olist_raw  
    database: project2-dsai  
    schema: olist_raw # Where Meltano loaded the data
    tables:
      - name: orders
      - name: order_items
      - name: products
      - name: customers
      - name: sellers
      - name: geolocation
      - name: payments
      - name: reviews
      - name: category_translation

Run staging layer:
   dbt run --select staging
      Result: 9 staging views created successfully.

You can see similar result once you run the command for successful; creation the sql under staging folder:
Example:
5:14:48 1 of 9 START sql view model olist_raw.stg_customers ............................ [RUN]
15:14:49 1 of 9 OK created sql view model olist_raw.stg_customers ....................... [CREATE VIEW (0 processed) in 1.49s]
15:14:49 2 of 9 START sql view model olist_raw.stg_geolocation .......................... [RUN]
15:14:51 2 of 9 OK created sql view model olist_raw.stg_geolocation ..................... [CREATE VIEW (0 processed) in 1.47s]
15:14:51 3 of 9 START sql view model olist_raw.stg_order_items .......................... [RUN]
15:14:52 3 of 9 OK created sql view model olist_raw.stg_order_items ..................... [CREATE VIEW (0 processed) in 1.43s]
15:14:52 4 of 9 START sql view model olist_raw.stg_order_payments ....................... [RUN]
15:14:54 4 of 9 OK created sql view model olist_raw.stg_order_payments .................. [CREATE VIEW (0 processed) in 1.43s]
15:14:54 5 of 9 START sql view model olist_raw.stg_order_reviews ........................ [RUN]
15:14:55 5 of 9 OK created sql view model olist_raw.stg_order_reviews ................... [CREATE VIEW (0 processed) in 1.43s]
15:14:55 6 of 9 START sql view model olist_raw.stg_orders ............................... [RUN]
15:14:57 6 of 9 OK created sql view model olist_raw.stg_orders .......................... [CREATE VIEW (0 processed) in 1.26s]
15:14:57 7 of 9 START sql view model olist_raw.stg_product_category_name_translation .... [RUN]
15:14:58 7 of 9 OK created sql view model olist_raw.stg_product_category_name_translation [CREATE VIEW (0 processed) in 1.60s]
15:14:58 8 of 9 START sql view model olist_raw.stg_products ............................. [RUN]
15:15:00 8 of 9 OK created sql view model olist_raw.stg_products ........................ [CREATE VIEW (0 processed) in 1.45s]
15:15:00 9 of 9 START sql view model olist_raw.stg_sellers .............................. [RUN]
15:15:01 9 of 9 OK created sql view model olist_raw.stg_sellers ......................... [CREATE VIEW (0 processed) in 1.42s]
15:15:01
15:15:01 Finished running 9 view models in 0 hours 0 minutes and 13.92 seconds (13.92s). 15:15:01
15:15:01 Completed successfully 15:15:01
15:15:01 Done. PASS=9 WARN=0 ERROR=0 SKIP=0 TOTAL=9

________________________________________
7. Data Warehouse Design (Star Schema)
A star schema was designed to support analytical queries efficiently and align with BI use cases.
Fact Tables
•	fct_orders – order-level metrics (order count, order status, timestamps)
•	fct_order_items – sales-level granularity (price, freight, quantity)
Dimension Tables
•	dim_customers – customer demographics and location
•	dim_products – product attributes and categories
•	dim_sellers – seller information
•	dim_geolocation – geographic attributes
•	dim_date – date attributes for time-based analysis
•	dim_payment 
•	dim_reviews
Schema Design Justification
•	Denormalized dimensions reduce join complexity
•	Fact tables optimized for aggregations
•	Supports common analytical queries (sales trends, customer behavior)
________________________________________
7.1 Fact & Dimension Tables
Created models: - dim_customers - dim_products - dim_sellers - dim_geolocation - dim_date - fct_orders - fct_order_items
________________________________________
7.2 Update dbt_project
•	Open dbt_project.yml
•	Find the models: section at the bottom of the file.

# Name your project! Project names should contain only lowercase characters
# and underscores. A good package name should reflect your organization's
# name or the intended use of these models

# Name your project! Project names should contain only lowercase characters
# and underscores. A good package name should reflect your organization's
# name or the intended use of these models
name: olist_analytics
version: '1.0.0'

# This setting configures which "profile" dbt uses for this project.
profile: 'olist_analytics'

# These configurations specify where dbt should look for different types of files.
# The `model-paths` config, for example, states that models in this project can be
# found in the "models/" directory. You probably won't need to change these!
model-paths: ["models"]
analysis-paths: ["analyses"]
test-paths: ["tests"]
seed-paths: ["seeds"]
macro-paths: ["macros"]
snapshot-paths: ["snapshots"]

clean-targets:         # directories to be removed by `dbt clean`
  - "target"
  - "dbt_packages"

# Configuring models
# Full documentation: https://docs.getdbt.com/docs/configuring-models

# In this example config, we tell dbt to build all models in the example/
# directory as views. These settings can be overridden in the individual model
# files using the `{{ config(...) }}` macro.
models:
  olist_analytics:
    staging:
      +materialized: view
      +schema: staging
    marts:
      +materialized: table
      +schema: analytics

Run full pipeline:
dbt run
Result: All fact and dimension tables created in BigQuery.
You can see similar window for an example:
16:13:20 1 of 16 START sql table model olist_raw_analytics.dim_date ..................... [RUN] 16:13:23 1 of 16 OK created sql table model olist_raw_analytics.dim_date ................ [CREATE TABLE (1.5k rows, 0 processed) in 2.81s] 16:13:23 2 of 16 START sql view model olist_raw_staging.stg_customers ................... [RUN] 16:13:24 2 of 16 OK created sql view model olist_raw_staging.stg_customers .............. [CREATE VIEW (0 processed) in 1.31s] 16:13:24 3 of 16 START sql view model olist_raw_staging.stg_geolocation ................. [RUN] 16:13:26 3 of 16 OK created sql view model olist_raw_staging.stg_geolocation ............ [CREATE VIEW (0 processed) in 1.39s] 16:13:26 4 of 16 START sql view model olist_raw_staging.stg_order_items ................. [RUN] 16:13:27 4 of 16 OK created sql view model olist_raw_staging.stg_order_items ............ [CREATE VIEW (0 processed) in 1.44s] 16:13:27 5 of 16 START sql view model olist_raw_staging.stg_order_payments .............. [RUN] 16:13:29 5 of 16 OK created sql view model olist_raw_staging.stg_order_payments ......... [CREATE VIEW (0 processed) in 1.62s] 16:13:29 6 of 16 START sql view model olist_raw_staging.stg_order_reviews ............... [RUN] 16:13:30 6 of 16 OK created sql view model olist_raw_staging.stg_order_reviews .......... [CREATE VIEW (0 processed) in 1.43s] 16:13:30 7 of 16 START sql view model olist_raw_staging.stg_orders ...................... [RUN] 16:13:32 7 of 16 OK created sql view model olist_raw_staging.stg_orders ................. [CREATE VIEW (0 processed) in 1.69s] 16:13:32 8 of 16 START sql view model olist_raw_staging.stg_product_category_name_translation [RUN] 16:13:33 8 of 16 OK created sql view model olist_raw_staging.stg_product_category_name_translation [CREATE VIEW (0 processed) in 1.18s] 16:13:33 9 of 16 START sql view model olist_raw_staging.stg_products .................... [RUN] 16:13:34 9 of 16 OK created sql view model olist_raw_staging.stg_products ............... [CREATE VIEW (0 processed) in 1.52s] 16:13:34 10 of 16 START sql view model olist_raw_staging.stg_sellers .................... [RUN] 16:13:36 10 of 16 OK created sql view model olist_raw_staging.stg_sellers ............... [CREATE VIEW (0 processed) in 1.23s] 16:13:36 11 of 16 START sql table model olist_raw_analytics.dim_customers ............... [RUN] 16:13:40 11 of 16 OK created sql table model olist_raw_analytics.dim_customers .......... [CREATE TABLE (96.1k rows, 8.6 MiB processed) in 4.40s] 16:13:40 12 of 16 START sql table model olist_raw_analytics.dim_geolocation ............. [RUN] 16:13:48 12 of 16 OK created sql table model olist_raw_analytics.dim_geolocation ........ [CREATE TABLE (19.0k rows, 58.4 MiB processed) in 7.78s] 16:13:48 13 of 16 START sql table model olist_raw_analytics.fct_order_items ............. [RUN] 16:13:55 13 of 16 OK created sql table model olist_raw_analytics.fct_order_items ........ [CREATE TABLE (112.7k rows, 31.6 MiB processed) in 6.90s] 16:13:55 14 of 16 START sql table model olist_raw_analytics.fct_orders .................. [RUN] 16:14:00 14 of 16 OK created sql table model olist_raw_analytics.fct_orders ............. [CREATE TABLE (99.4k rows, 16.8 MiB processed) in 4.77s] 16:14:00 15 of 16 START sql table model olist_raw_analytics.dim_products ................ [RUN] 16:14:05 15 of 16 OK created sql table model olist_raw_analytics.dim_products ........... [CREATE TABLE (33.0k rows, 2.3 MiB processed) in 4.91s] 16:14:05 16 of 16 START sql table model olist_raw_analytics.dim_sellers ................. [RUN] 16:14:08 16 of 16 OK created sql table model olist_raw_analytics.dim_sellers ............ [CREATE TABLE (3.1k rows, 170.5 KiB processed) in 3.27s] 16:14:08
16:14:08 Finished running 7 table models, 9 view models in 0 hours 0 minutes and 51.38 seconds (51.38s). 16:14:08
16:14:08 Completed successfully 16:14:08
16:14:08 Done. PASS=16 WARN=0 ERROR=0 SKIP=0 TOTAL=16

________________________________________
8. ELT Pipeline Implementation
Transformations
•	Raw CSV data exposed as external tables in BigQuery
•	Cleaned and standardized in dbt staging models
•	Business logic applied in marts layer
Derived Metrics
•	Total order value
•	Revenue by product category
•	Order lifecycle durations
All transformations are version-controlled using dbt and executed directly in BigQuery.
________________________________________
9. Data Quality Testing
Data quality checks were implemented using dbt tests and SQL logic.
Implemented Checks
•	Not Null Tests: Primary keys and critical fields
•	Uniqueness Tests: Order IDs, Customer IDs
•	Referential Integrity: Foreign keys between fact and dimension tables
•	Business Logic Validation:
o	Order dates precede delivery dates
o	Order values are non-negative
These checks ensure analytical reliability and trust in downstream reporting.
________________________________________
10. Data Analysis with Python
Python was used to analyze curated tables from BigQuery.
Analysis Performed
•	Monthly sales trends
•	Top-selling products
•	Customer segmentation based on purchase frequency and value
Tools Used: - pandas - SQLAlchemy (BigQuery connection) - Jupyter Notebook
________________________________________
11. Data Visualization
A Streamlit dashboard was developed to present insights interactively:
streamlit run dashboard.py
Key visuals include: - Sales trends over time - Product and category performance - Geographic customer distribution
________________________________________
12. Executive Stakeholder Presentation
The final output is tailored for a mixed audience of business and technical executives.
Executive Summary
•	Business problem: understanding sales and customer behavior
•	Solution: scalable cloud-based analytics pipeline
•	Impact: faster insights, reliable metrics, decision support
Business Value
•	Enables data-driven decision making
•	Improves reporting efficiency
•	Scalable for future data growth
Risks & Mitigation
Risk	Mitigation
Data quality issues	Automated dbt tests
Cost overruns	External tables + selective materialization
Scalability	Serverless BigQuery architecture
________________________________________
13. Deliverables
•	GitHub repository (single main branch)
•	End-to-end pipeline code
•	dbt models and tests
•	Python notebooks for analysis
•	Python notebook for Great Expectations
•	Streamlit dashboard
•	Project documentation and presentation slides
________________________________________
14. Conclusion
This project fulfills all Module 2 assignment requirements, demonstrating strong data engineering fundamentals, scalable architecture, and the ability to translate technical work into business value.

