"""Hybrid retrieval combining structured, semantic, metadata-filtered, and URL search."""

import re
from typing import Any, Dict, List, Set

from app.rag.store import PortfolioVectorStore

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "personal_profile": ["who is", "about", "background", "bio", "introduce", "location", "language", "vihaan"],
    "education": ["education", "study", "studied", "college", "university", "vit", "vellore", "cgpa", "gpa", "semester", "school", "12th", "cbse", "coursework", "degree"],
    "technical_skills": ["skill", "skills", "tech stack", "stack", "language", "languages", "programming", "framework", "database", "tools", "cloud", "aws", "docker", "python", "java", "c++"],
    "projects": ["project", "projects", "built", "build", "fresh", "nutrimenu", "x-ray", "xray", "chest", "fix_master", "fixplz", "inventory", "dashboard", "extension", "simulator", "scheduler"],
    "internships": ["intern", "internship", "carbonetics", "summer 2026", "work experience", "industry"],
    "professional_experience": ["experience", "ambassador", "google student", "leadership", "work", "career", "role"],
    "certifications": ["cert", "certificate", "certification", "certifications", "cs50", "nptel", "udemy", "credly", "aws academy", "verified"],
    "achievements": ["achievement", "achievements", "award", "awards", "honor", "accomplishment", "pypi"],
    "github_repositories": ["github", "repo", "repository", "repositories", "source code", "codeclosed"],
    "social_media_links": ["social", "linkedin", "github", "profile", "profiles", "links"],
    "contact_information": ["contact", "email", "mail", "phone", "reach", "hire", "connect"],
    "resume": ["resume", "cv", "download", "pdf"],
}


def detect_target_categories(query: str) -> List[str]:
    """Identify relevant knowledge base categories from query terms."""
    q_lower = query.lower()
    matched: List[str] = []
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in q_lower for kw in keywords):
            matched.append(category)
    return matched


def _tokenize(text: str) -> Set[str]:
    return set(re.findall(r"[a-z0-9_+.#-]+", text.lower()))


class HybridRetriever:
    """Combines structured exact-fact lookup, semantic search, metadata filtering, and URL matching."""

    def __init__(self, store: PortfolioVectorStore, records: List[Dict[str, Any]]) -> None:
        self.store = store
        self.records = records
        self.records_by_id = {str(r["id"]): r for r in records}

    def refresh_records(self, records: List[Dict[str, Any]]) -> None:
        """Update in-memory structured records after re-ingestion."""
        self.records = records
        self.records_by_id = {str(r["id"]): r for r in records}

    def _structured_lookup(self, query: str, limit: int = 4) -> List[Dict[str, Any]]:
        """Score structured records directly for exact factual & keyword matches."""
        q_lower = query.lower()
        q_tokens = _tokenize(query)
        scored: List[Dict[str, Any]] = []

        for rec in self.records:
            title = str(rec.get("title", ""))
            content = str(rec.get("content", ""))
            category = str(rec.get("category", ""))
            meta_str = str(rec.get("metadata", ""))
            haystack = f"{title} {category} {content} {meta_str}".lower()
            h_tokens = _tokenize(haystack)

            overlap = len(q_tokens & h_tokens)
            phrase_bonus = 0.0
            for token in q_tokens:
                if len(token) >= 3 and token in title.lower():
                    phrase_bonus += 0.25
            if "cgpa" in q_lower and "9.26" in haystack:
                phrase_bonus += 0.45
            if any(k in q_lower for k in ["github", "linkedin", "email", "resume"]) and category in {
                "social_media_links",
                "contact_information",
                "github_repositories",
                "resume",
            }:
                phrase_bonus += 0.4

            score = min(0.99, (overlap / max(len(q_tokens), 1)) * 0.65 + phrase_bonus)
            if score >= 0.28:
                scored.append(
                    {
                        "record_id": str(rec["id"]),
                        "title": title,
                        "category": category,
                        "source_url": str(rec.get("source_url", "https://vihaanvarshney.com/")),
                        "content": content,
                        "score": round(score, 4),
                        "retrieval_method": "structured",
                        "metadata": rec.get("metadata", {}) or {},
                    }
                )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:limit]

    def _url_retrieval(self, query: str) -> List[Dict[str, Any]]:
        """Retrieve link-bearing records when the user asks for URLs, repos, or profiles."""
        q_lower = query.lower()
        url_triggers = ["link", "url", "github", "linkedin", "resume", "cv", "pypi", "live", "demo", "repo", "contact", "email", "social", "certificate"]
        if not any(trigger in q_lower for trigger in url_triggers):
            return []

        hits: List[Dict[str, Any]] = []
        for rec in self.records:
            url = str(rec.get("source_url", ""))
            if not url:
                continue
            cat = str(rec.get("category", ""))
            if cat in {"social_media_links", "contact_information", "github_repositories", "resume"}:
                hits.append(
                    {
                        "record_id": str(rec["id"]),
                        "title": str(rec.get("title", "")),
                        "category": cat,
                        "source_url": url,
                        "content": str(rec.get("content", "")),
                        "score": 0.78,
                        "retrieval_method": "url",
                        "metadata": rec.get("metadata", {}) or {},
                    }
                )
        return hits

    def retrieve(self, query: str, top_k: int = 6) -> List[Dict[str, Any]]:
        """Execute hybrid retrieval and fuse deduplicated results."""
        candidates: Dict[str, Dict[str, Any]] = {}

        def _merge(items: List[Dict[str, Any]], method_label: str, boost: float = 0.0) -> None:
            for item in items:
                rid = str(item["record_id"])
                score = min(1.0, float(item.get("score", 0.0)) + boost)
                existing = candidates.get(rid)
                if existing is None or score > existing["score"]:
                    merged_methods = (
                        f"{existing['retrieval_method']}+{method_label}"
                        if existing and method_label not in existing["retrieval_method"]
                        else item.get("retrieval_method", method_label)
                    )
                    candidates[rid] = {
                        **item,
                        "score": round(score, 4),
                        "retrieval_method": merged_methods,
                    }

        # Compute query embedding once on CPU and reuse across semantic + filtered search
        query_embedding = self.store.embedder.embed_query(query)

        # 1. Semantic vector search
        semantic_hits = self.store.query(query, n_results=top_k, query_embedding=query_embedding)
        _merge(semantic_hits, "semantic")

        # 2. Metadata-filtered search when category intents are detected
        target_categories = detect_target_categories(query)
        if target_categories:
            where_filter = (
                {"category": target_categories[0]}
                if len(target_categories) == 1
                else {"category": {"$in": target_categories}}
            )
            filtered_hits = self.store.query(
                query, n_results=top_k, where=where_filter, query_embedding=query_embedding
            )
            _merge(filtered_hits, "metadata_filter", boost=0.08)

        # 3. Structured exact-fact lookup
        structured_hits = self._structured_lookup(query, limit=4)
        _merge(structured_hits, "structured", boost=0.05)

        # 4. URL retrieval for links/profiles/resources
        url_hits = self._url_retrieval(query)
        _merge(url_hits, "url")

        ranked = sorted(candidates.values(), key=lambda item: item["score"], reverse=True)
        return ranked[:top_k]
