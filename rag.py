"""The same four RAG steps as 04_claude_anthropic/10_RAG/01_RAG.ipynb."""

import math
import re

import voyageai


# 1. Chunking: one question, its answer, and its heading belong together.
def chunk_by_question(document_text):
    chunks = []
    for section in re.split(r"(?m)(?=^## )", document_text):
        heading = re.search(r"(?m)^## (.+)", section)
        topic = heading.group(1).strip() if heading else "IT support"
        for question, answer in re.findall(
            r"^Q:\s*(.*?)\nA:\s*(.*?)(?=^Q:|\Z)", section, re.MULTILINE | re.DOTALL
        ):
            if not question.strip() or not answer.strip():
                raise ValueError("Every FAQ needs a question and an answer.")
            chunks.append({
                "id": f"FAQ-{len(chunks) + 1:02d}", "topic": topic,
                "content": f"## {topic}\nQ: {question.strip()}\nA: {answer.strip()}",
            })
    if not chunks:
        raise ValueError("No Q:/A: pairs found in the knowledge file.")
    return chunks


# 2. Embeddings: input_type distinguishes stored documents from search queries.
def generate_embedding(text, api_key, model="voyage-4-lite", input_type="document"):
    is_list = isinstance(text, list)
    texts = text if is_list else [text]
    client = voyageai.Client(api_key=api_key, timeout=30, max_retries=1)
    result = client.embed(texts, model=model, input_type=input_type)
    return result.embeddings if is_list else result.embeddings[0]


# 3. Vector store: a small, in-memory index, like the class in the RAG notebook.
# This is a teaching substitute for a vector DB, not a separate database server.
class VectorIndex:
    def __init__(self):
        self.documents = []
        self.vectors = []

    def add_documents(self, documents, vectors):
        if len(documents) != len(vectors) or not vectors:
            raise ValueError("Each document needs one embedding.")
        dimension = len(self.vectors[0]) if self.vectors else len(vectors[0])
        if dimension == 0 or any(len(vector) != dimension for vector in vectors):
            raise ValueError("All embeddings must have the same nonzero dimension.")
        self.documents.extend(documents)
        self.vectors.extend(vectors)

    def search(self, query_vector, k=3):
        if not self.vectors:
            return []
        if len(query_vector) != len(self.vectors[0]):
            raise ValueError("Use the same embedding model for questions and documents.")
        distances = [(self.cosine_distance(query_vector, vector), document)
                     for document, vector in zip(self.documents, self.vectors)]
        distances.sort(key=lambda item: item[0])
        return [(document, distance) for distance, document in distances[:k]]

    @staticmethod
    def cosine_distance(first, second):
        magnitude = math.sqrt(sum(x * x for x in first) * sum(x * x for x in second))
        if magnitude == 0:
            return 1.0
        similarity = sum(x * y for x, y in zip(first, second)) / magnitude
        return 1.0 - max(-1.0, min(1.0, similarity))


def build_index(document_text, api_key, model="voyage-4-lite"):
    chunks = chunk_by_question(document_text)
    vectors = generate_embedding([chunk["content"] for chunk in chunks], api_key, model, "document")
    store = VectorIndex()
    store.add_documents(chunks, vectors)
    return store


# 4. Semantic search: embed the question, then find its closest stored chunks.
def retrieve(question, store, api_key, model="voyage-4-lite"):
    query_embedding = generate_embedding(question, api_key, model, "query")
    return store.search(query_embedding, k=3)
