# Early-Game Progression & Emergent Systems Specification

## Document Purpose

This document is the definitive systems design and simulation specification for the early-game progression of **Chronicles of the Unknown**.

It redesigns the onboarding and early cultivation journey around strict emergence:
- **No player-selected halls or classes at game start**.
- **Fixed starting roster**: 1 Sect Master, 1 Elder, 3 Disciples (5 founding members).
- **Emergent Sect DNA Engine**: Hidden accumulation vectors tracking Weapon, Elemental, and Discipline affinities over time.
- **Dynamic Hall & School Unlocks**: 21 unlockable institutions earned through disciple actions and breakthroughs.
- **Disciple Combat & Affinity Interaction Model**: Deterministic resolution blending Realm, Attributes, Masteries, Traits, Relationships, and elemental interactions.
- **Strategic Expedition System**: Dynamic risk/reward tradeoff between Split Teams (high discovery/high risk) and Grouped Teams (high survival/bond cohesion).
- **Pacing Curve**: Days 1–7 (Fast Progression), Days 7–30 (Identity Discovery), Days 30+ (Sect Specialization).
- **Comprehensive 26-Realm Cultivation Ladder**: From Mortal to Eternal Sovereign, defining systemic combat, prestige, and diplomatic influence.
- **Prestige Multiplier & Scaling Formula**: Prestige driven by institutions, traditions, and the cultivation stature of Master, Elders, and Disciples.
- **Prestige-Driven Recruitment**: Sect tier capacity (3-8 up to 150+ disciples), 5 recruit potential tiers, and talent affinity preferences.
- **Affinity Advantage System**: 5-15% meaningful, non-dominant tactical modifiers for elemental cycles and weapon clashes.

---

## 1. Core Design Philosophy: Organic Emergence vs. Menu Selection

```text
┌────────────────────────────────────────────────────────────────────────┐
│                      THE EMERGENCE IMPERATIVE                          │
├────────────────────────────────────────────────────────────────────────┤
│ A player must never select "Fire-Spear Sect" from a dropdown.          │
│                                                                        │
│ Instead, through weeks of steering daily decisions, dispatching        │
│ expeditions, mentoring disciples, and surviving conflicts,             │
│ the world simulation and chronicle organically declare:               │
│                                                                        │
│           "You have become the Scorched Spear Tradition."              │
│                               or                                       │
│           "You have become the Verdant Scholar Sect."                  │
└────────────────────────────────────────────────────────────────────────┘
```

### Key Design Pillars
1. **Zero Menu Selection**: Sects start as humble, unspecialized mortal compounds with generic training grounds.
2. **Individual-First Progression**: Sect identity is the historical aggregate of what individual disciples practice, achieve, and pass down.
3. **Reversible but Enduring**: Traditions decay if neglected, but established institutions and elder legacies leave enduring historical echoes.
4. **Simulation Creates Truth, AI Creates Meaning**: All affinity gains, hall unlocks, combat outcomes, and relationship bonds are computed deterministically; AI generates the localized chronicle narrative reflecting these facts.

---

## 2. Founding Cast Architecture (Roster of 5)

### Founding Era player contract

The founding cast is introduced through an Arrival Letter immediately after registration. The
first action is a single person-centered choice, not a catalog of halls or strategies. The selected
disciple is sent to the server as `target_agent_id`; the server validates ownership and emits the
immediate training event that becomes the first consequence in the chronicle.

The first 60 minutes are an attachment window:

- Training resolves immediately in the player experience.
- The first mission returns in roughly 1-3 minutes.
- Discoveries and the first affinity signal appear immediately as narrative evidence, never as a
        client-displayed hidden score.
- The first chronicle consequence is available without waiting for the next dawn.

After the founding window, timing expands with the sect:

- Early Sect, days 1-7: training takes 10-30 minutes and missions 30-60 minutes.
- Developing Sect, week 2 onward: training and missions take hours.
- Mature sect eras: longer resolutions are presented through expected return language grounded in
        server state.

Every delayed resolution reserves a stable canonical event identity when the action is committed.
At the expected return boundary, the worker materializes that event, attaches its participants,
and then resolves the action lifecycle. Time never becomes gameplay authority by itself; it only
determines when the already-defined event is allowed to enter the world.

AI may render the committed consequence, but it does not choose the target, calculate resolution,
or create the event.

Every new game initializes with a tightly knit founding cast of **5 members**:

```mermaid
graph TD
    Master[1. Sect Master<br/>Founder & Steward<br/>Realm: Foundation Stage]
    Elder[2. Founding Elder<br/>Veteran Mentor<br/>Realm: Foundation / Core Peak]
    D1[3. Senior Disciple<br/>Latent Weapon Affinity<br/>Realm: Qi Condensation]
    D2[4. Junior Disciple<br/>Latent Elemental Seed<br/>Realm: Qi Condensation]
    D3[5. Novice Disciple<br/>Latent Discipline Focus<br/>Realm: Qi Condensation]

    Master -->|Appoints & Guides| Elder
    Master -->|Steers Attention| D1
    Master -->|Steers Attention| D2
    Master -->|Steers Attention| D3
    Elder -->|Mentors & Trains| D1
    Elder -->|Transmits Insights| D2
    Elder -->|Observes| D3
    D1 <-->|Rivalry / Camaraderie| D2
    D2 <-->|Shared Practice| D3
```

### Cast Profile Archetypes

| Role | Starting Realm | Base Purpose | Latent Seeds & Traits |
|---|---|---|---|
| **Sect Master** | Foundation Stage (Tier 2) | The player's founding steward; balanced stats, high leadership/willpower. | Trait: *Unyielding Founder*. High loyalty, generalist baseline. |
| **Founding Elder** | Foundation Stage (High) | The experienced veteran mentor; provides initial training efficiency bonus. | Trait: *Strict Mentor*. Carries 1 established secondary affinity (e.g., Staff or Alchemy). |
| **Disciple 1 (Martial Seed)** | Qi Condensation (Tier 1) | The martial vanguard candidate. | Latent Weapon Seed (e.g., Spear or Blade); Trait: *Fierce Ambition*. |
| **Disciple 2 (Elemental Seed)**| Qi Condensation (Tier 1) | The spiritual cultivator candidate. | Latent Elemental Seed (e.g., Fire or Wind); Trait: *Attuned Spirit*. |
| **Disciple 3 (Discipline Seed)**| Qi Condensation (Tier 1) | The scholar, scout, or alchemist candidate. | Latent Discipline Seed (e.g., Beast or Scholar); Trait: *Perceptive Mind*. |

---

## 2.1 The Complete 26-Realm Cultivation Ladder

Cultivation is the foundational metric of individual power, lifespan, combat scaling, prestige generation, and diplomatic gravity in the world simulation.

| Tier | Realm Name | Realm Category | Combat Base Multiplier | Breakthrough Prestige Base | Systemic Capabilities & World Influence |
|---|---|---|:---:|:---:|---|
| **0** | **Mortal** | Mortal Stage | $1.0\times$ ($10$ pts) | $+2$ pts | Unawakened physical labor; vulnerable to wild beasts. |
| **1** | **Body Tempering** | Mortal Stage | $2.5\times$ ($25$ pts) | $+5$ pts | Skin and bone refinement; immune to common mundane diseases. |
| **2** | **Qi Gathering** | Mortal Stage | $4.0\times$ ($40$ pts) | $+10$ pts | Sensing environmental Qi; can wield basic spiritual tools. |
| **3** | **Qi Condensation** | Qi Stage | $5.0\times$ ($50$ pts) | $+15$ pts | Internal Qi circulation; basic elemental manipulation & martial forms. |
| **4** | **Foundation Establishment** | Qi Stage | $20.0\times$ ($200$ pts) | $+40$ pts | Solid spiritual foundation; flight via spiritual weapons; 200-year lifespan. |
| **5** | **Core Formation** | Qi Stage | $80.0\times$ ($800$ pts) | $+100$ pts | Condenses internal Golden/Elemental Core; can lead expeditions into ruins. |
| **6** | **Golden Core** | Core Stage | $160.0\times$ ($1,600$ pts) | $+200$ pts | Flawless spiritual core; unlocks domain-infused techniques. |
| **7** | **Nascent Soul** | Core Stage | $320.0\times$ ($3,200$ pts) | $+450$ pts | Soul can survive body destruction; 1,000-year lifespan; creates lineages. |
| **8** | **Soul Transformation** | Core Stage | $600.0\times$ ($6,000$ pts) | $+800$ pts | Soul projects into the spiritual realm; can mentor multiple schools. |
| **9** | **Spirit Lord** | Grandmaster | $1,200.0\times$ ($12,000$ pts) | $+1,500$ pts | Commands regional spiritual veins; establishes sect-wide traditions. |
| **10**| **Void Walker** | Grandmaster | $2,500.0\times$ ($25,000$ pts) | $+2,500$ pts | Steps through dimensional folds; immune to mundane spatial traps. |
| **11**| **Domain Master** | Grandmaster | $5,000.0\times$ ($50,000$ pts) | $+4,000$ pts | Enforces individual Dao domain over battlefield radius. |
| **12**| **Heavenly Ascendant** | Ascendant | $10,000.0\times$ ($100,000$ pts)| $+6,500$ pts | Survives Heavenly Tribulation; commands celestial spirit arts. |
| **13**| **Saint** | Ascendant | $20,000.0\times$ ($200,000$ pts)| $+10,000$ pts | Saintly aura suppresses lower realms; revered across continents. |
| **14**| **Great Saint** | Ascendant | $40,000.0\times$ ($400,000$ pts)| $+15,000$ pts | Manifests Saint Avatar; leads grand inter-sect alliances. |
| **15**| **Dao Lord** | Sovereign | $80,000.0\times$ ($800,000$ pts)| $+25,000$ pts | Master of a fundamental universal Dao path. |
| **16**| **Dao King** | Sovereign | $160,000.0\times$ ($1.6\text{M}$ pts)| $+40,000$ pts | Commands legions of tributary sects; reshapes mountain ranges. |
| **17**| **Dao Emperor** | Sovereign | $350,000.0\times$ ($3.5\text{M}$ pts)| $+60,000$ pts | Sovereign authority over major realm spiritual planes. |
| **18**| **True Immortal** | Immortal | $750,000.0\times$ ($7.5\text{M}$ pts)| $+100,000$ pts | Transcends mortal aging; immune to physical decay. |
| **19**| **Earth Immortal** | Immortal | $1,500,000.0\times$ ($15\text{M}$ pts)| $+150,000$ pts | Anchors personal spirit into the planetary crust. |
| **20**| **Heavenly Immortal** | Immortal | $3,000,000.0\times$ ($30\text{M}$ pts)| $+250,000$ pts | Ascends to higher spiritual planes; commands stellar arrays. |
| **21**| **Golden Immortal** | Immortal | $6,000,000.0\times$ ($60\text{M}$ pts)| $+400,000$ pts | Indestructible golden body; impervious to regular Dao suppression. |
| **22**| **Immortal King** | Transcendent | $12,000,000.0\times$ ($120\text{M}$ pts)| $+600,000$ pts | Rules over immortal provinces; creates new heavenly laws. |
| **23**| **Immortal Emperor** | Transcendent | $25,000,000.0\times$ ($250\text{M}$ pts)| $+900,000$ pts | Commands the fate of entire realms and ancient star clusters. |
| **24**| **Celestial Sovereign**| Divine | $50,000,000.0\times$ ($500\text{M}$ pts)| $+1,500,000$ pts| Manipulates cosmic time and planar boundaries. |
| **25**| **Eternal Sovereign** | Supreme | $100,000,000.0\times$ ($1\text{B}$ pts)| $+3,000,000$ pts| Coexists with the Dao; immortal existence across all dimensions. |

---

## 2.2 Prestige System & Cultivation Multiplier Formula

Prestige represents the sect's historical visibility, authority, cultural gravity, and renown across the cultivation realm.

### 1. Primary Prestige Sources
- **Institutions**: Number and tier of constructed Emergent Halls and Array Citadels.
- **Schools & Lineages**: Provenance lineages preserved across generations.
- **Traditions**: Established composite sect traditions recognized in the realm annals.
- **Historic Discoveries**: Uncovered ancient ruins, translated scripture fragments, tamed primordial beasts.
- **Tournament & Duel Victories**: Formal competitive triumph over rival sects.
- **Alliance Leadership**: Leading or federating regional sect coalitions.
- **Age of Sect**: Natural institutional gravity accumulated over simulation cycles.

### 2. Cultivation-Scaled Prestige Gain Formula

Whenever a breakthrough or historical achievement occurs, prestige generation is scaled by who achieved it:

$$\text{PrestigeGain} = \text{BasePrestige}(\text{Event}) \times \left(1 + \frac{\text{RealmTier}(\text{Actor})}{5}\right) \times \text{Multiplier}_{\text{Status}}$$

Where:
- $\text{Multiplier}_{\text{Status}}$:
        - **Mortal / Novice Disciple**: $1.0\times$ (e.g. Mortal breakthrough: $+5$ Prestige)
        - **Senior Disciple**: $1.5\times$
        - **Founding Elder**: $3.0\times$ (e.g. Elder Foundation/Core breakthrough: $+100$ to $+300$ Prestige)
        - **Sect Master**: $5.0\times$ (Sect Master breakthroughs send shockwaves across the entire province)
        - **Famous / Legendary Cultivator**: $10.0\times$ multiplier.

$$\text{SectPrestigeMultiplier} = 1.0 + 0.05 \times \text{Realm}_{\text{Master}} + 0.03 \times \text{AvgRealm}_{\text{Elders}} + 0.01 \times \text{AvgRealm}_{\text{Disciples}}$$

---

## 2.3 Prestige-Driven Recruitment System

Recruitment scales dynamically with sect prestige. Unknown sects struggle to attract wanderers, whereas legendary sects have queues of talented candidates at their gates.

### 1. Sect Prestige Tiers & Population Caps

| Sect Renown Tier | Required Prestige | Disciple Capacity | Monthly Recruit Pool | Base Quality Distribution |
|---|:---:|:---:|:---:|---|
| **Unknown Sect** | $0 - 100$ | $3 - 8$ | $1 - 2$ candidates | $85\%$ Common, $15\%$ Promising |
| **Local Sect** | $101 - 500$ | $10 - 20$ | $3 - 5$ candidates | $60\%$ Common, $30\%$ Promising, $10\%$ Talented |
| **Established Sect** | $501 - 2,500$ | $20 - 40$ | $6 - 10$ candidates | $30\%$ Common, $45\%$ Promising, $20\%$ Talented, $5\%$ Exceptional |
| **Renowned Sect** | $2,501 - 10,000$ | $40 - 80$ | $12 - 20$ candidates | $10\%$ Common, $35\%$ Promising, $40\%$ Talented, $14\%$ Exceptional, $1\%$ Legendary |
| **Legendary Sect** | $10,000+$ | $80 - 150+$ | $25 - 40$ candidates | $5\%$ Common, $20\%$ Promising, $45\%$ Talented, $25\%$ Exceptional, $5\%$ Legendary |

### 2. Recruit Potential Tiers

1. **Common**: Mortal talent; slow breakthrough rate; low attribute ceiling ($50$ max).
2. **Promising**: Solid foundation; capable of reaching Foundation Establishment ($75$ max attributes).
3. **Talented**: Natural affinity alignment; $2\times$ mastery acquisition speed ($100$ max attributes).
4. **Exceptional**: Innate Dao constitution; unlocks unique personal traits; Core Formation/Nascent Soul potential ($150$ max attributes).
5. **Legendary**: Heavenly Spirit Root; fated protagonist or supreme reincarnator; capable of ascending to Sovereign & Immortal realms ($250+$ max attributes).

### 3. Recruit Talent Preferences & Identity Reinforcement

Recruits possess innate preferences and actively seek sects that align with their talents:
- **Fire/Spear Talent**: Drawn to sects with active Flame Shrines and Spear Sanctums.
- **Beast Talent**: Drawn to sects with Beast Pavilions and wild creature packs.
- **Scholar/Alchemy Talent**: Drawn to sects with Scripture Archives and Pill Forges.

*Systemic Consequence*: As a sect’s emergent DNA tilts toward specific traditions, it naturally attracts recruits that further deepen that exact specialization.

---

## 2.4 Affinity Advantage System (Small & Meaningful Interactions)

Combat and challenge resolutions incorporate non-dominant, tactical affinity advantage multipliers ($+5\%$ to $+15\%$ advantage):

```mermaid
flowchart LR
                subgraph Elemental Cycle (Generation & Suppression)
                                Water -->|Extinguishes +10%| Fire
                                Fire -->|Burns +10%| Wood
                                Wood -->|Depletes +10%| Earth
                                Earth -->|Absorbs/Dams +10%| Water
                                Metal -->|Chops +10%| Wood
                                Lightning -->|Conducts +15%| Water
                                Ice -->|Freezes +10%| Water
                end
```

### 1. Elemental Interactions
- **Water > Fire**: $+10\%$ Damage Mitigation against Flame arts.
- **Fire > Wood**: $+10\%$ Bonus Damage against Vitality/Wood defenses.
- **Wood > Earth**: $+10\%$ Armor Penetration against Mountain barriers.
- **Earth > Water**: $+10\%$ Stability & Barrier Reflection against Tides.
- **Metal > Wood**: $+10\%$ Sharp Slashing Advantage.
- **Lightning > Water**: $+15\%$ Conductive Shock & Stun chance.
- **Ice > Water**: $+10\%$ Chill / Freeze slowdown.

### 2. Weapon Tactical Interactions
- **Spear > Sword**: $+10\%$ Reach & Piercing advantage against close-blade parries.
- **Sword > Dagger**: $+10\%$ Evasion and spacing control against short stealth blades.
- **Dagger > Bow**: $+15\%$ Close-quarters lethality against ranged snipers.
- **Bow > Spear**: $+10\%$ Range kite advantage across open terrain.
- **Hammer > Blade**: $+15\%$ Guard crush and posture break against lightweight sabers.
- **Staff > Hammer**: $+10\%$ Deflection & parry agility against slow heavy swings.

---

## 3. The 3 Affinity Taxonomies (The 21 Dimensions)

Affinities are divided into three orthogonal taxonomies of 7, 8, and 6 dimensions respectively:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        THE 21 AFFINITY DIMENSIONS                       │
├───────────────────┬─────────────────────────┬───────────────────────────┤
│ 1. WEAPON (7)     │ 2. ELEMENTAL (8)        │ 3. DISCIPLINE (6)         │
├───────────────────┼─────────────────────────┼───────────────────────────┤
│ • Sword           │ • Fire (Yang/Flame)     │ • Beast (Taming/Feral)    │
│ • Spear           │ • Water (Yin/Fluid)     │ • Scholar (Scripture/Law) │
│ • Bow             │ • Earth (Solid/Mountain)│ • Alchemy (Elixirs/Pills) │
│ • Blade (Saber)   │ • Wind (Gale/Flow)      │ • Formation (Arrays/Rune) │
│ • Hammer          │ • Lightning (Thunder)   │ • Shadow (Stealth/Assn)   │
│ • Staff           │ • Ice (Glacial/Frost)   │ • Spirit (Divination/Qi) │
│ • Dagger          │ • Wood (Vitality/Flora) │                          │
│                   │ • Metal (Ore/Refining)  │                          │
└───────────────────┴─────────────────────────┴──────────────────────────┘
```

---

## 4. The 21 Unlockable Emergent Halls & Schools

At game start, **no specialized halls exist**. As disciples train, meditate, research, and complete expeditions, they generate **Affinity Points**. When specific thresholds and milestone conditions are met, the sect triggers a canonical `discovery` event that unlocks and builds the corresponding Hall.

```mermaid
flowchart LR
    Practice[Daily Decisions & Expeditions] --> Accumulate[Accumulate Affinity Points<br/>Weapon / Element / Discipline]
    Accumulate --> Milestone{Disciple Milestone Reached?<br/>Score >= 100 & 1 Breakthrough}
    Milestone -- Yes --> Unlock[Unlock & Construct Emergent Hall]
    Milestone -- No --> Reinforce[Continue Deepening Latent Insights]
```

### 1. Weapon Halls (7)

| Hall Name | Associated Weapon | Unlock Conditions | Emergent Benefit |
|---|---|---|---|
| **Sword Pavilion** | Sword | Accumulated 100 Sword Affinity + 1 Disciple masters a Sword Technique | $+20\%$ Sword mastery gain; unlocked Sword Formation training. |
| **Spear Sanctum** | Spear | Accumulated 100 Spear Affinity + 1 Disciple completes 3 successful field charges | $+25\%$ Armor penetration on expeditions; unlocks Spear Lineages. |
| **Gale Archery Range** | Bow | Accumulated 100 Bow Affinity + 1 Disciple survives a long-range skirmish | Unlocks ranged scouting; $+30\%$ Ambush evasion on expeditions. |
| **Tiger Blade Courtyard** | Blade (Saber) | Accumulated 100 Blade Affinity + 1 Disciple achieves a martial victory under injury | $+20\%$ Offensive critical rate; unlocks Berserk Blade forms. |
| **Mountain Hammer Forge** | Hammer | Accumulated 100 Hammer Affinity + 1 Disciple extracts rare ore in expeditions | $+25\%$ Weapon durability & siege/ruin barrier destruction speed. |
| **White Cloud Cloister** | Staff | Accumulated 100 Staff Affinity + 1 Disciple achieves balance breakthrough | $+20\%$ Defensive parry & crowd-control resilience. |
| **Shadow Dagger Den** | Dagger | Accumulated 100 Dagger Affinity + 1 Disciple resolves an espionage event | $+35\%$ Assassination & stealth reconnaissance success. |

### 2. Elemental Halls (8)

| Hall Name | Associated Element | Unlock Conditions | Emergent Benefit |
|---|---|---|---|
| **Crimson Flame Shrine** | Fire | 100 Fire Affinity + 1 Breakthrough in high-temperature or summer cycle | Infuses attacks with burn damage; accelerates forge refining. |
| **Tide & Stream Sanctum** | Water | 100 Water Affinity + 1 Meditation cycle by natural spring/river | $+25\%$ Qi recovery rate; grants fluid defensive mitigation. |
| **Iron Mountain Pillar** | Earth | 100 Earth Affinity + 1 Disciple survives extreme crushing trauma | $+30\%$ Physical defense; enhances sect fortification against sieges. |
| **Gale Spire** | Wind | 100 Wind Affinity + 1 Disciple navigates a mountain pass storm | $+25\%$ Expedition travel speed; unlocks agile evasion arts. |
| **Thunder Peak Altar** | Lightning | 100 Lightning Affinity + 1 Disciple survives heavenly tribulation shock | $+30\%$ Burst shock damage; increases breakthrough speed. |
| **Frost Jade Pavilion** | Ice | 100 Ice Affinity + 1 Disciple meditates in winter frost or glacial cave | Slows and freezes enemy actions; preserves elixirs from spoilage. |
| **Verdant Grove** | Wood | 100 Wood Affinity + 1 Disciple harvests rare spiritual herbs | $+25\%$ Natural healing rate; enhances herb garden crop yields. |
| **Refined Metal Bastion** | Metal | 100 Metal Affinity + 1 Disciple crafts a high-grade weapon | $+20\%$ Weapon hardness & slashing protection. |

### 3. Special Discipline Halls (6)

| Hall Name | Associated Discipline | Unlock Conditions | Emergent Benefit |
|---|---|---|---|
| **Spirit Beast Pavilion** | Beast | 100 Beast Affinity + 1 Successful taming of a spiritual creature | Enables beast companions on expeditions; $+20\%$ tracking. |
| **Grand Scripture Archive** | Scholar | 100 Scholar Affinity + 1 Ancient fragment deciphered | Accelerates technique research; $+30\%$ memory clarity in chronicles. |
| **Nine Cauldron Chamber** | Alchemy | 100 Alchemy Affinity + 1 Batch of spiritual elixirs refined | Unlocks pill crafting for breakthrough boosts and injury healing. |
| **Eight Trigram Array Hall**| Formation | 100 Formation Affinity + 1 Defensive ward successfully placed | Enables defensive barrier wards over the sect compound. |
| **Nightfall Enclave** | Shadow | 100 Shadow Affinity + 1 Successful infiltration/covert defense | Unlocks reconnaissance networks; protects sect from rival spies. |
| **Soul Spring Sanctum** | Spirit | 100 Spirit Affinity + 1 High-level spiritual resonance breakthrough | Enhances intuition, divination of world crises, and mental defense. |

---

## 5. The Hidden Sect DNA Engine

The Sect DNA engine is an append-only, deterministic scoring system running beneath the simulation.

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        SECT DNA VECTOR SCHEMA                          │
├────────────────────────────────────────────────────────────────────────┤
│ Vector = {                                                             │
│   weapons:     { sword: 65, spear: 120, bow: 10, blade: 5, ... },      │
│   elements:    { fire: 140, water: 15, lightning: 40, wind: 10, ... }, │
│   disciplines: { beast: 30, scholar: 85, alchemy: 110, ... },          │
│   traits:      { aggressive: +15, scholarly: +25, isolationist: -10 }  │
│ }                                                                      │
└────────────────────────────────────────────────────────────────────────┘
```

### Accumulation Rules

$$\Delta \text{Affinity}(k) = \text{BaseGain} \times (1 + \text{DiscipleLoyalty}) \times \text{DecisionMultiplier} \times \text{EventSeverity}$$

1. **Daily Decisions**: Allocating Momentum to *Fund Sword Hall* grants $+8.0$ Sword affinity, $+2.0$ Defense, and triggers $-1.5$ counter-pressure on opposing disciplines (e.g. Diplomacy).
2. **Expedition Outcomes**: Slaying a Fire Salamander grants $+12.0$ Fire affinity, $+6.0$ Beast affinity, and $+4.0$ Weapon affinity used in the battle.
3. **Breakthrough Resonances**: A disciple breaking through in winter while wielding a Spear grants $+20.0$ Ice affinity and $+15.0$ Spear affinity.

### Decay & Natural Opposition
- **Inactivity Decay**: If an affinity dimension receives 0 reinforcement over 7 consecutive days, it decays at $2.5\%$ per day ($5.0\%$ if above School tier).
- **Elemental Opposition Pressure**: Gaining large amounts of Fire affinity applies slight erosion pressure ($15\%$ ratio) on conflicting Water/Ice affinity unless actively balanced by a dual-element cultivation tradition.

---

## 6. Disciple Combat & Resolution Model

Combat in *Chronicles of the Unknown* is fully deterministic and server-authoritative. Disciples resolve battles during expeditions, defensive raids, and rival encounters using a 6-layer formulation:

```mermaid
flowchart TD
    A[1. Cultivation Realm Base<br/>Tier 1: Qi Condensation to Tier 7: Mahayana] --> Total[Combat Effectiveness Score]
    B[2. Core Attributes<br/>Physique, Qi Spirit, Agility, Perception, Will] --> Total
    C[3. Weapon & Elemental Masteries<br/>Affinity Levels & School Tiers] --> Total
    D[4. Character Traits<br/>Courageous, Berserk, Cold-Blooded, Strategic] --> Total
    E[5. Relationship Morale & Team Synergy<br/>Mentors + Friends Boost / Grudges Penalize] --> Total
    F[6. Bounded Luck Roll<br/>Deterministic PRNG Seed within ±5%] --> Total
```

### Combat Effectiveness Formulation

$$\text{Power} = \text{RealmBase} \times \left(1 + \sum \frac{\text{Attr}_i}{100}\right) \times (1 + M_{\text{weapon}} + M_{\text{elem}}) \times (1 + T_{\text{trait}}) \times (1 + R_{\text{rel}}) \times (1 + \text{Roll})$$

1. **Realm Base Multiplier**:
   - Mortal: $10$
   - Qi Condensation (T1): $50$
   - Foundation (T2): $200$
   - Core Formation (T3): $800$
   - Nascent Soul (T4): $3,200$
2. **Attributes**:
   - *Physique*: Direct physical damage and injury resistance.
   - *Qi Spirit*: Elemental technique scaling and internal barrier health.
   - *Agility*: Turn initiative and evasion probability.
   - *Perception*: Critical strike detection and trap/ambush avoidance.
   - *Willpower*: Morale retention and psychological trauma resistance.
3. **Masteries & Synergies**:
   - Masteries scale based on the disciple's affinity level and unlocked Hall tier ($+10\%$ Individual $\rightarrow +50\%$ Sect Identity).
4. **Relationship Synergy Modifiers**:
   - Pairing a **Mentor and Disciple** in the same combat: $+15\%$ combat effectiveness; Mentor will take lethal blows for Disciple.
   - Pairing **Close Friends / Blood Brothers**: $+10\%$ mutual defense and combo attack probability.
   - Pairing disciples with **Active Grudges / Rivalry**: $-10\%$ coordination penalty, but $+15\%$ individual competitive breakthrough chance if one out-performs the other.
5. **Bounded Randomness**:
   - Derived from `_deterministic_seed` within $[-0.05, +0.05]$ to prevent absolute predictability while guaranteeing replay idempotency.

---

## 7. Tri-Affinity Synergies & Elemental Interactions

Affinity dimensions do not exist in isolation—they combine into **Tri-Affinity Synergies**:

```mermaid
flowchart TD
    Weapon[Weapon Affinity<br/>e.g., Spear] <--> Element[Elemental Affinity<br/>e.g., Fire]
    Element <--> Discipline[Discipline Affinity<br/>e.g., Alchemy]
    Discipline <--> Weapon

    Weapon & Element & Discipline --> Composite[Composite Emergent Identity:<br/>'Scorched Spear Alchemists']
```

### Weapon $\times$ Element Synergies

| Weapon | Element | Synergy Archetype | Tactical Combat Effect |
|---|---|---|---|
| **Spear** | **Fire** | *Blazing Lance* | High-piercing armor shred with lingering burn debuffs. |
| **Spear** | **Lightning** | *Thunder Piercer* | Rapid armor-penetrating thrusts with stun chance. |
| **Sword** | **Ice** | *Glacial Blade* | Precision parries that slow enemy attack speed. |
| **Sword** | **Wind** | *Gale Sword* | Multi-target sweeping strikes with high evasion. |
| **Bow** | **Wind** | *Tempest Arrow* | Extreme range snipes ignoring wind/distance penalties. |
| **Bow** | **Shadow** | *Phantom Archer* | Undetected ambushes that eliminate high-value targets. |
| **Hammer** | **Earth** | *Quake Smasher* | Heavy AOE ground slams; shatters formations and shields. |
| **Dagger** | **Shadow/Fire**| *Ash Strike* | Lethal backstabs that combust enemy armor from behind. |
| **Staff** | **Water/Wood** | *Flowing Life Staff* | Crowd control sweeps coupled with regenerative area aura. |

### Discipline $\times$ Element / Weapon Synergies

| Discipline | Element / Weapon | Synergy Archetype | Strategic Sect Effect |
|---|---|---|---|
| **Beast** | **Fire / Spear** | *Infernal Packmaster* | Mounts beasts in spearfighting; unlocks Flame Hound taming. |
| **Scholar** | **Wind / Sword** | *Imperial Verse Sword* | Disciples gain Qi while writing chronicles; high diplomacy leverage. |
| **Alchemy** | **Fire / Wood** | *Nine Sun Herbology* | Pills crafted with $2\times$ potency; disciples resist poison and fire. |
| **Formation** | **Earth / Metal** | *Impenetrable Citadel* | Sect compound immune to basic monster surges and rival raids. |
| **Shadow** | **Ice / Dagger** | *Frost Assassin* | Covert operations leave zero traceable evidence. |
| **Spirit** | **Lightning / Staff**| *Celestial Diviner* | Disciples predict world crisis events 3 days in advance. |

---

## 8. Early-Game Pacing & Progression Curve

```text
================================================================================
                       EARLY-GAME PROGRESSION TIMELINE
================================================================================
Days 1 - 7:   FOUNDATION & SPARK
              • Fast individual breakthroughs (Mortal -> Qi Condensation).
              • Disciples manifest individual weapon & elemental affinities.
              • First Hall Discovery trigger (~Day 4-6).
              • 3 founding disciples forge first friendships/rivalries.
--------------------------------------------------------------------------------
Days 7 - 30:  IDENTITY DISCOVERY & LINEAGES
              • First Lineage created as Elder mentors Disciple in specific arts.
              • 2-3 Specialized Halls constructed.
              • Dual-affinity synergies begin blending (e.g. Fire + Spear).
              • First Composite Identity Discovery event declared by Chronicle.
--------------------------------------------------------------------------------
Days 30+:     SECT TRADITION & REALM SPECIALIZATION
              • Schools emerge organically from mature Halls after 3 matching milestone events (e.g. Azure Edge School).
              • Traditions crystallize after sustained school history and multi-generational historical deeds.
              • Prestige scales past 1,000+, unlocking continental recruitment & alliances.
              • Established Tradition recognized across the realm.
              • Rival sects adapt their behavior (hostility, trade, or alliance).
              • Legendary technique creation from multi-generational history.
================================================================================
```

---

## 9. Strategic Expedition Architecture: Split vs. Grouped Teams

When sending disciples into the world (mountains, ancient ruins, wild forests, monster territories), the player chooses team allocation:

```mermaid
flowchart TD
    DecideExpedition{Expedition Strategy} -->|Option A: Split Teams| Split[2-3 Small Exploration Pairs]
    DecideExpedition -->|Option B: Grouped Cohort| Grouped[1 Unified Strike Cohort]

    Split --> S_Out[High Discovery Rate<br/>+ Multiple Map Sectors Explored<br/>+ High Opportunity Count<br/>- High Danger & Ambush Vulnerability]
    Grouped --> G_Out[Overwhelming Combat Power<br/>+ High Success & Boss Defeat Rate<br/>+ Deep Relationship Bonding<br/>- Narrow Geographic Coverage]
```

### Risk/Reward Breakdown

| Expedition Mode | Map Coverage | Discovery Rate | Danger & Injury Risk | Social Impact | Best Used When |
|---|:---:|:---:|:---:|---|---|
| **Split Teams** (2–3 pairs) | **$3\times$ Wide** | **High** (Multiple concurrent ruins found) | **High** (Disciples may get cornered, injured, or forced to flee) | Develops pair-wise trust or isolated rivalries. | Searching for new ore deposits, herbs, or mapping uncharted territory. |
| **Grouped Team** (All 5 together) | **$1\times$ Focused** | **Concentrated** (Single target conquered) | **Low** (Elder protects disciples; overwhelming power) | Builds sect-wide camaraderie; mentor protects novices. | Conquering dangerous ancient ruins, fighting territorial demon beasts. |

---

## 10. End-to-End Player Experience Proofs

### Scenario A: How a Sect Organically Becomes "Fire-Spear"

```text
Day 1:  Player allocates Momentum into martial drills and field scouting.
        Disciple Li Wei exhibits a natural preference for the spear.
Day 3:  Grouped expedition to Red Ridge: Li Wei slays a Fire Salamander with a spear thrust.
        Generates +15 Spear Affinity, +20 Fire Affinity.
Day 6:  Discovery Event: "Spear Sanctum unlocked."
        Chronicle records: "The courtyard echoes with the resonant strike of iron spears."
Day 12: Elder Xiao Feng passes a flame-attuned breathing technique to Li Wei (Lineage formed).
        Li Wei achieves Foundation realm breakthrough during a summer solstice.
Day 21: Discovery Event: "Emergent Identity: Scorched Spear Lineage recognized."
        Spear attacks now carry natural flame resonance.
Day 35: The realm's annals and rival sects refer to the sect as:
        "The Blazing Spear Sect of Azure Peak."
```

### Scenario B: How a Sect Organically Becomes "Beast-Scholar"

```text
Day 1:  Player allocates Momentum into Archive research and herb expeditions.
        Disciple Bai Ling studies ancient scriptures in the library.
Day 4:  Split expedition: Disciple Chen Yang discovers an injured Spirit Hawk and nurses it.
        Generates +18 Beast Affinity, +15 Scholar Affinity.
Day 7:  Discovery Event: "Grand Scripture Archive unlocked."
        Bai Ling deciphers an ancient manual on Spirit Beast Communication.
Day 16: Chen Yang successfully tames the Spirit Hawk to scout mountain passes.
        Discovery Event: "Spirit Beast Pavilion constructed."
Day 28: Discovery Event: "Composite Identity: Verdant Beast Scholars recognized."
        Disciples ride spiritual beasts while compiling realm records.
Day 35: The Chronicle records:
        "Scholars of the Beast-Library valley have mapped the eastern trade routes."
```

---

## 11. Success Criteria Checklist

- [x] **No class selector**: Sects begin with zero pre-chosen specialized halls.
- [x] **Fixed 5-member starting cast**: 1 Master, 1 Elder, 3 Disciples.
- [x] **21 Emergent Halls**: 7 Weapon + 8 Elemental + 6 Special disciplines with concrete unlock rules.
- [x] **Deterministic combat engine**: Realm base $\times$ Attributes $\times$ Masteries $\times$ Traits $\times$ Relationships $\times$ Seeded PRNG ($\pm 5\%$).
- [x] **Dynamic risk/reward expeditions**: Split teams vs. Grouped teams.
- [x] **Pacing verified**: Days 1–7 (Foundation), Days 7–30 (Identity Discovery), Days 30+ (Specialization).
- [x] **Player sentiment achieved**: Players describe their sect by what they organically created, not what they clicked in a menu.
