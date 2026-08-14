# Do this in order

## 1. Unzip
Extract the ZIP and open the folder in VS Code.

## 2. Install Python
Use Python 3.11 or newer.

## 3. Create environment
`python -m venv .venv`

Windows:
`.venv\Scripts\activate`

## 4. Install packages
`pip install -r requirements.txt`

## 5. Create .env
Copy `.env.example` to `.env` and enter the five platforms' credentials.

## 6. Prepare data
`python scripts/prepare_dataset.py`

This downloads a public SNAP dataset and creates a deterministic sample.

## 7. Load every platform
Run each command separately:
- `python scripts/load_database.py cognodb`
- `python scripts/load_database.py neo4j`
- `python scripts/load_database.py memgraph`
- `python scripts/load_database.py falkordb`
- `python scripts/load_database.py arangodb`

If a provider cannot fit the dataset, reduce DATASET_MAX_EDGES and rerun Step 6.

## 8. Run benchmark
Run:
- `python scripts/run_benchmark.py cognodb`
- `python scripts/run_benchmark.py neo4j`
- `python scripts/run_benchmark.py memgraph`
- `python scripts/run_benchmark.py falkordb`
- `python scripts/run_benchmark.py arangodb`

## 9. Create charts
`python scripts/summarize_results.py`

## 10. Fill the README
Use only real numbers from `results/`. Add the actual tier/resource details and every caveat.

## 11. Security check
Never upload `.env`, passwords, API keys, or credential-bearing URIs.

## 12. GitHub
Create a public repository and push the cleaned project.

## 13. Submit
Email the GitHub URL to hr@wexa.ai with subject:
`CognoDB Assignment 1 – Bhanu Prakash`

Do not claim the benchmark is complete until you have actually run it.
