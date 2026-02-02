import os
import re
from typing import Any, Dict, List, Optional

import pandas as pd

from src.vector_store import VectorStoreBuilder
from src.recommender import MoiveRecommender
from config.config import GROQ_API_KEY, MODEL_NAME
from utils.logger import get_logger
from utils.custom_exception import CustomException

logger = get_logger(__name__)

class MovieRecommendationPipeline:
    def __init__(self, persist_dir: str = "chroma_db", metadata_path: str = "data/movies_update.csv"):
        try:
            logger.info("Initializing Recommendation Pipeline")

            vector_builder = VectorStoreBuilder(csv_path="", persist_dir=persist_dir)

            retriever = vector_builder.load_vector_store().as_retriever()

            self.recommender = MoiveRecommender(retriever, GROQ_API_KEY, MODEL_NAME)
            self.movie_index = self._load_metadata(metadata_path)

            logger.info("Pipeline initialized successfully...")

        except Exception as e:
            logger.error(f"Failed to intialize pipeline {str(e)}")
            raise CustomException("Error during pipeline intialization", e)
        
    def recommend(
        self,
        query: str,
        min_year: Optional[int] = None,
        max_year: Optional[int] = None,
        min_rating: Optional[float] = None,
        diversity: Optional[int] = None,
        max_results: int = 6,
    ) -> Any:
        try:
            logger.info(f"Recived a query {query}")

            effective_query = self._build_query(
                query=query,
                min_year=min_year,
                max_year=max_year,
                min_rating=min_rating,
                diversity=diversity,
            )
            recommendation = self.recommender.get_recommendation(effective_query)
            titles = self._extract_titles(recommendation)
            if titles:
                results = self._build_results(
                    titles,
                    min_year=min_year,
                    max_year=max_year,
                    min_rating=min_rating,
                    max_results=max_results,
                )
                if results:
                    return results

            logger.info("Recommendation generated sucesfulyy...")
            return recommendation
        except Exception as e:
            logger.error(f"Failed to get recommendation {str(e)}")
            raise CustomException("Error during getting recommendation", e)

    def _load_metadata(self, metadata_path: str) -> Dict[str, Dict[str, Any]]:
        if not metadata_path or not os.path.exists(metadata_path):
            logger.warning("Metadata file not found; structured cards may be limited.")
            return {}

        df = pd.read_csv(metadata_path, encoding="utf-8", on_bad_lines="skip")
        if "release_date" in df.columns:
            df["release_year"] = pd.to_datetime(df["release_date"], errors="coerce").dt.year

        index: Dict[str, Dict[str, Any]] = {}
        for row in df.itertuples(index=False):
            title = getattr(row, "original_title", None) or getattr(row, "title", None)
            if not title:
                continue
            normalized = self._normalize_title(title)
            index[normalized] = {
                "title": title,
                "overview": getattr(row, "overview", None),
                "genres": self._parse_genres(getattr(row, "genres_list", None)),
                "year": getattr(row, "release_year", None),
                "rating": getattr(row, "vote_average", None),
            }
        return index

    def _normalize_title(self, title: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", title.lower())

    def _parse_genres(self, value: Optional[str]) -> Optional[List[str]]:
        if value is None or value == "":
            return None
        if isinstance(value, list):
            return value
        text = str(value)
        if text.startswith("[") and text.endswith("]"):
            try:
                import ast

                parsed = ast.literal_eval(text)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed]
            except (ValueError, SyntaxError):
                return [text]
        return [text]

    def _build_query(
        self,
        query: str,
        min_year: Optional[int],
        max_year: Optional[int],
        min_rating: Optional[float],
        diversity: Optional[int],
    ) -> str:
        constraints = []
        if min_year is not None and max_year is not None:
            constraints.append(f"Release year between {min_year} and {max_year}.")
        if min_rating is not None:
            constraints.append(f"Minimum rating {min_rating}.")
        if diversity is not None:
            constraints.append(self._diversity_hint(diversity))
        if not constraints:
            return query
        return f"{query}\nConstraints: {' '.join(constraints)}"

    def _diversity_hint(self, diversity: int) -> str:
        if diversity <= 25:
            return "Favor highly similar picks."
        if diversity <= 60:
            return "Balance similar and diverse picks."
        return "Favor diverse picks."

    def _extract_titles(self, recommendation: str) -> List[str]:
        if not recommendation:
            return []
        titles: List[str] = []
        for line in recommendation.splitlines():
            match = re.match(r"^\s*\d+[\.\)]\s*(.+)$", line)
            if not match:
                continue
            chunk = match.group(1).strip()
            chunk = re.split(r"[-:]", chunk, maxsplit=1)[0].strip()
            chunk = re.sub(r"\s*\(.*?\)\s*$", "", chunk).strip()
            if chunk:
                titles.append(chunk)
        return titles

    def _build_results(
        self,
        titles: List[str],
        min_year: Optional[int],
        max_year: Optional[int],
        min_rating: Optional[float],
        max_results: int,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        apply_filters = any(value is not None for value in [min_year, max_year, min_rating])
        for title in titles:
            normalized = self._normalize_title(title)
            movie = self.movie_index.get(normalized)
            if movie:
                if not self._passes_filters(movie, min_year, max_year, min_rating):
                    continue
                results.append(movie)
            elif not apply_filters:
                results.append({"title": title})
            if len(results) >= max_results:
                break
        return results

    def _passes_filters(
        self,
        movie: Dict[str, Any],
        min_year: Optional[int],
        max_year: Optional[int],
        min_rating: Optional[float],
    ) -> bool:
        year = movie.get("year")
        rating = movie.get("rating")
        if min_year is not None:
            if year is None or pd.isna(year) or year < min_year:
                return False
        if max_year is not None:
            if year is None or pd.isna(year) or year > max_year:
                return False
        if min_rating is not None:
            if rating is None or pd.isna(rating):
                return False
            try:
                if float(rating) < float(min_rating):
                    return False
            except (TypeError, ValueError):
                return False
        return True
        


        
