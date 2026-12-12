from fastapi import FastAPI
from pydantic import BaseModel
from src.agent import ComplianceRAGAgent, ComplianceDecision

app = FastAPI(title="RAG Compliance & Red-Team Evaluation API", version="1.0.0")
agent = ComplianceRAGAgent()


class QueryRequest(BaseModel):
    query: str


@app.get("/health")
def health_check():
    return {"status": "healthy", "vector_chunks": agent.store.collection.count()}


@app.post("/evaluate", response_model=ComplianceDecision)
def evaluate_query(payload: QueryRequest):
    return agent.evaluate(payload.query)
