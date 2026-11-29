"""Simulasi dan uji mandiri sistem pengambilan keputusan NPC pada Survival Game."""

from dataclasses import replace
from typing import Dict, List
from behaviour_tree import BehaviourTreeAgent
from decision_tree import DecisionTreeAgent
from fuzzy_logic import FuzzyLogicAgent
from markov_system import MarkovDecisionAgent
from npc_state import ActionType, NPCState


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
