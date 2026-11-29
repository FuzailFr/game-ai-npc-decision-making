"""
Sistem Pengambilan Keputusan NPC Otonom pada Survival Game.
Implementasi mandiri (Pure Python Standard Library) mencakup:
1. Decision Tree
2. Behaviour Tree
3. Fuzzy Logic (Mamdani + Defuzzifikasi Centroid)
4. Markov Systems (Context-Sensitive Transition Matrix)
"""

from dataclasses import dataclass, replace
from enum import Enum
import random
from typing import Callable, Dict, List, Optional, Tuple


class ActionType(str, Enum):
    FLEE = "Flee (Melarikan Diri)"
    ATTACK = "Attack (Menyerang Musuh)"
    DEFEND = "Defend (Bertahan & Menghindar)"
    EAT = "Eat (Makan dari Ransum)"
    FORAGE = "Forage (Mencari Makanan)"
    REST = "Rest (Istirahat Memulihkan Stamina)"
    GATHER_RESOURCES = "Gather Resources (Mengumpulkan Material)"
    PATROL = "Patrol (Berpatroli Mengamati Area)"


@dataclass
class NPCState:
    health: float = 100.0          # 0.0 - 100.0
    hunger: float = 20.0           # 0.0 (kenyang) - 100.0 (kelaparan kritis)
    stamina: float = 100.0         # 0.0 - 100.0
    threat_distance: float = 50.0  # Meter; < 15 berarti musuh berada dalam jarak serang
    has_weapon: bool = True
    food_inventory: int = 2
    materials: int = 0
    is_night: bool = False


# --- 1. Decision Tree ---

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

        # Ancaman fisik diletakkan di root karena bahaya jarak dekat menuntut respons seketika.
        return ConditionNode(
            lambda s: s.threat_distance < 15,
            threat_branch,
            recovery_branch,
        )

    def decide(self, state: NPCState) -> ActionType:
        return self.root.evaluate(state)


# --- 2. Behaviour Tree ---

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
    """Mengeksekusi child sesuai urutan prioritas; berhenti saat satu child berhasil."""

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
    """Agen Behaviour Tree dengan prioritas: darurat, tempur, kebutuhan vital, dan kerja."""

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


# --- 3. Fuzzy Logic (Mamdani) ---

def trimf(x: float, a: float, b: float, c: float) -> float:
    """Fungsi keanggotaan segitiga pada domain [a, b, c]."""
    if (a == b and x == a) or (b == c and x == c):
        return 1.0
    if x <= a or x >= c:
        return 0.0
    if x <= b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)


def trapmf(x: float, a: float, b: float, c: float, d: float) -> float:
    """Fungsi keanggotaan trapesium; mendukung left-shoulder (a == b) dan right-shoulder (c == d)."""
    if a == b and x <= b:
        return 1.0 if x >= a else 0.0
    if c == d and x >= c:
        return 1.0 if x <= d else 0.0
    if x <= a or x >= d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    if x <= c:
        return 1.0
    return (d - x) / (d - c)


class FuzzyVariable:
    def __init__(self, name: str):
        self.name = name
        self.sets: Dict[str, Tuple[str, tuple]] = {}

    def add_triangular(self, label: str, a: float, b: float, c: float) -> None:
        self.sets[label] = ("tri", (a, b, c))

    def add_trapezoidal(self, label: str, a: float, b: float, c: float, d: float) -> None:
        self.sets[label] = ("trap", (a, b, c, d))

    def membership(self, label: str, value: float) -> float:
        shape, params = self.sets[label]
        if shape == "tri":
            return trimf(value, *params)
        return trapmf(value, *params)


class FuzzyRule:
    def __init__(self, conditions: List[Tuple[str, str]], consequent: str):
        self.conditions = conditions
        self.consequent = consequent

    def evaluate(self, fuzzified: Dict[str, Dict[str, float]]) -> float:
        # Operator konjungsi AND pada model Mamdani menggunakan nilai minimum.
        return min(fuzzified[var][label] for var, label in self.conditions)


class FuzzyLogicAgent:
    """Agen pengambil keputusan berbasis Fuzzy Inference System (Mamdani + Centroid)."""

    def __init__(self):
        self.var_health = FuzzyVariable("Health")
        self.var_health.add_trapezoidal("KRITIS", 0.0, 0.0, 20.0, 35.0)
        self.var_health.add_triangular("SEDANG", 25.0, 50.0, 75.0)
        self.var_health.add_trapezoidal("AMAN", 65.0, 80.0, 100.0, 100.0)

        self.var_danger = FuzzyVariable("ThreatDanger")
        self.var_danger.add_trapezoidal("RENDAH", 0.0, 0.0, 20.0, 40.0)
        self.var_danger.add_triangular("WASPADA", 30.0, 50.0, 70.0)
        self.var_danger.add_trapezoidal("BERBAHAYA", 60.0, 80.0, 100.0, 100.0)

        self.var_hunger = FuzzyVariable("Hunger")
        self.var_hunger.add_trapezoidal("KENYANG", 0.0, 0.0, 25.0, 50.0)
        self.var_hunger.add_triangular("LAPAR", 40.0, 65.0, 85.0)
        self.var_hunger.add_trapezoidal("KRITIS", 75.0, 90.0, 100.0, 100.0)

        self.var_action = FuzzyVariable("ActionIndex")
        self.var_action.add_trapezoidal("FLEE", 0.0, 0.0, 15.0, 25.0)
        self.var_action.add_triangular("DEFEND", 18.0, 30.0, 42.0)
        self.var_action.add_triangular("ATTACK", 38.0, 50.0, 62.0)
        self.var_action.add_triangular("SUSTENANCE", 58.0, 70.0, 82.0)
        self.var_action.add_trapezoidal("WORK_REST", 78.0, 90.0, 100.0, 100.0)

        self.rules: List[FuzzyRule] = [
            FuzzyRule([("Health", "KRITIS"), ("ThreatDanger", "BERBAHAYA")], "FLEE"),
            FuzzyRule([("Health", "SEDANG"), ("ThreatDanger", "BERBAHAYA")], "DEFEND"),
            FuzzyRule([("Health", "AMAN"), ("ThreatDanger", "BERBAHAYA")], "ATTACK"),
            FuzzyRule([("Health", "KRITIS"), ("ThreatDanger", "WASPADA")], "FLEE"),
            FuzzyRule([("Health", "SEDANG"), ("ThreatDanger", "WASPADA")], "DEFEND"),
            FuzzyRule([("Health", "AMAN"), ("ThreatDanger", "WASPADA")], "ATTACK"),
            FuzzyRule([("Hunger", "KRITIS"), ("ThreatDanger", "WASPADA")], "DEFEND"),
            FuzzyRule([("ThreatDanger", "RENDAH"), ("Health", "KRITIS")], "SUSTENANCE"),
            FuzzyRule([("ThreatDanger", "RENDAH"), ("Hunger", "KRITIS")], "SUSTENANCE"),
            FuzzyRule([("ThreatDanger", "RENDAH"), ("Hunger", "LAPAR")], "SUSTENANCE"),
            FuzzyRule([("ThreatDanger", "RENDAH"), ("Hunger", "KENYANG")], "WORK_REST"),
        ]

    @staticmethod
    def _distance_to_danger(threat_distance: float) -> float:
        clamped = max(0.0, min(threat_distance, 50.0))
        return (50.0 - clamped) * 2.0

    def decide(self, state: NPCState) -> ActionType:
        danger = self._distance_to_danger(state.threat_distance)

        fuzzified = {
            "Health": {lbl: self.var_health.membership(lbl, state.health) for lbl in self.var_health.sets},
            "ThreatDanger": {lbl: self.var_danger.membership(lbl, danger) for lbl in self.var_danger.sets},
            "Hunger": {lbl: self.var_hunger.membership(lbl, state.hunger) for lbl in self.var_hunger.sets},
        }

        aggregated: Dict[str, float] = {lbl: 0.0 for lbl in self.var_action.sets}
        for rule in self.rules:
            strength = rule.evaluate(fuzzified)
            if strength > aggregated[rule.consequent]:
                aggregated[rule.consequent] = strength

        # Defuzzifikasi Centroid via integrasi diskrit pada domain [0, 100].
        numerator = 0.0
        denominator = 0.0
        for z in range(0, 101):
            mu_z = 0.0
            for label, cut in aggregated.items():
                if cut > 0.0:
                    clipped = min(cut, self.var_action.membership(label, float(z)))
                    if clipped > mu_z:
                        mu_z = clipped
            numerator += z * mu_z
            denominator += mu_z

        crisp_score = (numerator / denominator) if denominator > 0.0 else 50.0

        if crisp_score < 22.0:
            return ActionType.FLEE
        if crisp_score < 42.0:
            return ActionType.DEFEND
        if crisp_score < 62.0:
            return ActionType.ATTACK if (state.has_weapon and state.stamina > 20) else ActionType.DEFEND
        if crisp_score < 80.0:
            return ActionType.EAT if state.food_inventory > 0 else ActionType.FORAGE
        if state.is_night or state.stamina < 30:
            return ActionType.REST
        return ActionType.GATHER_RESOURCES


# --- 4. Markov Systems ---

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


# --- Simulasi & Verifikasi Mandiri ---

def run_self_checks() -> None:
    """Memverifikasi konsistensi logika dasar keempat algoritma dan normalisasi Markov."""
    dt = DecisionTreeAgent()
    bt = BehaviourTreeAgent()
    fl = FuzzyLogicAgent()
    mk = MarkovDecisionAgent(seed=42)

    critical_threat = NPCState(health=15, hunger=30, stamina=60, threat_distance=5, has_weapon=True)
    healthy_combat = NPCState(health=95, hunger=20, stamina=85, threat_distance=8, has_weapon=True)
    starving = NPCState(health=80, hunger=90, stamina=70, threat_distance=50, food_inventory=0)

    for agent in (dt, bt, fl):
        assert agent.decide(critical_threat) == ActionType.FLEE
        assert agent.decide(healthy_combat) == ActionType.ATTACK
        assert agent.decide(starving) == ActionType.FORAGE

    probs = mk.get_transition_probabilities(healthy_combat)
    assert abs(sum(probs.values()) - 1.0) < 1e-6


def apply_action_effects(state: NPCState, action: ActionType) -> NPCState:
    """Memperbarui status NPC berdasarkan konsekuensi aksi yang dipilih."""
    next_state = replace(state)
    next_state.hunger = min(100.0, next_state.hunger + 10.0)

    if action == ActionType.EAT and next_state.food_inventory > 0:
        next_state.food_inventory -= 1
        next_state.hunger = max(0.0, next_state.hunger - 45.0)
        next_state.health = min(100.0, next_state.health + 15.0)
    elif action == ActionType.FORAGE:
        next_state.food_inventory += 1
        next_state.stamina = max(0.0, next_state.stamina - 15.0)
    elif action == ActionType.GATHER_RESOURCES:
        next_state.materials += 2
        next_state.stamina = max(0.0, next_state.stamina - 15.0)
    elif action == ActionType.REST:
        next_state.stamina = min(100.0, next_state.stamina + 35.0)
        next_state.health = min(100.0, next_state.health + 5.0)
    elif action == ActionType.ATTACK:
        next_state.stamina = max(0.0, next_state.stamina - 20.0)
        next_state.health = max(0.0, next_state.health - 12.0)
        next_state.threat_distance = 35.0
    elif action == ActionType.DEFEND:
        next_state.stamina = max(0.0, next_state.stamina - 10.0)
        next_state.health = max(0.0, next_state.health - 6.0)
        next_state.threat_distance = 25.0
    elif action == ActionType.FLEE:
        next_state.stamina = max(0.0, next_state.stamina - 20.0)
        next_state.threat_distance = 45.0
    elif action == ActionType.PATROL:
        next_state.stamina = max(0.0, next_state.stamina - 5.0)

    return next_state


def run_benchmark_scenarios() -> None:
    """Menguji keempat algoritma secara paralel pada 5 kondisi permainan yang berbeda."""
    scenarios: List[Dict] = [
        {
            "title": "Skenario 1: Siang Hari Damai",
            "state": NPCState(health=100, hunger=15, stamina=90, threat_distance=50, food_inventory=3),
        },
        {
            "title": "Skenario 2: Kelaparan tanpa Ransum",
            "state": NPCState(health=75, hunger=85, stamina=60, threat_distance=40, food_inventory=0),
        },
        {
            "title": "Skenario 3: Disergap Musuh Saat Prima",
            "state": NPCState(health=90, hunger=30, stamina=80, threat_distance=8, has_weapon=True),
        },
        {
            "title": "Skenario 4: Darah Kritis Saat Diserang",
            "state": NPCState(health=18, hunger=50, stamina=40, threat_distance=5, has_weapon=True),
        },
        {
            "title": "Skenario 5: Malam Hari & Stamina Rendah",
            "state": NPCState(health=60, hunger=30, stamina=15, threat_distance=45, has_weapon=False, is_night=True),
        },
    ]

    agents = {
        "Decision Tree": DecisionTreeAgent(),
        "Behaviour Tree": BehaviourTreeAgent(),
        "Fuzzy Logic": FuzzyLogicAgent(),
        "Markov System": MarkovDecisionAgent(seed=7),
    }

    print("=" * 78)
    print("KOMPARASI KEPUTUSAN 4 ALGORITMA PADA 5 SKENARIO SURVIVAL")
    print("=" * 78)

    for sc in scenarios:
        s = sc["state"]
        print(f"\n{sc['title']}")
        print(
            f"  State -> HP: {s.health:.0f}% | Lapar: {s.hunger:.0f}% | Stamina: {s.stamina:.0f}% | "
            f"Jarak Musuh: {s.threat_distance:.0f}m | Ransum: {s.food_inventory} | Malam: {s.is_night}"
        )
        for name, agent in agents.items():
            print(f"  - {name:<15}: {agent.decide(s).value}")


def run_dynamic_survival_loop() -> None:
    """Mensimulasikan perubahan status NPC dan lingkungan selama 6 ronde permainan."""
    print("\n" + "=" * 78)
    print("SIMULASI STATEFUL 6 RONDE (ADAPTASI TERHADAP PERUBAHAN LINGKUNGAN)")
    print("=" * 78)

    agents = {
        "Decision Tree": DecisionTreeAgent(),
        "Behaviour Tree": BehaviourTreeAgent(),
        "Fuzzy Logic": FuzzyLogicAgent(),
        "Markov System": MarkovDecisionAgent(seed=14),
    }
    states = {name: NPCState(health=100, hunger=20, stamina=90, food_inventory=1) for name in agents}

    events = [
        (1, "Siang hari cerah, area aman", None, False),
        (2, "Aktivitas berlanjut, mulai lapar", None, False),
        (3, "Musuh menyergap dari jarak 8 meter", 8.0, False),
        (4, "Musuh kedua datang saat stamina turun", 10.0, False),
        (5, "Malam tiba, suhu dingin dan gelap", 40.0, True),
        (6, "Bertahan di malam hari", 45.0, True),
    ]

    for round_num, desc, enemy_dist, is_night in events:
        print(f"\nRonde {round_num}: {desc}")
        for name, agent in agents.items():
            s = states[name]
            if enemy_dist is not None:
                s.threat_distance = enemy_dist
            s.is_night = is_night

            action = agent.decide(s)
            updated = apply_action_effects(s, action)
            states[name] = updated

            print(
                f"  {name:<15} -> {action.name:<16} | "
                f"HP:{updated.health:5.1f} Lapar:{updated.hunger:5.1f} "
                f"Stam:{updated.stamina:5.1f} Food:{updated.food_inventory} Mat:{updated.materials}"
            )


if __name__ == "__main__":
    run_self_checks()
    run_benchmark_scenarios()
    run_dynamic_survival_loop()
    print("\nSelf-check dan simulasi selesai tanpa error.")
