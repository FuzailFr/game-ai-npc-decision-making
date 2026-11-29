"""Definisi status internal NPC dan daftar aksi dalam Survival Game."""

from dataclasses import dataclass
from enum import Enum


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
    materials: int = 0             # Kayu atau batu hasil pengumpulan sumber daya
    is_night: bool = False
