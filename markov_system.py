"""Implementasi Markov System murni Python dengan Context-Sensitive Transition Matrix."""

import random
from typing import Dict
from npc_state import ActionType, NPCState


class MarkovState:
    PATROL = "PATROL"
    FORAGING = "FORAGING"
    RESTING = "RESTING"
    COMBAT = "COMBAT"
    FLEEING = "FLEEING"


class MarkovDecisionAgent:
    """Rantai Markov adaptif dengan probabilitas transisi yang dimodulasi kondisi lingkungan."""

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)
        self.current_state: str = MarkovState.PATROL

        self.base_transitions: Dict[str, Dict[str, float]] = {
            MarkovState.PATROL: {
                MarkovState.PATROL: 0.40,
                MarkovState.FORAGING: 0.35,
                MarkovState.RESTING: 0.15,
                MarkovState.COMBAT: 0.05,
                MarkovState.FLEEING: 0.05,
            },
            MarkovState.FORAGING: {
                MarkovState.PATROL: 0.25,
                MarkovState.FORAGING: 0.45,
                MarkovState.RESTING: 0.20,
                MarkovState.COMBAT: 0.05,
                MarkovState.FLEEING: 0.05,
            },
            MarkovState.RESTING: {
                MarkovState.PATROL: 0.40,
                MarkovState.FORAGING: 0.30,
                MarkovState.RESTING: 0.20,
                MarkovState.COMBAT: 0.05,
                MarkovState.FLEEING: 0.05,
            },
            MarkovState.COMBAT: {
                MarkovState.PATROL: 0.10,
                MarkovState.FORAGING: 0.05,
                MarkovState.RESTING: 0.05,
                MarkovState.COMBAT: 0.50,
                MarkovState.FLEEING: 0.30,
            },
            MarkovState.FLEEING: {
                MarkovState.PATROL: 0.20,
                MarkovState.FORAGING: 0.10,
                MarkovState.RESTING: 0.20,
                MarkovState.COMBAT: 0.10,
                MarkovState.FLEEING: 0.40,
            },
        }

    def get_transition_probabilities(self, state: NPCState) -> Dict[str, float]:
        """Menghitung distribusi probabilitas transisi ke state berikutnya sesuai kondisi NPC."""
        base = self.base_transitions[self.current_state]
        multipliers = {
            MarkovState.PATROL: 1.0,
            MarkovState.FORAGING: 1.0,
            MarkovState.RESTING: 1.0,
            MarkovState.COMBAT: 1.0,
            MarkovState.FLEEING: 1.0,
        }

        if state.threat_distance < 15.0:
            if state.health < 30.0 or not state.has_weapon:
                multipliers[MarkovState.FLEEING] = 12.0
                multipliers[MarkovState.COMBAT] = 0.1
            else:
                multipliers[MarkovState.COMBAT] = 10.0
                multipliers[MarkovState.FLEEING] = 1.5
            multipliers[MarkovState.FORAGING] = 0.05
            multipliers[MarkovState.RESTING] = 0.05
            multipliers[MarkovState.PATROL] = 0.05
        elif state.threat_distance < 30.0:
            multipliers[MarkovState.COMBAT] = 2.5
            multipliers[MarkovState.FLEEING] = 1.8
        else:
            # Redam peluang tempur dan kabur saat tidak ada ancaman di sekitar NPC.
            multipliers[MarkovState.COMBAT] = 0.05
            multipliers[MarkovState.FLEEING] = 0.05

        if state.hunger > 60.0 and state.threat_distance >= 15.0:
            multipliers[MarkovState.FORAGING] = 6.0 if state.hunger > 75.0 else 3.5

        if (state.stamina < 30.0 or state.is_night) and state.threat_distance >= 15.0:
            multipliers[MarkovState.RESTING] = 6.0

        weighted = {s: base[s] * multipliers[s] for s in base}
        total = sum(weighted.values())
        if total <= 0.0:
            uniform = 1.0 / len(weighted)
            return {s: uniform for s in weighted}
        return {s: w / total for s, w in weighted.items()}

    def _sample_next_state(self, probabilities: Dict[str, float]) -> str:
        roll = self.rng.random()
        cumulative = 0.0
        for state_name, prob in probabilities.items():
            cumulative += prob
            if roll <= cumulative:
                return state_name
        return MarkovState.PATROL

    def decide(self, state: NPCState) -> ActionType:
        probs = self.get_transition_probabilities(state)
        self.current_state = self._sample_next_state(probs)

        if self.current_state == MarkovState.FLEEING:
            return ActionType.FLEE
        if self.current_state == MarkovState.COMBAT:
            return ActionType.ATTACK if (state.has_weapon and state.stamina > 20) else ActionType.DEFEND
        if self.current_state == MarkovState.FORAGING:
            return ActionType.EAT if (state.food_inventory > 0 and state.hunger > 50) else ActionType.FORAGE
        if self.current_state == MarkovState.RESTING:
            return ActionType.REST
        if state.stamina >= 40 and not state.is_night:
            return ActionType.GATHER_RESOURCES
        return ActionType.PATROL
