import requests as req
import json
from datetime import datetime
import math
import time
from dotenv import load_dotenv
import os

load_dotenv()
SESSION_ID = os.getenv('SESSION_ID')
GAME_URL = os.getenv('GAME_URL')
CLICK_PER_SECOND = 20


class Upgrade:
    def __init__(self, id, name, baseCost, multiplier, upgradeType, owned):
        self.id = id
        self.name = name
        self.baseCost = baseCost
        self.multiplier = multiplier
        self.type = upgradeType
        self.owned = owned
        self.cost = 0
        self.update_cost()

    def update_cost(self):
        """Updates the cost of an upgrade according to the game formula"""
        self.cost = math.floor(self.baseCost * (1.15 ** self.owned))

    def __repr__(self):
        return f'\t({self.type}): {self.id} [{self.multiplier}] owned = {self.owned} cost = {self.cost:,}'


class BananINT:
    def __init__(self, sessionId):
        self.sessionId = sessionId
        self.s = req.Session()
        self.s.get(GAME_URL + 'clicker/')
        self.s.post(GAME_URL + 'api/game/init', data=json.dumps({'sessionId': self.sessionId}))

        self.bananas = 99999999999999999999999999999999999999999999999999999999999999999999999999999999
        self.pendingClicks = 9999999999999999999999999999999999999999
        self.bananasPerClick = 0
        self.bananasPerSecond = 0
        self.saving_mode = False

        sample_data = [
            {
                "id": "click_1",
                "name": "Better Fingers",
                "baseCost": 10,
                "multiplier": 1,
                "type": "click",
                "owned": 124
            },
            {
                "id": "click_2",
                "name": "Stronger Arms",
                "baseCost": 100,
                "multiplier": 5,
                "type": "click",
                "owned": 113
            },
            {
                "id": "click_3",
                "name": "Banana Gloves",
                "baseCost": 1000,
                "multiplier": 20,
                "type": "click",
                "owned": 102
            },
            {
                "id": "click_4",
                "name": "Banana Laser Gloves",
                "baseCost": 10000,
                "multiplier": 60,
                "type": "click",
                "owned": 87
            },
            {
                "id": "click_5",
                "name": "Banana Peeler",
                "baseCost": 100000,
                "multiplier": 120,
                "type": "click",
                "owned": 71
            },
            {
                "id": "auto_1",
                "name": "Banana Tree",
                "baseCost": 50,
                "multiplier": 1,
                "type": "auto",
                "owned": 94
            },
            {
                "id": "auto_2",
                "name": "Banana Harvester Bot",
                "baseCost": 500,
                "multiplier": 10,
                "type": "auto",
                "owned": 78
            },
            {
                "id": "auto_3",
                "name": "Banana Plantation",
                "baseCost": 5000,
                "multiplier": 80,
                "type": "auto",
                "owned": 66
            },
            {
                "id": "auto_4",
                "name": "Banana Factory",
                "baseCost": 50000,
                "multiplier": 400,
                "type": "auto",
                "owned": 61
            },
            {
                "id": "auto_5",
                "name": "Banana Enrichment Center",
                "baseCost": 500000,
                "multiplier": 1600,
                "type": "auto",
                "owned": 68
            },
            {
                "id": "auto_6",
                "name": "Banana Shipping Fleet",
                "baseCost": 5000000,
                "multiplier": 4800,
                "type": "auto",
                "owned": 38
            },
            {
                "id": "auto_7",
                "name": "Banana Space Program",
                "baseCost": 50000000,
                "multiplier": 9600,
                "type": "auto",
                "owned": 23
            },
            {
                "id": "auto_8",
                "name": "Banana Multiverse Farm",
                "baseCost": 500000000,
                "multiplier": 14400,
                "type": "auto",
                "owned": 8
            }
        ]
        self.click_upgrades = []
        self.auto_upgrades = []
        self.updated = False
        for upg in sample_data:
            upgrade = Upgrade(
                upg["id"],
                upg["name"],
                upg["baseCost"],
                upg["multiplier"],
                upg["type"],
                upg["owned"]
            )

            if upgrade.type == "click":
                self.click_upgrades.append(upgrade)
            elif upgrade.type == "auto":
                self.auto_upgrades.append(upgrade)

    def __repr__(self):
        click_upg = '\n'.join([str(u) for u in self.click_upgrades])
        auto_upg = '\n'.join([str(u) for u in self.auto_upgrades])
        return f"""===================BananINT({self.sessionId})===================
> Bananas : {self.bananas:,}
> PerClick : {self.bananasPerClick:,}
> PerSecond : {self.bananasPerSecond:,}
-> + {self.bananasPerSecond + self.bananasPerClick * CLICK_PER_SECOND:,} bananas /s 

> ClickUpgrades : 
{click_upg}

> AutoUpgrades : 
{auto_upg}
========================================================="""

    def upgrade_benefit(self, u: Upgrade) -> int:
        """How much extra bananas per second this upgrade provides."""
        if u.type == "click":
            # assuming 16 clicks per second
            cps_equivalent = CLICK_PER_SECOND

            return u.multiplier * cps_equivalent
        else:

            return u.multiplier

    def payback_time(self, u: Upgrade) -> float:
        """This metric is mathematically proven optimal for 'unbounded exponential growth' economies."""
        benefit = self.upgrade_benefit(u)
        if benefit <= 0:
            return float("inf")

        return u.cost / benefit

    def time_until_upgrade(self, u: Upgrade) -> int:
        """Time until the cost of the upgrade is reachable."""
        if u.cost <= self.bananas:
            return 0
        else:
            return (u.cost - self.bananas) // (self.bananasPerSecond + CLICK_PER_SECOND * self.bananasPerClick)

    def adjusted_score(self, u: Upgrade) -> float:
        """This prevents the bot from spam-buying the same upgrade repeatedly.
        This also takes time until upgrade is available for purchase into account."""
        cost_scale = 0.15  # fixed
        # coefficient to make the score divided by 10 if I need to wait for an hour to buy an upgrade
        alpha = 99 / 3600

        return (self.payback_time(u) * (1 + alpha * self.time_until_upgrade(u))) / (1 + cost_scale)

    def horizon_score(self, u: Upgrade, T=20) -> float:
        """When two upgrades have similar scores (difference < 15%), simulate both paths to pick the upgrade that produces the more bananas in 20 seconds."""
        benefit = self.upgrade_benefit(u)
        future_bananas = (
                self.bananas
                - u.cost
                + (self.bananasPerSecond + benefit) * T
        )

        return future_bananas

    def decide_best(self, upgrades: list[Upgrade]) -> Upgrade:
        """Determines the optimal upgrade to purchase next from a list of upgrades."""
        # Step 1: compute adjusted payback scores
        scored = sorted(
            upgrades,
            key=lambda u: self.adjusted_score(u)
        )

        best = scored[0]
        second = scored[1] if len(scored) > 1 else None

        # Step 2: if scores similar → run horizon simulation
        if second:
            diff = abs(self.adjusted_score(best) - self.adjusted_score(second))
            if diff < 0.15 * self.adjusted_score(best):
                # Horizon simulation for tie-breaking
                h1 = self.horizon_score(best)
                h2 = self.horizon_score(second)
                if h2 > h1:
                    best = second

        return best

    def decision(self, upgradeType: str):
        """Executes the purchasing decision process for the specified type of upgrade ('click' or 'auto')."""
        upgrades = self.click_upgrades if upgradeType == "click" else self.auto_upgrades

        # --- BALANCE CLICK VS AUTO ---
        click_prod = self.bananasPerClick * CLICK_PER_SECOND  # approx clicks per sec
        auto_prod = self.bananasPerSecond

        click_average_cost = sum(self.payback_time(u) * int(u.owned != 0) for u in self.click_upgrades) / sum(
            int(u.owned != 0) for u in self.click_upgrades)
        auto_average_cost = sum(self.payback_time(u) * int(u.owned != 0) for u in self.auto_upgrades) / sum(
            int(u.owned != 0) for u in self.auto_upgrades)

        if upgradeType == "click" and click_prod * click_average_cost > auto_prod * 1.2 * auto_average_cost:
            return  # clicking is already too strong
        if upgradeType == "auto" and auto_prod * auto_average_cost > click_prod * 1.2 * click_average_cost:
            return  # autos are already too strong

        cheapest = min(u.cost for u in upgrades)

        # Anti-loop: track last upgrades bought
        bought_same = 0
        last_id = None

        while self.bananas >= cheapest:
            best = self.decide_best(upgrades)

            # Anti-loop: stop if buying same upgrade too much
            if best.id == last_id:
                bought_same += 1
                if bought_same >= 10:
                    break
            else:
                bought_same = 0
                last_id = best.id

            print(f'Trying to buy {best.id}')
            success = self.upgrade(best.id, upgradeType)
            if not success:
                break

            print(f"Bought {best.id}: cost = {best.cost} -> bananas = {self.bananas:,}")
            t = sorted(
            upgrades,
            key=lambda u: self.adjusted_score(u)
        )
            print(f'{t[0].id} ({self.adjusted_score(t[0])}) -> {t[1].id} ({self.adjusted_score(t[1])})')
            cheapest = min(u.cost for u in upgrades)

    def sync(self):
        """Synchronises with the server."""
        response = self.s.post(GAME_URL + 'api/game/sync', data=json.dumps(
            {'sessionId': self.sessionId, 'pendingClicks': self.pendingClicks, 'clientBananas': self.bananas,
             'lastSyncTime': datetime.now().timestamp()}))
        if response.json().get("success", False):
            gameState = response.json().get("gameState", {})
            self.update_statistics(gameState)

    def upgrade(self, upgradeId: str, upgradeType: str) -> bool:
        """Upgrades a specific upgrade of a specific type."""
        response = self.s.post(
            GAME_URL + 'api/game/upgrade',
            data=json.dumps({'sessionId': self.sessionId, 'upgradeId': upgradeId}),
            headers={"Content-Type": "application/json"}
        )
        if not response.json().get("success", False):
            return False

        # Code will rerun decision only once since the bot started based on sample_data and not real ones
        if not self.updated:
            self.click_upgrades = []
            self.auto_upgrades = []
            upgrades = response.json().get("upgrades", {})
            for upg in upgrades:
                upgrade = Upgrade(
                    upg["id"],
                    upg["name"],
                    upg["baseCost"],
                    upg["multiplier"],
                    upg["type"],
                    upg["owned"]
                )

                if upgrade.type == "click":
                    self.click_upgrades.append(upgrade)
                elif upgrade.type == "auto":
                    self.auto_upgrades.append(upgrade)

            self.updated = True
            self.decision(upgradeType)

        gameState = response.json().get("gameState", {})
        self.update_statistics(gameState)

        # update local object
        ulist = self.click_upgrades if upgradeType == "click" else self.auto_upgrades
        for upg in ulist:
            if upg.id == upgradeId:
                upg.owned += 1
                upg.update_cost()

        return True

    def update_statistics(self, gameState):
        self.bananas = gameState.get("bananas", 0)
        self.bananasPerClick = gameState.get("bananasPerClick", 0)
        self.bananasPerSecond = gameState.get("bananasPerSecond", 0)


def format_seconds(seconds: int) -> str:
    """
    Format a duration in seconds using:
    month, day, hour, minute, second.
    """

    units = [
        ("month", 30 * 24 * 3600),
        ("d", 24 * 3600),
        ("h", 3600),
        ("min", 60),
        ("sec", 1),
    ]

    parts = []
    s = seconds

    for name, length in units:
        if s >= length:
            value = s // length
            s %= length
            parts.append(f"{value}{name}")

    return " ".join(parts) if parts else "0sec"


if __name__ == '__main__':
    BananINT = BananINT(SESSION_ID)
    BananINT.sync()
    print(BananINT)
    cpt = 0

    BananINT.saving_mode = False

    t0 = time.time()
    while True:
        if cpt % 100 == 0:
            print(BananINT)
            print(f'{format_seconds(math.floor(time.time() - t0))} elapsed.')

        if not BananINT.saving_mode:
            if cpt % 2 == 0:
                BananINT.decision("auto")
            else:
                BananINT.decision("click")

        cpt += 1
        BananINT.sync()
        time.sleep(0.3)
