from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class DomainConfig:
    domain_id: str
    embedding_model: str
    skill_taxonomy: List[str]
    scoring_weights: Tuple[float, float, float]

    def __post_init__(self):
        self.skill_taxonomy = [s.lower().strip() for s in self.skill_taxonomy]
        total = sum(self.scoring_weights)
        if not (0.99 <= total <= 1.01):
            raise ValueError(
                f"DomainConfig '{self.domain_id}': scoring_weights must sum to 1.0, "
                f"got {total:.3f}"
            )

    @property
    def semantic_weight(self) -> float:
        return self.scoring_weights[0]

    @property
    def skill_weight(self) -> float:
        return self.scoring_weights[1]

    @property
    def experience_weight(self) -> float:
        return self.scoring_weights[2]

    def skill_set(self) -> set:
        return set(self.skill_taxonomy)