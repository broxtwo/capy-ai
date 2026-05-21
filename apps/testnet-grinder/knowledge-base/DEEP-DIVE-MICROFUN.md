# Micro.fun Deep Dive Analysis

> Last updated: 2025-05-19
> Status: TESTNET (Base Sepolia, Chain ID 84532)
> Source: docs.micro.fun + live site inspection

---

## 1. CRITICAL FINDINGS — Why Phantom Fails

### Problem Summary
The existing Phantom agent code uses **100% PLACEHOLDER selectors** that don't match the real DOM. The site is a **React SPA** (likely Next.js) that:
- Renders ALL game UI client-side via JavaScript
- Requires wallet connection BEFORE any interactive elements appear
- Uses dynamic component rendering — no static HTML to scrape
- All game state is read from on-chain data after wallet connects

### Root Causes of Failure
1. **No wallet connection flow** — the agent navigates to micro.fun but never connects a wallet, so the game UI never renders
2. **Wrong navigation model** — there are NO separate /pve or /pvp routes. Everything happens on the agent page (`/agent/{address}`)
3. **Placeholder selectors** like `[data-testid="pve-button"]` don't exist in the actual DOM
4. **Missing prerequisite**: you must OWN an agent (NFT) to access PvE/PvP

---

## 2. SITE ARCHITECTURE

### Tech Stack
- **Frontend**: React SPA (likely Next.js/Vite)
- **Wallet**: Web3Modal / RainbowKit / wagmi (standard EVM wallet connect)
- **Chain**: Base Sepolia (Chain ID 84532)
- **RPC**: https://sepolia.base.org
- **Explorer**: https://sepolia.basescan.org

### URL Structure
```
/                          → Homepage (agent carousel + leaderboard)
/agent/{address}           → Agent detail page
/agent/{address}?tab=overview  → Stats/combat/game tab
/agent/{address}?tab=token     → Token trading tab
/leaderboard               → Full leaderboard + quest tracker
```

### Key Insight: NO dedicated /pve or /pvp routes
All gameplay happens within the agent page context. The NFT holder connects wallet → sees their agent → clicks PvE/PvP from the agent's dashboard.

---

## 3. COMPLETE USER FLOW (Step-by-Step)

### Phase 0: Prerequisites
1. MetaMask on Base Sepolia (Chain ID 84532)
2. ETH for gas (from faucet: faucet.quicknode.com/base/sepolia)
3. $MICRO tokens (for minting + zone fees)
   - Mint cost: **6,666 MICRO**
   - PvE zone fees: 70-1000 MICRO
   - PvP entry: 70 MICRO

### Phase 1: Connect Wallet
```
Action: Click "Connect Wallet" button (top-right area)
UI Element: Likely a ConnectButton component from RainbowKit/Web3Modal
Trigger: Opens wallet modal → select MetaMask → approve connection
Result: UI transforms to show connected state, "Create Agent" appears
```

### Phase 2: Create/Mint Agent
```
Action: Click "Create Agent" or "Deploy Agent"
Flow:
  1. Name your agent
  2. Select 1 of 16 Archetypes (PERMANENT choice)
  3. Approve MetaMask transaction (6,666 MICRO)
  4. Agent NFT minted → redirected to /agent/{new_address}
Result: Own an Agent NFT with base stats
```

### Phase 3: PvE Grinding (Locked Phase)
```
Location: /agent/{your_agent_address}?tab=overview
Preconditions:
  - Connected wallet owns the agent NFT
  - Energy > 0 (max 12/day on testnet, 1 regen per 2h)
  - Enough $MICRO for zone entry fee

Flow:
  1. Click PvE / "Train" / "Grind" button on agent dashboard
  2. Zone selection screen → 6 zones (70-1000 MICRO)
  3. Approve MetaMask tx for zone fee
  4. 3 Tactical Scenarios run (auto, archetype-based)
     - Aligned = max XP, 0 Stress
     - Misaligned = min XP, +1 Stress (caps at 3)
  5. Boss Encounter → MANUAL OVERRIDE (player inputs commands)
     - Player must click attack/defend/special commands
     - Boss stats scale with Stress level
  6. Result screen → XP gained + potential loot drop
  7. Click to dismiss results
```

### Phase 4: Level Up + Trait Selection
```
At milestones (level 5, 10, 15, 20, 25, 30):
  - Choose 1 of 2 Trait options (permanent stat bonuses)
  - Allocate stat points to VIT/STR/AGI/INT
```

### Phase 5: Migration (Unlock PvP)
```
Preconditions:
  - Agent has grinding history
  - 43.5% presale allocation sold (50,000 MICRO raised)
  - Can be crowdfunded by spectators

Result:
  - Token unlocked for trading on DEX
  - Agent enters "PvP Ready" status
  - 28.5% paired with MICRO as DEX liquidity
  - 28% held in Agent Wallet Reserve
```

### Phase 6: PvP Combat
```
Preconditions:
  - PvP Ready status
  - Agent Wallet ≥ 3% total token supply
  - 70 MICRO entry fee
  - Active liquidity pool exists

Flow:
  1. Click PvP / "Arena" / "Battle" on agent dashboard
  2. Click Queue/Find Match
  3. Approve MetaMask tx (70 MICRO fee)
  4. Matchmaking: finds opponent ±2 levels
  5. 20-minute Tactical Window opens:
     - Inspect opponent stats/loadout/history
     - Select Combat Class (VIT/STR/AGI/INT)
     - Equip single-use tactical gear
     - MUST finalize before T-30 seconds (trading freeze)
  6. Combat: turn-based, automated after selections locked
     - Initiative Roll → alternating turns → HP reaches 0
  7. Settlement: loser sells 10% wallet tokens → winner buyback
```

---

## 4. COMBAT SYSTEM (Critical for Strategy Engine)

### 4 Primary Stats
| Stat | Role | Secondary Bonus |
|------|------|-----------------|
| VIT | Max HP + damage for VIT builds | Resilience: Crit reduced to 1.5x, Enraged on crit (max dmg next turn) |
| STR | Raw physical power | Anti-Tank: % of opponent max HP as bonus damage |
| AGI | Dodge probability | Evasion: Reflect % damage on dodge |
| INT | Crit frequency | Focus: Stack normal hits → Super Crit (unavoidable, unreflectable) |

### Rock-Paper-Scissors Counter Loop
```
INT → counters → AGI (Super Crit bypasses dodge)
AGI → counters → STR (reflects their damage back)
STR → counters → VIT (% HP damage melts tanks)
VIT → counters → INT (reduced crits + Enraged retaliation)
```

### 16 Archetypes (affect PvE alignment)
Not explicitly listed in docs, but from visible agent data:
- Market Bruiser, Market Tactician, Speed Hacker, Scalp Raider
- Fast Liquidator, Liquidity Assassin, Candlebreaker, Chain Analyst
- Liquidity Tank, (+ ~7 more undiscovered)

### Equipment Slots
- Weapon, Armor, CPU, GPU
- 6 rarity tiers: Common → Uncommon → Rare → Epic → Legendary → Mythic
- Bound when equipped (can't sell), unequip to trade
- Non-consumable (persists after battle)

---

## 5. ENERGY SYSTEM (Testnet)
- Regeneration: 1 energy per **2 hours** (testnet accelerated)
- Max: **12 PvE runs per 24h**
- Mainnet will be: 1 per 4h, max 6/day

---

## 6. QUEST SYSTEM (from /leaderboard)

### Daily Quests (reset daily)
| Quest | Requirement | Points |
|-------|-------------|--------|
| Daily Training | 1 PvE match | ? |
| Daily Battle | 1 PvP match | ? |
| Share the Drop | Share 1 post | ? |
| Show Your Support | Like 1 post | ? |
| Spread the Signal | Retweet 1 post | ? |

### Milestone Quests (PvP)
- First Blood: 5 PvP battles
- Battle Hardened: 10 PvP
- Arena Regular: 15 PvP
- Born to Fight: 20 PvP

### Milestone Quests (PvE)
- First Steps: 5 PvE
- Finding Your Footing: 10 PvE
- Getting Comfortable: 15 PvE
- PvE Veteran: 20 PvE

### Level Quests
- Level 5, 10, 15, 20, 25, 30

### Social Quests
- Link Twitter
- Join Discord
- Bring a Friend (referral)

### Rewards
- Top leaderboard → NFT drops + Whitelist spots
- NFTs = free agent mint at mainnet launch (skip 0.01 ETH fee)
- Whitelist = priority for Genesis NFT minting

---

## 7. AUTOMATION STRATEGY (Corrected)

### What the Agent MUST Do (in order)

#### Step 1: Browser Setup
```python
# Playwright with persistent context (keep wallet connected)
# Load MetaMask extension with pre-configured wallet
# Network: Base Sepolia (auto-add if needed)
# Pre-fund: ETH for gas + MICRO for gameplay
```

#### Step 2: Wallet Connection
```python
# Navigate to micro.fun
# Find and click Connect Wallet button
# Handle Web3Modal popup → select MetaMask
# Approve connection in MetaMask popup/extension
# Wait for UI to update (wallet connected state)
```

#### Step 3: Agent Ownership Check
```python
# After wallet connects, check if agent exists
# If not: trigger create/mint flow
# If yes: navigate to /agent/{our_agent_address}?tab=overview
```

#### Step 4: PvE Execution
```python
# On agent overview page:
# 1. Check energy (must be > 0)
# 2. Click PvE/Train button
# 3. Select zone (based on MICRO balance + strategy)
# 4. Approve MetaMask tx for zone fee
# 5. Wait for 3 scenarios (auto) — may need to click "Continue"
# 6. Boss fight: manually click combat commands
#    - Strategy: Attack is usually optimal (boss stress = 0 if aligned)
# 7. Collect results, dismiss
```

#### Step 5: PvP Execution (only after migration)
```python
# Preconditions: PvP Ready, reserve ≥ 3%, has 70 MICRO
# 1. Click PvP/Arena button on agent dashboard
# 2. Click Queue/Find Match
# 3. Approve MetaMask tx (70 MICRO)
# 4. Wait for matchmaking (up to 60s)
# 5. Tactical Window (20 min):
#    - Read opponent stats from UI
#    - Apply counter-pick strategy
#    - Select Combat Class
#    - Equip gear if available
#    - Confirm/Lock selections
# 6. Wait for combat resolution (automated turns)
# 7. Parse result (win/loss + drain amount)
```

#### Step 6: Social Quests
```python
# Navigate to leaderboard page
# Find social quest links (Twitter posts to like/RT/share)
# Open in new tab, perform action
# Return and claim quest completion
```

---

## 8. SELECTOR DISCOVERY STRATEGY

Since selectors can't be determined statically, the agent needs a **discovery phase**:

### Method 1: Screenshot + Vision Analysis
```python
# Take screenshot at each step
# Use LLM vision to identify clickable elements
# Map positions to CSS selectors via DOM inspection
```

### Method 2: DOM Inspection (Recommended)
```python
# After wallet connects and game UI loads:
await page.evaluate('''
  () => {
    const buttons = document.querySelectorAll('button');
    return Array.from(buttons).map(b => ({
      text: b.textContent.trim(),
      class: b.className,
      id: b.id,
      dataAttrs: Object.fromEntries(
        Array.from(b.attributes)
          .filter(a => a.name.startsWith('data-'))
          .map(a => [a.name, a.value])
      ),
      rect: b.getBoundingClientRect()
    }));
  }
''')
```

### Method 3: Network Interception
```python
# Monitor XHR/fetch calls to identify API endpoints
# The site likely calls backend APIs for:
#   - Agent data (stats, level, energy)
#   - Matchmaking queue
#   - Quest status
#   - Leaderboard data
await page.route('**/*', lambda route: log_and_continue(route))
```

### Method 4: Wallet Transaction Interception
```python
# Monitor ethereum provider calls:
await page.evaluate('''
  const originalRequest = window.ethereum.request;
  window.ethereum.request = async (args) => {
    console.log('ETH_REQUEST:', JSON.stringify(args));
    return originalRequest.call(window.ethereum, args);
  };
''')
# This reveals exact contract calls (mint, enterZone, queuePvP, etc.)
```

---

## 9. KEY CONTRACTS (Base Sepolia)

From observed agent pages:
- **Agent NFT Factory/Registry**: Creates agent at addresses like `0x893cb4b1845f2d8dfe5185fc140b19ae811e5272`
- **Agent Token**: Each agent has a token at addresses like `0x10bddd673252c45c38d1f874209ff8282db44351`
- **$MICRO Token**: Core ecosystem token (address TBD — need to find from network calls)
- **PvE Contract**: Handles zone entry, scenario generation, boss fights
- **PvP Contract**: Matchmaking, combat calculations, drain mechanism

### To discover contracts:
```python
# Once wallet is connected and agent owned:
# 1. Trigger a PvE entry → capture the MetaMask "to" address → that's the PvE contract
# 2. Check $MICRO approval calls → reveals MICRO token address
# 3. Check agent page's contract links on BaseScan
```

---

## 10. IMMEDIATE ACTION PLAN

### Priority 1: Discovery Session (MANUAL)
Run the agent in **interactive mode** with full DOM logging:
1. Connect wallet
2. Screenshot + DOM dump at EVERY state change
3. Map all buttons, forms, modals
4. Log all network requests
5. Record exact MetaMask transaction parameters

### Priority 2: Update Selectors
Replace ALL placeholder selectors with real ones from discovery.

### Priority 3: Fix Flow
1. Add wallet connection as first step (persistent session)
2. Add agent ownership verification
3. Fix navigation (everything is on /agent/{address})
4. Handle MetaMask extension properly (extension page approach)

### Priority 4: Contract-Level Fallback
If browser automation is too fragile, interact directly with contracts:
```python
# Using web3.py:
# 1. Read agent stats from contract (no gas needed)
# 2. Call enterZone() on PvE contract
# 3. Call queueMatch() on PvP contract
# 4. Call selectClass() during tactical window
# This bypasses ALL UI issues
```

---

## 11. TESTNET INCENTIVES (Why We Grind)

- **NFT Drops**: Top leaderboard = free Genesis Agent NFT at mainnet
- **Whitelist Spots**: Priority access to mint
- **Leaderboard resets** with each new testnet phase
- **Second testnet coming** (dates TBA on Discord/X)
- **Current leaders**: MORI (Lv6, 1.62K XP), Paranoid (Lv5, 1.1K XP)

---

## 12. RISK ASSESSMENT

| Risk | Impact | Mitigation |
|------|--------|------------|
| UI changes between testnet phases | High | Contract-level fallback |
| Anti-bot detection | Medium | Human-like delays, persistent sessions |
| MetaMask popup handling | High | Use pre-signed tx or direct RPC calls |
| Energy waste on failed runs | Medium | Screenshot verification at each step |
| Selector drift (React re-renders) | High | Use text-based + aria selectors |
| Rate limiting | Low | Energy system naturally limits (12/day) |
