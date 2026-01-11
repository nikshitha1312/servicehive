"""
RAG Pipeline for AutoStream Agent
This module handles knowledge retrieval from the local knowledge base.
"""

import json
import os
from typing import List, Dict, Any


class KnowledgeBase:
    """Manages the AutoStream knowledge base for RAG retrieval."""
    
    def __init__(self, knowledge_path: str = None):
        """Initialize the knowledge base."""
        if knowledge_path is None:
            # Default path relative to this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            knowledge_path = os.path.join(current_dir, "..", "knowledge_base", "knowledge.json")
        
        self.knowledge_path = knowledge_path
        self.knowledge_data = self._load_knowledge()
        self.documents = self._prepare_documents()
    
    def _load_knowledge(self) -> Dict[str, Any]:
        """Load knowledge from JSON file."""
        with open(self.knowledge_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _prepare_documents(self) -> List[Dict[str, str]]:
        """Prepare documents for retrieval."""
        documents = []
        
        # Company info
        company = self.knowledge_data.get("company", {})
        documents.append({
            "content": f"Company: {company.get('name', 'AutoStream')}. {company.get('description', '')}",
            "type": "company_info"
        })
        
        # Pricing information
        pricing = self.knowledge_data.get("pricing", {})
        
        # Basic Plan
        basic = pricing.get("basic_plan", {})
        basic_features = ", ".join(basic.get("features", []))
        documents.append({
            "content": f"Basic Plan: {basic.get('price', '$29/month')}. Features: {basic_features}",
            "type": "pricing"
        })
        
        # Pro Plan
        pro = pricing.get("pro_plan", {})
        pro_features = ", ".join(pro.get("features", []))
        documents.append({
            "content": f"Pro Plan: {pro.get('price', '$79/month')}. Features: {pro_features}",
            "type": "pricing"
        })
        
        # All pricing summary
        documents.append({
            "content": f"AutoStream Pricing: Basic Plan at {basic.get('price', '$29/month')} ({basic_features}). Pro Plan at {pro.get('price', '$79/month')} ({pro_features}).",
            "type": "pricing"
        })
        
        # Policies
        policies = self.knowledge_data.get("policies", {})
        documents.append({
            "content": f"Refund Policy: {policies.get('refund_policy', 'No refunds after 7 days')}",
            "type": "policy"
        })
        documents.append({
            "content": f"Support: {policies.get('support', '24/7 support available only on Pro plan')}",
            "type": "policy"
        })
        
        # FAQ
        for faq in self.knowledge_data.get("faq", []):
            documents.append({
                "content": f"Q: {faq['question']} A: {faq['answer']}",
                "type": "faq"
            })
        
        return documents
    
    def search(self, query: str, top_k: int = 3) -> List[str]:
        """
        Simple keyword-based search for relevant documents.
        For production, this would use embeddings and vector similarity.
        """
        query_lower = query.lower()
        scored_docs = []
        
        # Keywords for different topics
        pricing_keywords = ["price", "pricing", "cost", "plan", "basic", "pro", "month", "$", "pay", "subscription"]
        policy_keywords = ["refund", "policy", "support", "help", "cancel"]
        feature_keywords = ["feature", "video", "resolution", "caption", "4k", "720p", "unlimited"]
        
        for doc in self.documents:
            content_lower = doc["content"].lower()
            score = 0
            
            # Check for query words in content
            query_words = query_lower.split()
            for word in query_words:
                if len(word) > 2 and word in content_lower:
                    score += 2
            
            # Boost based on document type and query keywords
            if doc["type"] == "pricing" and any(kw in query_lower for kw in pricing_keywords):
                score += 5
            if doc["type"] == "policy" and any(kw in query_lower for kw in policy_keywords):
                score += 5
            if any(kw in query_lower for kw in feature_keywords) and any(kw in content_lower for kw in feature_keywords):
                score += 3
            
            if score > 0:
                scored_docs.append((score, doc["content"]))
        
        # Sort by score and return top_k
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        return [doc[1] for doc in scored_docs[:top_k]]
    
    def get_pricing_info(self) -> str:
        """Get formatted pricing information."""
        pricing = self.knowledge_data.get("pricing", {})
        basic = pricing.get("basic_plan", {})
        pro = pricing.get("pro_plan", {})
        
        basic_features = "\n  - ".join(basic.get("features", []))
        pro_features = "\n  - ".join(pro.get("features", []))
        
        return f"""AutoStream Pricing:

**Basic Plan** - {basic.get('price', '$29/month')}
  - {basic_features}

**Pro Plan** - {pro.get('price', '$79/month')}
  - {pro_features}

Policies:
- {self.knowledge_data.get('policies', {}).get('refund_policy', 'No refunds after 7 days')}
- {self.knowledge_data.get('policies', {}).get('support', '24/7 support available only on Pro plan')}"""
    
    def get_all_context(self) -> str:
        """Get all knowledge base content as context."""
        return "\n\n".join([doc["content"] for doc in self.documents])


# Singleton instance
_knowledge_base = None

def get_knowledge_base() -> KnowledgeBase:
    """Get or create the knowledge base singleton."""
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = KnowledgeBase()
    return _knowledge_base


def retrieve_context(query: str) -> str:
    """Retrieve relevant context for a query."""
    kb = get_knowledge_base()
    results = kb.search(query)
    if results:
        return "\n\n".join(results)
    return kb.get_pricing_info()  # Default to pricing info


if __name__ == "__main__":
    # Test the RAG pipeline
    kb = KnowledgeBase()
    print("Knowledge Base loaded successfully!")
    print("\nTest Query: 'What are your pricing plans?'")
    results = kb.search("What are your pricing plans?")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result}")
