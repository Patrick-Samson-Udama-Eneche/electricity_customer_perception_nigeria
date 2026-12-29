# Survey Instrument: Item Bank

we generate this file from `data/codebook.json` with `src/build_questionnaire.py`
and regenerate it after any change to the codebook.

> **Scope.** Metering is outside the scope of this study.
> The `MeteringSystem` variable is not part of the instrument as we analyse it.

> **Fixed items.** In later surveys, we do not
> renumber or reword an existing item code or response scale; new items append
> with new codes. See `protocol/PROTOCOL.md`.

---

## Section 1. Household and dwelling characteristics

Single response per item.

**Density**

- `1`: Low-Density Layouts
- `2`: Medium Density
- `3`: High-Density Layouts

**Location**

- `1`: Trans Ekulu
- `2`: GRA
- `3`: New Haven
- `4`: Maryland
- `5`: Abakpa
- `6`: Emene

**Gender**

- `1`: Male
- `2`: Female

**AgeGroup**

- `1`: 18-25 Years
- `2`: 26-35 Years
- `3`: 36-45 Years
- `4`: 46-55 Years
- `5`: 56-65 Years
- `6`: 66 Years and Above

**Marital**

- `1`: Married
- `2`: Widowed
- `3`: Separated
- `4`: Single

**Persons**

- `1`: 1 Person
- `2`: 2 Persons
- `3`: 3 Persons
- `4`: 4 Persons
- `5`: 5 Persons
- `6`: 6 Persons
- `7`: 7 or more Persons

**HomeRental**

- `1`: Own
- `2`: Rent
- `3`: Others

**HouseType**

- `1`: Room Apartment
- `2`: 1 Bedroom Flat (self-Con)
- `3`: 2-4 Bedroom Flat
- `4`: Detached/ Semi-detached Bungalow
- `5`: Detached/ Semi-detached Duplex

**EducationLevel**

- `0`: No formal education
- `1`: SSCE
- `2`: OND/ NCE
- `3`: HND/ BSc Degree
- `4`: Masters Degree
- `5`: PhD

**Employment**

- `1`: Self-employed
- `2`: Civil/ Public Servant
- `3`: Farmer
- `4`: Artisan
- `5`: Students
- `6`: Retired
- `7`: Unemployed
- `8`: Others

**MonthlyIncome**

- `1`: N 100,000 and below
- `2`: N 101,000 – N 200,000
- `3`: N 201,000 – N 300,000
- `4`: N 301,000 - N 500,000
- `5`: N 500,000 - 700,000
- `6`: N 700,000 and Above

**BEFOREElectricityCost**

- `1`: N 10,000 and below
- `2`: N 10,001 – N 20,000
- `3`: N 20,001 – N 30,000
- `4`: N 30,001 - N 40,000
- `5`: N 40,001 - N 50,000
- `6`: N 50,000 and above

**AFTERElectricity**

- `1`: N 10,000 – N 20,000
- `2`: N 20,001 – N 40,000
- `3`: N 40,001 – N 60,000
- `4`: N 60,001 – N 80,000
- `5`: N 80,001 and above

## Section 2. Consumer satisfaction

Satisfaction with price, supply and service quality since the tariff increase. Source-file header: `ConsumersSatisfaction`.

Response scale (all 10 items): `1` Strongly Disagree, `2` Disagree, `3` Not Sure, `4` Agree, `5` Strongly Agree

Composite score `ConsumerSatisfaction` = mean of the 10 item responses.

| Code | Item |
|---|---|
| `C1` | I am satisfied with the new Band A electricity price |
| `C2` | I am satisfied with the electricity supply since the tariff increase |
| `C3` | The duration of power supply has increased since the new electricity tariff |
| `C4` | I receive up to 20 hours power supply per day |
| `C5` | The number of outages per day has reduced since the tariff increase |
| `C6` | The outage(s) duration has reduced since the tariff increase |
| `C7` | The quality of the electricity supply has improved since the tariff increase |
| `C8` | I am willing to continue paying the electricity tariff, for the electricity company to maintain the current electricity supply we receive |
| `C9` | I am willing to pay more to improve electricity supply |
| `C10` | The time taken by the electricity distribution company to respond to fault (e.g. transformer breakdown) has improved |

## Section 3. Post-subsidy removal behaviour

Changes in household electricity use since the tariff increase. Source-file header: `PostRemovalBehavior`.

Response scale (all 10 items): `1` Strongly Disagree, `2` Disagree, `3` Not Sure, `4` Agree, `5` Strongly Agree

Composite score `AnovaP` = mean of the 10 item responses.

| Code | Item |
|---|---|
| `P1` | I have replaced energy-consuming appliances with energy-saving appliances |
| `P2` | I am now mindful of buying only energy-saving appliances |
| `P3` | I have adjusted electrical appliance usage to reduce energy consumption |
| `P4` | I turn off lights when I leave the room |
| `P5` | I unplug electrical and electronic appliances when they are not in use |
| `P6` | I often go many days without electricity because I did not recharge my pre-paid meter |
| `P7` | I make use of rechargeable lighting to reduce my energy consumption |
| `P8` | I have reduced usage of some electrical appliances to reduce energy consumption |
| `P9` | I have completely stopped using some appliances to reduce energy consumption |
| `P10` | I use other electricity sources to meet my household needs since the tariff increase |

> **Note.** `P6` references a pre-paid meter. We retain it because it
> measures a consumption-limiting behaviour. The meter appears only as
> the mechanism. It is the sole remaining reference to metering.

## Section 4. Perceived impact

Perceived effect of the tariff increase on household welfare and expenditure. Source-file header: `PercievedImpact`.

Response scale (all 10 items): `1` Strongly Disagree, `2` Disagree, `3` Not Sure, `4` Agree, `5` Strongly Agree

Composite score `AnovaPI` = mean of the 10 item responses.

| Code | Item |
|---|---|
| `PI1` | I have stopped using grid-electricity supply since the electricity tariff increase |
| `PI2` | The tariff increase has impacted negatively on my household disposable income |
| `PI3` | The tariff increase has reduced my affordability for other household necessities such as food, housing, transport |
| `PI4` | I forego other household necessities to be able to afford the electricity purchase |
| `PI5` | I have reduced my household energy consumption due to the electricity tariff increase |
| `PI6` | The intentional reduction in electricity consumption and affordability affects my comfort and general well-being |
| `PI8` | I have shifted from using electricity for cooking to using charcoal or firewood. |
| `PI9` | I have shifted from using electricity for heating to using charcoal or firewood. |
| `PI10` | Reduced use of electricity due to higher tariff, for lighting impacts my children or wards education (doing homework, reading books, etc.) |
| `PI11` | Inability to afford electricity widens the socioeconomic gap between the affluent and the poor |

> **Note.** `PI7` does not exist. The block runs PI1–PI6 and PI8–PI11
> (10 items). The numbering gap originates in the instrument, not in
> data loss.

## Section 5. Renewable-energy perceptions, intentions and uptake readiness

Perceptions of, intentions towards, and readiness to adopt solar PV and battery storage. We analyse this block as a formative index, not a reflective scale (α = .625), and report each facet separately in `table23_renewable_index_sensitivity.csv`. Source-file header: `RenewableUptake`.

Response scale (all 10 items): `1` Strongly Disagree, `2` Disagree, `3` Not Sure, `4` Agree, `5` Strongly Agree

Composite score `AnovaR` = mean of the 10 item responses.

| Code | Item |
|---|---|
| `R1` | With the new electricity tariff, solar system is more cost-effective. |
| `R2` | Solar is cheaper than grid-power power supply in the long run |
| `R3` | Solar is more reliable than the grid-supply |
| `R4` | I have installed solar system in my home, after the electricity tariff increase |
| `R5` | I am considering installing solar system in my home |
| `R6` | The initial investment cost of installing solar system is a major challenge for me |
| `R7` | I installed batteries (battery energy storage system (BESS)) since the new electricity tariff |
| `R8` | I am considering installing batteries (battery energy storage system (BESS)) in my home |
| `R9` | The initial investment cost of installing the battery energy storage system is a major challenge for me |
| `R10` | I am willing to take out loan to purchase and install solar power system in my home |

---

## Items collected but excluded from analysis

- **`S1`–`S10` (Support Instruments):** a ten-item block on policy support
  measures. 302 of 309 respondents (97.7%) left the entire block blank, so it
  is unusable as a construct and we drop it at ingestion. Before we reinstate it in a
  future survey, we need to establish why it was not answered.
- **`MeteringSystem`:** outside the scope of this study.
