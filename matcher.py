"""
Resume Matcher Module
Uses TF-IDF and Cosine Similarity to rank resumes by relevance to a query.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def find_matching_resumes(
    query: str,
    resume_texts: dict[str, str],
    top_n: int = 5
) -> list[dict]:
    """
    Find the top N resumes most relevant to the given query.

    Args:
        query: The search query (e.g., "python developer with 3 years experience")
        resume_texts: Dict mapping filename -> extracted resume text
        top_n: Number of top matches to return

    Returns:
        List of dicts with keys: filename, score, excerpt
    """
    if not resume_texts:
        return []

    filenames = list(resume_texts.keys())
    texts = list(resume_texts.values())

    # Combine query with resume texts for TF-IDF vectorization
    all_texts = [query] + texts

    # Create TF-IDF matrix
    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=5000,
        ngram_range=(1, 2),  # Use unigrams and bigrams for better matching
        min_df=1,
        max_df=0.95
    )

    tfidf_matrix = vectorizer.fit_transform(all_texts)

    # Compute cosine similarity between query (index 0) and all resumes
    query_vector = tfidf_matrix[0:1]
    resume_vectors = tfidf_matrix[1:]
    similarities = cosine_similarity(query_vector, resume_vectors).flatten()

    # Create results with scores
    results = []
    for i, (filename, score) in enumerate(zip(filenames, similarities)):
        if score > 0.0:  # Only include resumes with some relevance
            excerpt = _extract_relevant_excerpt(query, texts[i])
            results.append({
                "filename": filename,
                "score": round(float(score) * 100, 1),  # Convert to percentage
                "excerpt": excerpt
            })

    # Sort by score descending
    results.sort(key=lambda x: x["score"], reverse=True)

    return results[:top_n]


def _extract_relevant_excerpt(query: str, text: str, max_length: int = 250) -> str:
    """
    Extract a relevant excerpt from the resume text based on query keywords.
    """
    query_words = set(query.lower().split())
    lines = text.split("\n")

    # Score each line by how many query words it contains
    scored_lines = []
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped or len(line_stripped) < 10:
            continue
        line_lower = line_stripped.lower()
        word_count = sum(1 for w in query_words if w in line_lower)
        if word_count > 0:
            scored_lines.append((word_count, line_stripped))

    # Sort by relevance and take top lines
    scored_lines.sort(key=lambda x: x[0], reverse=True)

    if scored_lines:
        excerpt_parts = []
        total_len = 0
        for _, line in scored_lines:
            if total_len + len(line) > max_length:
                break
            excerpt_parts.append(line)
            total_len += len(line)
        return " ... ".join(excerpt_parts) if excerpt_parts else text[:max_length]
    else:
        # Fallback: return the beginning of the resume
        return text[:max_length].strip() + "..."
