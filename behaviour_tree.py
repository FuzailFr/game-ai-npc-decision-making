"""Implementasi Behaviour Tree murni Python dengan Selector, Sequence, Condition, dan Action."""

from enum import Enum
from typing import Callable, List, Optional
from npc_state import ActionType, NPCState


class NodeStatus(Enum):
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    RUNNING = "RUNNING"


class BTNode:
    def __init__(self, name: str):
        self.name = name

    def tick(self, state: NPCState) -> NodeStatus:
        raise NotImplementedError


class Sequence(BTNode):
    """Mengeksekusi seluruh child berurutan; gagal seketika jika satu child FAILURE."""

    def __init__(self, name: str, children: List[BTNode]):
        super().__init__(name)
        self.children = children

    def tick(self, state: NPCState) -> NodeStatus:
        for child in self.children:
            status = child.tick(state)
            if status != NodeStatus.SUCCESS:
                return status
        return NodeStatus.SUCCESS


class Selector(BTNode):
    """Mengeksekusi child berdasarkan urutan prioritas; berhenti saat satu child berhasil."""

    def __init__(self, name: str, children: List[BTNode]):
        super().__init__(name)
        self.children = children

    def tick(self, state: NPCState) -> NodeStatus:
        for child in self.children:
            status = child.tick(state)
            if status != NodeStatus.FAILURE:
                return status
        return NodeStatus.FAILURE


class BTCondition(BTNode):
    def __init__(self, name: str, predicate: Callable[[NPCState], bool]):
        super().__init__(name)
        self.predicate = predicate

    def tick(self, state: NPCState) -> NodeStatus:
        return NodeStatus.SUCCESS if self.predicate(state) else NodeStatus.FAILURE


class BTAction(BTNode):
    def __init__(self, name: str, action: ActionType, blackboard: "BehaviourTreeAgent"):
        super().__init__(name)
        self.action = action
        self.blackboard = blackboard

    def tick(self, state: NPCState) -> NodeStatus:
        self.blackboard.selected_action = self.action
        return NodeStatus.SUCCESS


class BehaviourTreeAgent:
    """Agen Behaviour Tree dengan urutan prioritas: darurat, tempur, kebutuhan vital, dan kerja."""

    def __init__(self):
        self.selected_action: Optional[ActionType] = None
        self.root = self._build_tree()

    def _build_tree(self) -> BTNode:
        emergency_flee = Sequence(
            "Emergency Flee",
            [
                BTCondition("HP Kritis", lambda s: s.health < 30),
                BTCondition("Musuh Dekat", lambda s: s.threat_distance < 15),
                BTAction("Flee", ActionType.FLEE, self),
            ],
        )

        unarmed_flee = Sequence(
            "Unarmed Flee",
            [
                BTCondition("Tidak Bersenjata", lambda s: not s.has_weapon),
                BTCondition("Musuh Dekat", lambda s: s.threat_distance < 15),
                BTAction("Flee", ActionType.FLEE, self),
            ],
        )

        combat_strategy = Selector(
            "Combat Strategy",
            [
                Sequence(
                    "Attack",
                    [
                        BTCondition("Punya Senjata", lambda s: s.has_weapon),
                        BTCondition("Stamina Cukup", lambda s: s.stamina > 25),
                        BTAction("Attack", ActionType.ATTACK, self),
                    ],
                ),
                BTAction("Defend", ActionType.DEFEND, self),
            ],
        )
        combat_branch = Sequence(
            "Combat Engagement",
            [
                BTCondition("Ancaman Mendekat", lambda s: s.threat_distance < 15),
                combat_strategy,
            ],
        )

        heal_branch = Sequence(
            "Heal",
            [
                BTCondition("HP Rendah", lambda s: s.health < 50),
                BTCondition("Ada Makanan", lambda s: s.food_inventory > 0),
                BTAction("Eat", ActionType.EAT, self),
            ],
        )
        hunger_branch = Sequence(
            "Hunger",
            [
                BTCondition("Lapar Tinggi", lambda s: s.hunger > 60),
                Selector(
                    "Find Food",
                    [
                        Sequence(
                            "Eat Inventory",
                            [
                                BTCondition("Ada Makanan", lambda s: s.food_inventory > 0),
                                BTAction("Eat", ActionType.EAT, self),
                            ],
                        ),
                        BTAction("Forage", ActionType.FORAGE, self),
                    ],
                ),
            ],
        )
        rest_branch = Sequence(
            "Rest",
            [
                BTCondition("Lelah atau Malam", lambda s: s.stamina < 30 or s.is_night),
                BTAction("Rest", ActionType.REST, self),
            ],
        )
        survival_branch = Selector("Survival Needs", [heal_branch, hunger_branch, rest_branch])

        gather_branch = Sequence(
            "Gather",
            [
                BTCondition("Kondisi Aman Siang", lambda s: s.stamina >= 40 and not s.is_night),
                BTAction("Gather Resources", ActionType.GATHER_RESOURCES, self),
            ],
        )
        patrol_fallback = BTAction("Patrol", ActionType.PATROL, self)

        return Selector(
            "Root",
            [
                emergency_flee,
                unarmed_flee,
                combat_branch,
                survival_branch,
                gather_branch,
                patrol_fallback,
            ],
        )

    def decide(self, state: NPCState) -> ActionType:
        self.selected_action = None
        self.root.tick(state)
        return self.selected_action or ActionType.PATROL
