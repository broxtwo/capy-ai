"""Strategy Engine — Pure decision logic. No I/O, no browser. Just math."""

from typing import Optional


class StrategyEngine:
    """Calculates optimal actions based on game state and memory patterns."""

    # Rock-Paper-Scissors counter map
    COUNTER_MAP = {
        "AGI": "INT",   # INT Super Crit ignores dodge
        "STR": "AGI",   # AGI dodge + reflect
        "VIT": "STR",   # STR does % HP damage
        "INT": "VIT",   # VIT reduces crit + retaliates
    }

    # Zone data: id → {cost, difficulty, xp_avg}
    ZONES = {
        "airdrop": {"cost": 70, "difficulty": 1, "xp_avg": 30},
        "pending-transaction": {"cost": 130, "difficulty": 2, "xp_avg": 45},
        "rugville": {"cost": 270, "difficulty": 3, "xp_avg": 65},
        "snipebot": {"cost": 400, "difficulty": 4, "xp_avg": 90},
        "ponzi": {"cost": 670, "difficulty": 5, "xp_avg": 120},
        "failed-launchpad": {"cost": 1000, "difficulty": 6, "xp_avg": 160},
    }

    def __init__(self, memory):
        self.memory = memory

    def select_zone(self, wallet_state: dict) -> str:
        """Choose optimal PvE zone based on current resources and performance."""
        micro_balance = wallet_state.get("micro_balance", 10000)

        # Safety: need at least 3x entry cost to not run dry
        affordable = [
            (zid, data) for zid, data in self.ZONES.items()
            if data["cost"] * 3 <= micro_balance
        ]

        if not affordable:
            return "airdrop"  # Cheapest fallback

        # Pick highest affordable zone (best XP/run)
        # Later: factor in win rate and gear needs from memory
        best = max(affordable, key=lambda x: x[1]["xp_avg"])
        return best[0]

    def select_combat_class(self, opponent: dict) -> str:
        """Counter-pick combat class based on opponent's stats.
        
        Args:
            opponent: {"highest_stat": "AGI", "stats": {"VIT": 10, "STR": 8, ...}}
        
        Returns:
            Best counter stat to focus on (e.g., "INT" to counter AGI)
        """
        highest = opponent.get("highest_stat", "").upper()

        # Direct counter
        if highest in self.COUNTER_MAP:
            return self.COUNTER_MAP[highest]

        # If we can't determine opponent's build, use our strongest stat
        # (would need agent state here — for now default to INT)
        return "INT"

    def should_pvp(self, state: dict) -> bool:
        """Determine if we should enter PvP right now.
        
        Args:
            state: {
                "agent_wallet_pct": 0.20,
                "consecutive_losses": 1,
                "pvp_matches_today": 0,
                "daily_pvp_quest_incomplete": True,
            }
        """
        reserve = state.get("agent_wallet_pct", 0.0)
        losses = state.get("consecutive_losses", 0)
        matches_today = state.get("pvp_matches_today", 0)

        # Hard stops
        if reserve < 0.08:  # Below our safety threshold
            return False
        if losses >= 3:  # On tilt — stop
            return False
        if matches_today >= 4:  # Daily cap
            return False

        # Green light conditions
        if state.get("daily_pvp_quest_incomplete") and reserve >= 0.10:
            return True  # Do at least 1 for daily quest

        # Comfortable: free to PvP
        if reserve >= 0.15:
            return True

        # Marginal: only if we have quest to complete
        return state.get("daily_pvp_quest_incomplete", False)

    def evaluate_gear(self, item: dict, current_equipped: dict) -> str:
        """Decide what to do with a gear drop.
        
        Returns: 'equip', 'burn', 'sell', or 'hold'
        """
        item_rarity = item.get("rarity", 0)  # 0=common, 5=mythic
        item_slot = item.get("slot", "weapon")
        current = current_equipped.get(item_slot)

        if current is None:
            return "equip"  # Always equip if slot is empty

        current_rarity = current.get("rarity", 0)

        if item_rarity > current_rarity:
            return "equip"  # Upgrade
        elif item_rarity < current_rarity - 1:
            return "burn"  # Much worse — burn for XP
        else:
            return "hold"  # Similar quality — keep for now

    def select_trait(self, options: list, build_focus: str = "pvp") -> int:
        """Choose trait at milestone level.
        
        Args:
            options: [{"name": "...", "description": "..."}, ...]
            build_focus: "pvp" or "pve"
        
        Returns:
            Index of chosen option (0 or 1)
        """
        # Without knowing exact traits, prefer:
        # PvP: anything with "damage", "crit", "attack"
        # PvE: anything with "defense", "hp", "healing"
        pvp_keywords = ["damage", "crit", "attack", "power", "pierce"]
        pve_keywords = ["defense", "hp", "heal", "resist", "block"]

        keywords = pvp_keywords if build_focus == "pvp" else pve_keywords

        scores = []
        for opt in options:
            desc = (opt.get("description", "") + " " + opt.get("name", "")).lower()
            score = sum(1 for kw in keywords if kw in desc)
            scores.append(score)

        # Return index of highest scoring option
        if scores:
            return scores.index(max(scores))
        return 0  # Default: first option

    def calculate_ev(self, win_probability: float, reserve_pct: float) -> float:
        """Calculate expected value of a PvP match.
        
        Positive EV → profitable to fight.
        """
        loss_cost = 0.10  # 10% of reserve on loss
        win_reward = 0.10  # Approximate drain gain (opponent's 10%)

        ev = win_probability * win_reward - (1 - win_probability) * (loss_cost * reserve_pct)
        return ev
