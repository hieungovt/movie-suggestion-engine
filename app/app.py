import streamlit as st
from pipeline.pipeline import MovieRecommendationPipeline
from dotenv import load_dotenv

st.set_page_config(page_title="Movie Engine", layout="wide")

load_dotenv()


@st.cache_resource
def init_pipeline():
    return MovieRecommendationPipeline()


def normalize_results(raw):
    """Normalize pipeline output into a list of display-friendly dicts."""
    if raw is None:
        return []
    if isinstance(raw, str):
        return [{"title": raw}]
    if isinstance(raw, dict):
        return [raw]
    if isinstance(raw, (list, tuple)):
        items = []
        for item in raw:
            if isinstance(item, str):
                items.append({"title": item})
            elif isinstance(item, dict):
                items.append(item)
            else:
                items.append({"title": str(item)})
        return items
    return [{"title": str(raw)}]


def render_card(movie):
    title = movie.get("title") or movie.get("name") or "Untitled"
    year = movie.get("year") or movie.get("release_year")
    genres = movie.get("genres") or movie.get("genre")
    rating = movie.get("rating") or movie.get("score")
    overview = movie.get("overview") or movie.get("description")
    poster = movie.get("poster_url") or movie.get("poster")

    with st.container(border=True):
        cols = st.columns([1, 3])
        with cols[0]:
            if poster:
                st.image(poster, use_column_width=True)
            else:
                st.markdown("🎬")
        with cols[1]:
            st.markdown(f"**{title}**")
            meta_bits = []
            if year:
                meta_bits.append(str(year))
            if genres:
                if isinstance(genres, (list, tuple)):
                    meta_bits.append(", ".join(str(g) for g in genres))
                else:
                    meta_bits.append(str(genres))
            if rating:
                meta_bits.append(f"⭐ {rating}")
            if meta_bits:
                st.caption(" • ".join(meta_bits))
            if overview:
                st.write(overview)


pipeline = init_pipeline()

st.title("Movie Engine")
st.caption("Tell me the vibe, plot, or mood. I’ll find movies that match.")

with st.container():
    st.markdown("**Quick prompts**")
    prompt_cols = st.columns(4)
    quick_prompts = [
        "Space adventure with hope",
        "Cozy mystery on a rainy night",
        "Underdog sports story",
        "Smart sci-fi with big ideas",
    ]
    for idx, prompt in enumerate(quick_prompts):
        if prompt_cols[idx].button(prompt, use_container_width=True):
            st.session_state["query"] = prompt

query = st.text_input(
    "What are you in the mood for?",
    key="query",
    placeholder="e.g., 'I want a clever sci-fi movie with space exploration'",
)

with st.expander("Tweak your results", expanded=False):
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        min_year, max_year = st.slider("Release year", 1950, 2026, (1980, 2026))
    with col_b:
        min_rating = st.slider("Minimum rating", 0.0, 10.0, 6.5, 0.5)
    with col_c:
        diversity = st.slider("Variety vs similarity", 0, 100, 35)

st.divider()

if "results" not in st.session_state:
    st.session_state["results"] = []

if query:
    with st.spinner("Finding recommendations..."):
        raw = pipeline.recommend(
            query,
            min_year=min_year,
            max_year=max_year,
            min_rating=min_rating,
            diversity=diversity,
        )
        st.session_state["results"] = normalize_results(raw)

results = st.session_state["results"]
if results:
    st.markdown("### Recommendations")
    grid = st.columns(2)
    for idx, movie in enumerate(results):
        with grid[idx % 2]:
            render_card(movie)
else:
    st.info("Start with a prompt above or describe what you want to watch.")


