# Movie Engine

Movie Engine is a Streamlit app that recommends movies from a local Chroma vector store using a Groq-backed LLM and a TMDB-style dataset. It supports natural-language prompts plus filters for release year, rating, and variety.

## Features

- Natural-language movie recommendations powered by Groq + LangChain
- Retrieval-augmented generation (Chroma + sentence-transformers embeddings)
- Streamlit UI with quick prompts, filters, and rich movie cards
- Offline-ready recommendations once `chroma_db/` is built

## Project layout

- `app/app.py` - Streamlit UI
- `pipeline/pipeline.py` - Recommendation pipeline + metadata enrichment
- `pipeline/build_pipeline.py` - Builds the vector store from the dataset
- `src/data_loader.py` - Dataset preprocessing
- `src/vector_store.py` - Chroma build/load
- `src/recommender.py` - LLM + retriever chain
- `data/movies_update.csv` - Source dataset (TMDB-style)
- `data/movies_processed.csv` - Processed text used for embeddings
- `chroma_db/` - Persisted vector store (committed for deployment)

## Dataset used

The app uses `data/movies_update.csv`, a TMDB-style movie dataset with fields like `original_title`, `overview`, `genres_list`, `release_date`, and `vote_average`.  
During preprocessing, we create `data/movies_processed.csv` with a single `combined_info` column that concatenates title, overview, and genres. This is the text embedded into the Chroma vector store.

## Installation

1) Create and activate a virtual environment (Windows PowerShell example):
```
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2) Install dependencies:
```
python -m pip install -r requirements.txt
```

3) Create a `.env` file (or set environment variables) with your Groq key:
```
GROQ_API_KEY=your_key_here
```

## Build the vector store (one-time)

If `chroma_db/` is already present, you can skip this step.  
Otherwise, build it from the dataset:
```
python pipeline/build_pipeline.py
```

This will:
1) Load `data/movies_update.csv`
2) Create `data/movies_processed.csv`
3) Build and persist the Chroma DB in `chroma_db/`

## Run the app locally

From the repo root:
```
python -m streamlit run app/app.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`).

## How recommendations work (step-by-step)

1) **User query**: The prompt and filter values are sent to the pipeline.
2) **Retriever search**: Chroma finds relevant movie documents.
3) **LLM generation**: Groq + LangChain produces 3 numbered recommendations.
4) **Title parsing**: The pipeline extracts movie titles from the LLM response.
5) **Metadata match**: Titles are matched to dataset rows for year/genre/rating.
6) **UI render**: Streamlit displays cards with movie info and filter compliance.

## Output

For each query, the app returns:
- Exactly 3 recommendations in a numbered list (LLM response)
- Rich movie cards with title, year, genres, rating, and overview (when matched)
- Filtered results if the year/rating sliders are set

## Deploy to Streamlit Community Cloud

1) Push this repo to GitHub.
2) In Streamlit Cloud, create a new app and select this repo.
3) Set the entrypoint to: `app/app.py`.
4) Add the secret `GROQ_API_KEY` in Streamlit Cloud settings.
5) Deploy.

Because `chroma_db/` is committed, the app starts immediately without rebuilding embeddings.

## Notes

- If you change the dataset, re-run `python pipeline/build_pipeline.py` and commit the new `chroma_db/`.
- If you want poster images, integrate a TMDB API lookup in the pipeline or UI.
