"""
Editing Behavior Database for AI Editor V2.
Stores and queries creator editing observations (situation, action, context).
Acts as the knowledge base for Personal Editing Intelligence.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class BehaviorDatabase:
    """Firestore-backed database of creator editing behaviors."""

    def __init__(self, db: Any):
        self.db = db
        self.collection_name = "editing_behaviors"

    def record_behavior(
        self,
        situation: str,
        action: str,
        context: Dict[str, Any],
        creator_id: str = "default_creator"
    ) -> str:
        """Stores an observed editing decision triple (situation, action, context)."""
        doc_ref = self.db.collection(self.collection_name).document()
        payload = {
            "creator_id": creator_id,
            "situation": situation,
            "action": action,
            "context": context,
            "created_at": getattr(self.db, "SERVER_TIMESTAMP", None)
        }
        doc_ref.set(payload)
        logger.info(f"Recorded editing behavior [{doc_ref.id}]: {situation} -> {action}")
        return doc_ref.id

    def retrieve_similar_behaviors(
        self,
        current_situation_keywords: List[str],
        limit: int = 5,
        creator_id: str = "default_creator"
    ) -> List[Dict[str, Any]]:
        """Retrieves top-k relevant past editing behaviors based on situation match."""
        try:
            query = (
                self.db.collection(self.collection_name)
                .where("creator_id", "==", creator_id)
                .limit(50)
            )
            docs = query.stream()
            results = []

            for doc in docs:
                data = doc.to_dict()
                situation_text = (data.get("situation") or "").lower()

                # Calculate simple keyword overlap score
                score = sum(1 for kw in current_situation_keywords if kw.lower() in situation_text)
                results.append((score, data))

            # Sort by score descending
            results.sort(key=lambda x: x[0], reverse=True)
            top_results = [item[1] for item in results[:limit]]

            logger.info(f"Retrieved {len(top_results)} reference behaviors for context.")
            return top_results

        except Exception as e:
            logger.warning(f"Error querying behavior database: {str(e)}. Returning default behaviors.")
            return self._get_default_reference_behaviors()

    def _get_default_reference_behaviors(self) -> List[Dict[str, Any]]:
        """Fallback reference behaviors if database query returns empty."""
        return [
            {
                "situation": "Speaker introduces a key technical concept or formula",
                "action": "Apply 110% zoom-in over 2 seconds to highlight explanation",
                "context": {"type": "zoom", "target": "face_or_code"}
            },
            {
                "situation": "Long silence greater than 2 seconds with idle screen",
                "action": "Remove silence completely",
                "context": {"type": "cut", "operation": "remove"}
            },
            {
                "situation": "Repetitive code typing or compilation build waiting",
                "action": "Apply 4x-6x speed multiplier to maintain video pacing",
                "context": {"type": "speed_up", "multiplier": 4.0}
            }
        ]
