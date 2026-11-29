"""Implementasi Logika Fuzzy Mamdani murni Python dengan defuzzifikasi Centroid."""

from typing import Dict, List, Tuple
from npc_state import ActionType, NPCState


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
