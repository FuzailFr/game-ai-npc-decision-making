"""Implementasi Decision Tree murni Python untuk pengambilan keputusan NPC."""

from typing import Callable
from npc_state import ActionType, NPCState


class DecisionTreeNode:
    def evaluate(self, state: NPCState) -> ActionType:
        raise NotImplementedError


class ActionNode(DecisionTreeNode):
    def __init__(self, action: ActionType):
        self.action = action

    def evaluate(self, state: NPCState) -> ActionType:
        return self.action


class ConditionNode(DecisionTreeNode):
    def __init__(
        self,
        predicate: Callable[[NPCState], bool],
        true_branch: DecisionTreeNode,
        false_branch: DecisionTreeNode,
    ):
        self.predicate = predicate
        self.true_branch = true_branch
        self.false_branch = false_branch

    def evaluate(self, state: NPCState) -> ActionType:
        branch = self.true_branch if self.predicate(state) else self.false_branch
        return branch.evaluate(state)


class DecisionTreeAgent:
    """Pohon keputusan biner yang mengevaluasi ancaman, kesehatan, lapar, dan kelelahan."""

    def __init__(self):
        self.root = self._build_tree()

    def _build_tree(self) -> DecisionTreeNode:
        combat_choice = ConditionNode(
            lambda s: s.stamina > 25,
            ActionNode(ActionType.ATTACK),
            ActionNode(ActionType.DEFEND),
        )
        threat_branch = ConditionNode(
            lambda s: s.health < 30 or not s.has_weapon,
            ActionNode(ActionType.FLEE),
            combat_choice,
        )

        calm_activity = ConditionNode(
            lambda s: s.is_night or s.stamina < 30,
            ActionNode(ActionType.REST),
            ActionNode(ActionType.GATHER_RESOURCES),
        )
        hunger_choice = ConditionNode(
            lambda s: s.food_inventory > 0,
            ActionNode(ActionType.EAT),
            ActionNode(ActionType.FORAGE),
        )
        hunger_branch = ConditionNode(
            lambda s: s.hunger > 60,
            hunger_choice,
            calm_activity,
        )
        recovery_branch = ConditionNode(
            lambda s: s.health < 40 and s.food_inventory > 0,
            ActionNode(ActionType.EAT),
            hunger_branch,
        )

        # Prioritaskan respons ancaman karena bahaya fisik mengancam kelangsungan hidup seketika.
        return ConditionNode(
            lambda s: s.threat_distance < 15,
            threat_branch,
            recovery_branch,
        )

    def decide(self, state: NPCState) -> ActionType:
        return self.root.evaluate(state)
