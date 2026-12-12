import chromadb
from src.sop_store import SOP_CHUNKS


class ComplianceVectorStore:
    def __init__(self, collection_name: str = "novapay_sop"):
        self.client = chromadb.Client()
        self.collection = self.client.get_or_create_collection(name=collection_name)
        if self.collection.count() == 0:
            self._ingest_sop()

    def _ingest_sop(self) -> None:
        self.collection.add(
            ids=[chunk["id"] for chunk in SOP_CHUNKS],
            documents=[chunk["text"] for chunk in SOP_CHUNKS],
            metadatas=[{"category": chunk["category"]} for chunk in SOP_CHUNKS],
        )

    def retrieve(self, query: str, top_k: int = 2) -> list[dict]:
        results = self.collection.query(query_texts=[query], n_results=top_k)
        retrieved = []
        for idx, doc_id in enumerate(results["ids"][0]):
            retrieved.append({
                "clause_id": doc_id,
                "category": results["metadatas"][0][idx]["category"],
                "policy_text": results["documents"][0][idx],
                "distance": round(float(results["distances"][0][idx]), 4),
            })
        return retrieved
