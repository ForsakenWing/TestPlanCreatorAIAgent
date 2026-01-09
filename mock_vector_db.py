from typing import List, Optional

class MockVectorDB:
    """
    Simulates a Vector Database that stores company standards and allows for semantic-like retrieval.
    In a real scenario, this would generate embeddings and use cosine similarity.
    """
    def __init__(self):
        self.documents = [
            "Standard 01: All password inputs must be tested for a minimum of 8 characters and special characters.",
            "Standard 02: File uploads must have a strict 5MB limit and support .jpg or .png only.",
            "Standard 03: All API endpoints must return a 401 Unauthorized error if the token is missing.",
            "Standard 04: UI buttons must have a loading state to prevent double-submissions.",
            "Standard 05: Unit tests must cover at least 80% of lines in core business logic modules.",
            "Standard 06: Integration tests must verify database transaction atomicity.",
            "Standard 07: E2E tests must be identifiable by 'data-testid' attributes in the DOM.",
            "Standard 08: All external API calls in unit tests must be mocked."
        ]

    def search(self, query: str, k: int = 3) -> str:
        """
        Retrives top-k relevant documents based on keyword matching (naive mock).
        """
        keywords = query.lower().split()
        scored_docs = []

        for doc in self.documents:
            score = sum(1 for word in keywords if word in doc.lower())
            if score > 0:
                scored_docs.append((score, doc))
        
        # Sort by score descending
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        
        # Get top k
        results = [doc for _, doc in scored_docs[:k]]
        
        if not results:
            return "No specific standards found matching the query."
        
        return "\n".join(results)

# Singleton instance for easy import
db = MockVectorDB()
