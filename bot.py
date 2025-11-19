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
        self.cost = math.floor(self.baseCost * (1.15 ** self.owned))

    def __repr__(self):
        return f'\t({self.type}): {self.id} [{self.multiplier}] owned={self.owned} cost={self.cost}'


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

        sample_data = [
            {
                "id": "click_1",
                "name": "Better Fingers",
                "baseCost": 10,
                "multiplier": 1,
                "type": "click",
                "owned": 93
            },
            {
                "id": "click_2",
                "name": "Stronger Arms",
                "baseCost": 100,
                "multiplier": 5,
                "type": "click",
                "owned": 63
            },
            {
                "id": "click_3",
                "name": "Banana Gloves",
                "baseCost": 1000,
                "multiplier": 20,
                "type": "click",
                "owned": 49
            },
            {
                "id": "click_4",
                "name": "Banana Laser Gloves",
                "baseCost": 10000,
                "multiplier": 60,
                "type": "click",
                "owned": 35
            },
            {
                "id": "click_5",
                "name": "Banana Peeler",
                "baseCost": 100000,
                "multiplier": 120,
                "type": "click",
                "owned": 21
            },
            {
                "id": "auto_1",
                "name": "Banana Tree",
                "baseCost": 50,
                "multiplier": 1,
                "type": "auto",
                "owned": 52
            },
            {
                "id": "auto_2",
                "name": "Banana Harvester Bot",
                "baseCost": 500,
                "multiplier": 10,
                "type": "auto",
                "owned": 44
            },
            {
                "id": "auto_3",
                "name": "Banana Plantation",
                "baseCost": 5000,
                "multiplier": 80,
                "type": "auto",
                "owned": 31
            },
            {
                "id": "auto_4",
                "name": "Banana Factory",
                "baseCost": 50000,
                "multiplier": 400,
                "type": "auto",
                "owned": 17
            },
            {
                "id": "auto_5",
                "name": "Banana Enrichment Center",
                "baseCost": 500000,
                "multiplier": 1600,
                "type": "auto",
                "owned": 2
            },
            {
                "id": "auto_6",
                "name": "Banana Shipping Fleet",
                "baseCost": 5000000,
                "multiplier": 4800,
                "type": "auto",
                "owned": 0
            },
            {
                "id": "auto_7",
                "name": "Banana Space Program",
                "baseCost": 50000000,
                "multiplier": 9600,
                "type": "auto",
                "owned": 0
            },
            {
                "id": "auto_8",
                "name": "Banana Multiverse Farm",
                "baseCost": 500000000,
                "multiplier": 14400,
                "type": "auto",
                "owned": 0
            }
        ]
        self.click_upgrades = []
        self.auto_upgrades = []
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
        return f"""===================BananINT({self.sessionId})===================
> Bananas : {self.bananas}
> PerClick : {self.bananasPerClick}
> PerSecond : {self.bananasPerSecond}

> ClickUpgrades : 
{'\n'.join([str(u) for u in self.click_upgrades])}

> AutoUpgrades : 
{'\n'.join([str(u) for u in self.auto_upgrades])}
========================================================="""

    def decide_best(self, upgrades):
        return max(
            upgrades,
            key=lambda u: math.log(1 + u.multiplier) / u.cost
        )

    def decision(self, upgradeType):
        upgrades = self.click_upgrades if upgradeType == "click" else self.auto_upgrades
        cheapest = min(u.cost for u in upgrades)

        while self.bananas >= cheapest:
            best = self.decide_best(upgrades)
            print(f"Buying: {best.id}, cost={best.cost}, bananas={self.bananas}")
            success = self.upgrade(best.id, upgradeType)
            if not success:
                break

            cheapest = min(u.cost for u in upgrades)

    def sync(self):
        response = self.s.post(GAME_URL + 'api/game/sync', data=json.dumps(
            {'sessionId': self.sessionId, 'pendingClicks': self.pendingClicks, 'clientBananas': self.bananas,
             'lastSyncTime': datetime.now().timestamp()}))
        if response.json().get("success", False):
            gameState = response.json().get("gameState", {})
            self.update_statistics(gameState)

    def upgrade(self, upgradeId, upgradeType):
        response = self.s.post(
            GAME_URL + 'api/game/upgrade',
            data=json.dumps({'sessionId': self.sessionId, 'upgradeId': upgradeId}),
            headers={"Content-Type": "application/json"}
        )
        if not response.json().get("success", False):
            return False

        gameState = response.json().get("gameState", {})
        self.update_statistics(gameState)

        # update local object
        ulist = self.click_upgrades if upgradeType == "click" else self.auto_upgrades
        for upg in ulist:
            if upg.id == upgradeId:
                self.bananas -= upg.cost
                upg.owned += 1
                upg.update_cost()

        return True

    def update_statistics(self, gameState):
        self.bananas = gameState.get("bananas", 0)
        self.bananasPerClick = gameState.get("bananasPerClick", 0)
        self.bananasPerSecond = gameState.get("bananasPerSecond", 0)


if __name__ == '__main__':
    BananINT = BananINT(SESSION_ID)
    BananINT.sync()
    print(BananINT)
    cpt = 1

    while True:
        if cpt % 10 == 0:
            print(BananINT)
            BananINT.decision("auto")
            cpt = 1
        else:
            BananINT.decision("click")
            cpt += 1
        BananINT.sync()
        time.sleep(10)
