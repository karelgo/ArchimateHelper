# Claims platform renewal

*Samenvatting van ArchiMate-gezichtspunten, gegenereerd op 2026-03-14T09:30:00Z uit sessie `0123456789abcdef0123456789abcdef` (schema 1.0).*

| | |
|---|---|
| **Doel** | Replace the mainframe claims engine with a supported platform before vendor support ends. |
| **Beslissing die dit ondersteunt** | Whether to buy a claims package or extend the existing case management system. |
| **Publiek** | executive sponsor, business owner, solution architect, security officer |
| **In scope** | Claims intake, assessment and payment for private lines. |
| **Buiten scope** | Commercial lines, fraud investigation tooling, the customer portal. |
| **Tijdshorizon** | next (6-18 months) |
| **Beschreven delen van de architectuur** | Motivatie, Strategie, Bedrijf, Applicatie, Technologie en fysiek, Implementatie en migratie |

## Wat is vastgelegd

| Laag | Elementen | Typen |
|---|---|---|
| Motivatie | 18 | Analyse (2), Randvoorwaarde (2), Drijfveer (2), Doel (2), Resultaat (2), Principe (2), Eis (3), Belanghebbende (3) |
| Strategie | 9 | Capability (3), Handelwijze (2), Resource (1), Waardestroom (3) |
| Bedrijf | 11 | Bedrijfsactor (2), Bedrijfsobject (2), Bedrijfsproces (3), Bedrijfsrol (2), Bedrijfsdienst (1), Product (1) |
| Applicatie | 9 | Applicatiecomponent (3), Applicatie-interface (1), Applicatiedienst (3), Data-object (2) |
| Technologie en fysiek | 6 | Artefact (1), Netwerk (1), Node (2), Systeemsoftware (1), Technologiedienst (1) |
| Implementatie en migratie | 9 | Op te leveren product (2), Hiaat (1), Plateau (3), Werkpakket (3) |
| **Totaal** | **62** | 43 relaties |

## Gegenereerde gezichtspunten

| Plaat | Gezichtspunt | Elementen | Relaties |
|---|---|---|---|
| Belanghebbenden | Belanghebbenden | 11 | 4 |
| Doelrealisatie | Doelrealisatie | 13 | 3 |
| Eisrealisatie | Eisrealisatie | 11 | 6 |
| Motivatie | Motivatie | 18 | 8 |
| Capability-overzicht | Capability-overzicht | 12 | 6 |
| Waardestroom | Waardestroom | 11 | 3 |
| Samenwerking bedrijfsprocessen | Samenwerking bedrijfsprocessen | 13 | 6 |
| Product | Product | 12 | 5 |
| Applicatiestructuur | Applicatiestructuur | 9 | 3 |
| Samenwerking applicaties | Samenwerking applicaties | 9 | 3 |
| Applicatiegebruik | Applicatiegebruik | 19 | 15 |
| Technologie | Technologie | 6 | 1 |
| Deployment | Deployment | 14 | 7 |
| Informatiestructuur | Informatiestructuur | 6 | 2 |
| Gelaagd overzicht (overzicht) | Gelaagd overzicht | 25 | 25 |
| Gelaagd overzicht (detail 1 van 3) | Gelaagd overzicht | 25 | 17 |
| Gelaagd overzicht (detail 2 van 3) | Gelaagd overzicht | 25 | 9 |
| Gelaagd overzicht (detail 3 van 3) | Gelaagd overzicht | 12 | 6 |
| Implementatie en migratie | Implementatie en migratie | 9 | 6 |
| Migratie | Migratie | 4 | 2 |

Elke plaat hieronder is één tabblad in het bijbehorende `.drawio`-bestand, in dezelfde volgorde.

## Belanghebbenden

**Doel.** Laat zien wie belang heeft bij dit project en wat hen drijft.

**Bedoeld voor.** opdrachtgever, business owner, enterprise-architect.

**Wat deze plaat laat zien.** Iedere persoon of groep met een belang bij de uitkomst, met de drijfveren en doelen waar ze aan hangen. Gebruik deze plaat om te controleren of niemand belangrijks ontbreekt en of achter elke drijfveer iemand staat.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Belanghebbende | Head of claims | huidig | M. Vermeer |
| Belanghebbende | Chief information officer | huidig | — |
| Belanghebbende | Data protection officer | huidig | — |
| Drijfveer | Mainframe support ends | huidig | — |
| Drijfveer | Claims handling is too slow | huidig | — |
| Analyse | No in-house mainframe skills remain | huidig | — |
| Analyse | Manual re-keying causes most delay | huidig | — |
| Doel | Settle claims within three days | huidig | Head of claims |
| Doel | Run on supported technology | huidig | CIO |
| Resultaat | Median settlement time of three days | huidig | Head of claims |
| Resultaat | Zero unsupported components in production | huidig | CIO |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Head of claims | hangt samen met | Claims handling is too slow | — |
| Chief information officer | hangt samen met | Mainframe support ends | — |
| No in-house mainframe skills remain | beïnvloedt | Mainframe support ends | — |
| Manual re-keying causes most delay | beïnvloedt | Claims handling is too slow | — |

## Doelrealisatie

**Doel.** Laat zien hoe doelen worden uitgewerkt tot iets dat je kunt controleren.

**Bedoeld voor.** business owner, enterprise-architect, product owner.

**Wat deze plaat laat zien.** De keten van een doel naar de resultaten, principes en eisen die het concreet maken. Een doel zonder iets eronder is een doel waarvan niemand heeft uitgewerkt hoe je er komt.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Drijfveer | Mainframe support ends | huidig | — |
| Drijfveer | Claims handling is too slow | huidig | — |
| Doel | Settle claims within three days | huidig | Head of claims |
| Doel | Run on supported technology | huidig | CIO |
| Resultaat | Median settlement time of three days | huidig | Head of claims |
| Resultaat | Zero unsupported components in production | huidig | CIO |
| Principe | Buy before build | huidig | Architecture board |
| Principe | Claimant data stays inside the EU | huidig | DPO |
| Eis | Automatic intake of digital claim forms | huidig | Head of claims |
| Eis | Audit trail for every assessment decision | huidig | DPO |
| Eis | Straight-through processing for simple claims | huidig | Head of claims |
| Randvoorwaarde | Delivery before December next year | huidig | Programme board |
| Randvoorwaarde | No increase in run cost | huidig | CFO |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Automatic intake of digital claim forms | realiseert | Settle claims within three days | — |
| Audit trail for every assessment decision | realiseert | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realiseert | Settle claims within three days | — |

## Eisrealisatie

**Doel.** Laat zien welk deel van de architectuur aan welke eis voldoet.

**Bedoeld voor.** solution-architect, product owner, deliverymanager.

**Wat deze plaat laat zien.** Elke eis naast het systeem, proces of platform dat eraan voldoet. Dit is de snelste manier om eisen te vinden waar niets in het ontwerp antwoord op geeft.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Doel | Settle claims within three days | huidig | Head of claims |
| Doel | Run on supported technology | huidig | CIO |
| Principe | Buy before build | huidig | Architecture board |
| Principe | Claimant data stays inside the EU | huidig | DPO |
| Eis | Automatic intake of digital claim forms | huidig | Head of claims |
| Eis | Audit trail for every assessment decision | huidig | DPO |
| Eis | Straight-through processing for simple claims | huidig | Head of claims |
| Randvoorwaarde | Delivery before December next year | huidig | Programme board |
| Randvoorwaarde | No increase in run cost | huidig | CFO |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Node | EU container platform | nieuw | Platform team |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Automatic intake of digital claim forms | realiseert | Settle claims within three days | — |
| Audit trail for every assessment decision | realiseert | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realiseert | Settle claims within three days | — |
| Claims platform | realiseert | Automatic intake of digital claim forms | — |
| Claims platform | realiseert | Run on supported technology | — |
| EU container platform | realiseert | Claimant data stays inside the EU | — |

## Motivatie

**Doel.** Laat de hele redenering achter het project in één plaat zien.

**Bedoeld voor.** enterprise-architect, opdrachtgever.

**Wat deze plaat laat zien.** Belanghebbenden, drijfveren, analyses, doelen, resultaten, principes, eisen en randvoorwaarden bij elkaar. Gebruik deze plaat als iemand vraagt waarom het project überhaupt bestaat.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Belanghebbende | Head of claims | huidig | M. Vermeer |
| Belanghebbende | Chief information officer | huidig | — |
| Belanghebbende | Data protection officer | huidig | — |
| Drijfveer | Mainframe support ends | huidig | — |
| Drijfveer | Claims handling is too slow | huidig | — |
| Analyse | No in-house mainframe skills remain | huidig | — |
| Analyse | Manual re-keying causes most delay | huidig | — |
| Doel | Settle claims within three days | huidig | Head of claims |
| Doel | Run on supported technology | huidig | CIO |
| Resultaat | Median settlement time of three days | huidig | Head of claims |
| Resultaat | Zero unsupported components in production | huidig | CIO |
| Principe | Buy before build | huidig | Architecture board |
| Principe | Claimant data stays inside the EU | huidig | DPO |
| Eis | Automatic intake of digital claim forms | huidig | Head of claims |
| Eis | Audit trail for every assessment decision | huidig | DPO |
| Eis | Straight-through processing for simple claims | huidig | Head of claims |
| Randvoorwaarde | Delivery before December next year | huidig | Programme board |
| Randvoorwaarde | No increase in run cost | huidig | CFO |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Automatic intake of digital claim forms | realiseert | Settle claims within three days | — |
| Audit trail for every assessment decision | realiseert | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realiseert | Settle claims within three days | — |
| Head of claims | hangt samen met | Claims handling is too slow | — |
| Chief information officer | hangt samen met | Mainframe support ends | — |
| Data protection officer | hangt samen met | Claimant data stays inside the EU | — |
| No in-house mainframe skills remain | beïnvloedt | Mainframe support ends | — |
| Manual re-keying causes most delay | beïnvloedt | Claims handling is too slow | — |

## Capability-overzicht

**Doel.** Laat zien wat de organisatie moet kunnen.

**Bedoeld voor.** opdrachtgever, enterprise-architect.

**Wat deze plaat laat zien.** De vermogens die de organisatie nodig heeft, met de middelen erachter en de systemen en processen die ze laten werken. Bewust zonder technische details.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Capability | Claims assessment | huidig | Head of claims |
| Capability | Payment execution | huidig | Finance |
| Capability | Fraud screening | huidig | Risk |
| Resource | Claims assessor team | huidig | Head of claims |
| Waardestroom | Report a claim | huidig | Head of claims |
| Waardestroom | Assess the claim | huidig | Head of claims |
| Waardestroom | Settle the claim | huidig | Finance |
| Handelwijze | Buy a claims package | huidig | — |
| Handelwijze | Extend case management | huidig | — |
| Bedrijfsproces | Assess claim | gewijzigd | Claims department |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Applicatiecomponent | Payment hub | huidig | Finance IT |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims platform | bedient | Assess claim | — |
| Claims platform | bedient | Payment hub | — |
| Claims platform | realiseert | Claims assessment | — |
| Payment hub | realiseert | Payment execution | — |
| Assess claim | realiseert | Claims assessment | — |
| Claims assessor team | is toegewezen aan | Claims assessment | — |

## Waardestroom

**Doel.** Laat de stappen zien waarmee waarde wordt geleverd, op volgorde.

**Bedoeld voor.** business owner, product owner.

**Wat deze plaat laat zien.** Het pad van het eerste contact met een klant tot de waarde die die klant krijgt, van links naar rechts getekend. De gaten tussen de stappen zijn meestal waar de overdrachtsproblemen zitten.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Capability | Claims assessment | huidig | Head of claims |
| Capability | Payment execution | huidig | Finance |
| Capability | Fraud screening | huidig | Risk |
| Resource | Claims assessor team | huidig | Head of claims |
| Waardestroom | Report a claim | huidig | Head of claims |
| Waardestroom | Assess the claim | huidig | Head of claims |
| Waardestroom | Settle the claim | huidig | Finance |
| Bedrijfsactor | Claims department | huidig | Head of claims |
| Bedrijfsactor | Finance department | huidig | CFO |
| Bedrijfsrol | Claims assessor | huidig | — |
| Bedrijfsrol | Payments officer | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims assessor team | is toegewezen aan | Claims assessment | — |
| Report a claim | activeert | Assess the claim | — |
| Assess the claim | activeert | Settle the claim | — |

## Samenwerking bedrijfsprocessen

**Doel.** Laat zien hoe bedrijfsprocessen werk aan elkaar overdragen.

**Bedoeld voor.** business owner, deliverymanager, solution-architect.

**Wat deze plaat laat zien.** De processen in de volgorde waarin ze lopen, met de mensen die ze uitvoeren en de informatie die ze raken. Gebruik deze plaat om de overdrachten te vinden waar werk blijft liggen.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Bedrijfsactor | Claims department | huidig | Head of claims |
| Bedrijfsactor | Finance department | huidig | CFO |
| Bedrijfsrol | Claims assessor | huidig | — |
| Bedrijfsrol | Payments officer | huidig | — |
| Bedrijfsproces | Register claim | gewijzigd | Claims department |
| Bedrijfsproces | Assess claim | gewijzigd | Claims department |
| Bedrijfsproces | Pay claim | huidig | Finance department |
| Bedrijfsdienst | Claims handling | huidig | Head of claims |
| Bedrijfsobject | Claim | huidig | Head of claims |
| Bedrijfsobject | Policy | huidig | Underwriting |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims department | is toegewezen aan | Register claim | — |
| Claims department | is toegewezen aan | Assess claim | — |
| Finance department | is toegewezen aan | Pay claim | — |
| Register claim | activeert | Assess claim | — |
| Assess claim | activeert | Pay claim | — |
| Claims handling | bedient | Register claim | — |

## Product

**Doel.** Laat zien wat de organisatie aanbiedt en wat er achter elk aanbod zit.

**Bedoeld voor.** business owner, product owner, leverancier.

**Wat deze plaat laat zien.** Elk product met de diensten die het bundelt en de processen en systemen die ze leveren. Handig wanneer een commerciële beslissing gevolgen heeft voor de architectuur.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Bedrijfsactor | Claims department | huidig | Head of claims |
| Bedrijfsactor | Finance department | huidig | CFO |
| Bedrijfsrol | Claims assessor | huidig | — |
| Bedrijfsrol | Payments officer | huidig | — |
| Bedrijfsproces | Register claim | gewijzigd | Claims department |
| Bedrijfsproces | Assess claim | gewijzigd | Claims department |
| Bedrijfsproces | Pay claim | huidig | Finance department |
| Bedrijfsdienst | Claims handling | huidig | Head of claims |
| Product | Home insurance | huidig | Product management |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims department | is toegewezen aan | Register claim | — |
| Claims department | is toegewezen aan | Assess claim | — |
| Finance department | is toegewezen aan | Pay claim | — |
| Claims handling | bedient | Register claim | — |
| Home insurance | bundelt | Claims handling | — |

## Applicatiestructuur

**Doel.** Laat zien waar de applicaties uit bestaan.

**Bedoeld voor.** applicatiearchitect, solution-architect.

**Wat deze plaat laat zien.** De applicatiecomponenten met hun interfaces, de diensten die ze leveren en de gegevens die ze bezitten. Deze plaat beantwoordt 'wat zit erin', niet 'wie gebruikt het'.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Applicatiecomponent | Mainframe claims engine | vervalt | IT operations |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Applicatiecomponent | Payment hub | huidig | Finance IT |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |
| Applicatie-interface | Claims REST API | nieuw | — |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims platform | bedient | Payment hub | — |
| Claims platform | benadert | Claim record | read/write |
| Payment hub | benadert | Payment instruction | write |

## Samenwerking applicaties

**Doel.** Laat zien welke applicaties van welke afhankelijk zijn.

**Bedoeld voor.** applicatiearchitect, infrastructuurengineer, security officer.

**Wat deze plaat laat zien.** De afhankelijkheden tussen applicaties en wat er tussen ze door gaat. Dit is de plaat die je vertelt wat er stukgaat als één systeem wordt uitgezet.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Applicatiecomponent | Mainframe claims engine | vervalt | IT operations |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Applicatiecomponent | Payment hub | huidig | Finance IT |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |
| Applicatie-interface | Claims REST API | nieuw | — |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims platform | bedient | Payment hub | — |
| Claims platform | benadert | Claim record | read/write |
| Payment hub | benadert | Payment instruction | write |

## Applicatiegebruik

**Doel.** Laat zien hoe applicaties bedrijfsprocessen ondersteunen.

**Bedoeld voor.** business owner, applicatiearchitect, product owner.

**Wat deze plaat laat zien.** Elk bedrijfsproces met de applicaties en applicatiediensten die het ondersteunen, en de gegevens die erbij horen. Dit is de plaat waarin een lezer uit de business zichzelf het snelst herkent.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Bedrijfsactor | Claims department | huidig | Head of claims |
| Bedrijfsactor | Finance department | huidig | CFO |
| Bedrijfsrol | Claims assessor | huidig | — |
| Bedrijfsrol | Payments officer | huidig | — |
| Bedrijfsproces | Register claim | gewijzigd | Claims department |
| Bedrijfsproces | Assess claim | gewijzigd | Claims department |
| Bedrijfsproces | Pay claim | huidig | Finance department |
| Bedrijfsdienst | Claims handling | huidig | Head of claims |
| Bedrijfsobject | Claim | huidig | Head of claims |
| Bedrijfsobject | Policy | huidig | Underwriting |
| Applicatiecomponent | Mainframe claims engine | vervalt | IT operations |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Applicatiecomponent | Payment hub | huidig | Finance IT |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |
| Applicatie-interface | Claims REST API | nieuw | — |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims department | is toegewezen aan | Register claim | — |
| Claims department | is toegewezen aan | Assess claim | — |
| Finance department | is toegewezen aan | Pay claim | — |
| Register claim | activeert | Assess claim | — |
| Assess claim | activeert | Pay claim | — |
| Claims handling | bedient | Register claim | — |
| Claims platform | bedient | Register claim | — |
| Claims platform | bedient | Assess claim | — |
| Payment hub | bedient | Pay claim | — |
| Mainframe claims engine | bedient | Assess claim | — |
| Claims platform | bedient | Payment hub | — |
| Claims platform | benadert | Claim record | read/write |
| Payment hub | benadert | Payment instruction | write |
| Claim record | realiseert | Claim | — |
| Payment instruction | realiseert | Claim | — |

## Technologie

**Doel.** Laat de platformen, software en netwerken eronder zien.

**Bedoeld voor.** infrastructuurengineer, security officer, solution-architect.

**Wat deze plaat laat zien.** Nodes, systeemsoftware, apparaten, netwerken en de technologiediensten die ze leveren. Hier landen de vragen over ondersteuning, capaciteit en blootstelling van het netwerk.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Node | EU container platform | nieuw | Platform team |
| Node | Mainframe | vervalt | IT operations |
| Systeemsoftware | PostgreSQL 16 | nieuw | Platform team |
| Technologiedienst | Managed database service | nieuw | Platform team |
| Artefact | Claims platform container image | nieuw | — |
| Netwerk | Internal service network | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| EU container platform | bestaat uit | PostgreSQL 16 | — |

## Deployment

**Doel.** Laat zien wat waar draait.

**Bedoeld voor.** infrastructuurengineer, applicatiearchitect.

**Wat deze plaat laat zien.** Elke applicatiecomponent met de node waarop hij draait en de artefacten die daadwerkelijk zijn uitgerold. De plaat die je nodig hebt vóór een migratie, een capaciteitsgesprek of een incidentevaluatie.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Applicatiecomponent | Mainframe claims engine | vervalt | IT operations |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Applicatiecomponent | Payment hub | huidig | Finance IT |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |
| Node | EU container platform | nieuw | Platform team |
| Node | Mainframe | vervalt | IT operations |
| Systeemsoftware | PostgreSQL 16 | nieuw | Platform team |
| Technologiedienst | Managed database service | nieuw | Platform team |
| Artefact | Claims platform container image | nieuw | — |
| Netwerk | Internal service network | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims platform | bedient | Payment hub | — |
| Claims platform | benadert | Claim record | read/write |
| Payment hub | benadert | Payment instruction | write |
| EU container platform | is toegewezen aan | Claims platform | — |
| Mainframe | is toegewezen aan | Mainframe claims engine | — |
| EU container platform | bestaat uit | PostgreSQL 16 | — |
| Managed database service | bedient | Claims platform | — |

## Informatiestructuur

**Doel.** Laat zien met welke informatie de organisatie werkt en hoe die is vastgelegd.

**Bedoeld voor.** functionaris gegevensbescherming, applicatiearchitect, business owner.

**Wat deze plaat laat zien.** Bedrijfsobjecten met de data-objecten en artefacten die ze vastleggen. Gebruik deze plaat om te controleren of alle bedrijfsinformatie ergens woont en of niets twee keer onder een andere naam wordt bewaard.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Bedrijfsobject | Claim | huidig | Head of claims |
| Bedrijfsobject | Policy | huidig | Underwriting |
| Product | Home insurance | huidig | Product management |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |
| Artefact | Claims platform container image | nieuw | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claim record | realiseert | Claim | — |
| Payment instruction | realiseert | Claim | — |

## Gelaagd overzicht (overzicht)

**Doel.** Laat het hele model in één plaat zien, laag voor laag.

**Bedoeld voor.** enterprise-architect, opdrachtgever, solution-architect.

**Wat deze plaat laat zien.** Alles wat is vastgelegd, gestapeld van motivatie bovenaan tot technologie en het implementatieplan onderaan. De overzichtsplaat; het detail staat op de andere platen.

> Dit gezichtspunt bevat 62 elementen, meer dan de 25 die op één leesbare plaat passen. Deze plaat toont de 25 best verbonden ervan. De volledige set staat verdeeld over 3 detailplaten, gegroepeerd op realization-relaties.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Belanghebbende | Head of claims | huidig | M. Vermeer |
| Belanghebbende | Chief information officer | huidig | — |
| Drijfveer | Mainframe support ends | huidig | — |
| Drijfveer | Claims handling is too slow | huidig | — |
| Doel | Settle claims within three days | huidig | Head of claims |
| Principe | Claimant data stays inside the EU | huidig | DPO |
| Eis | Automatic intake of digital claim forms | huidig | Head of claims |
| Capability | Claims assessment | huidig | Head of claims |
| Waardestroom | Assess the claim | huidig | Head of claims |
| Bedrijfsactor | Claims department | huidig | Head of claims |
| Bedrijfsproces | Register claim | gewijzigd | Claims department |
| Bedrijfsproces | Assess claim | gewijzigd | Claims department |
| Bedrijfsproces | Pay claim | huidig | Finance department |
| Bedrijfsdienst | Claims handling | huidig | Head of claims |
| Bedrijfsobject | Claim | huidig | Head of claims |
| Applicatiecomponent | Mainframe claims engine | vervalt | IT operations |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Applicatiecomponent | Payment hub | huidig | Finance IT |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |
| Node | EU container platform | nieuw | Platform team |
| Op te leveren product | Claims platform in production | huidig | Claims IT |
| Op te leveren product | Migrated claims history | huidig | Data team |
| Plateau | Parallel running | huidig | — |
| Plateau | Target | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims department | is toegewezen aan | Register claim | — |
| Claims department | is toegewezen aan | Assess claim | — |
| Register claim | activeert | Assess claim | — |
| Assess claim | activeert | Pay claim | — |
| Claims handling | bedient | Register claim | — |
| Claims platform | bedient | Register claim | — |
| Claims platform | bedient | Assess claim | — |
| Payment hub | bedient | Pay claim | — |
| Mainframe claims engine | bedient | Assess claim | — |
| Claims platform | bedient | Payment hub | — |
| Claims platform | benadert | Claim record | read/write |
| Payment hub | benadert | Payment instruction | write |
| EU container platform | is toegewezen aan | Claims platform | — |
| Claims platform | realiseert | Claims assessment | — |
| Assess claim | realiseert | Claims assessment | — |
| Automatic intake of digital claim forms | realiseert | Settle claims within three days | — |
| Head of claims | hangt samen met | Claims handling is too slow | — |
| Chief information officer | hangt samen met | Mainframe support ends | — |
| Claims platform | realiseert | Automatic intake of digital claim forms | — |
| EU container platform | realiseert | Claimant data stays inside the EU | — |
| Claims platform in production | realiseert | Parallel running | — |
| Migrated claims history | realiseert | Target | — |
| Parallel running | activeert | Target | — |
| Claim record | realiseert | Claim | — |
| Payment instruction | realiseert | Claim | — |

## Gelaagd overzicht (detail 1 van 3)

**Doel.** Laat het hele model in één plaat zien, laag voor laag.

**Bedoeld voor.** enterprise-architect, opdrachtgever, solution-architect.

**Wat deze plaat laat zien.** Alles wat is vastgelegd, gestapeld van motivatie bovenaan tot technologie en het implementatieplan onderaan. De overzichtsplaat; het detail staat op de andere platen.

> Detailplaat 1 van 3 voor dit gezichtspunt, gegroepeerd op realization-relaties. Zie de overzichtsplaat voor het geheel.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Belanghebbende | Head of claims | huidig | M. Vermeer |
| Belanghebbende | Chief information officer | huidig | — |
| Belanghebbende | Data protection officer | huidig | — |
| Drijfveer | Mainframe support ends | huidig | — |
| Drijfveer | Claims handling is too slow | huidig | — |
| Analyse | No in-house mainframe skills remain | huidig | — |
| Analyse | Manual re-keying causes most delay | huidig | — |
| Doel | Settle claims within three days | huidig | Head of claims |
| Doel | Run on supported technology | huidig | CIO |
| Eis | Automatic intake of digital claim forms | huidig | Head of claims |
| Eis | Straight-through processing for simple claims | huidig | Head of claims |
| Capability | Claims assessment | huidig | Head of claims |
| Bedrijfsproces | Assess claim | gewijzigd | Claims department |
| Applicatiecomponent | Claims platform | nieuw | Claims IT |
| Resultaat | Median settlement time of three days | huidig | Head of claims |
| Resultaat | Zero unsupported components in production | huidig | CIO |
| Principe | Buy before build | huidig | Architecture board |
| Principe | Claimant data stays inside the EU | huidig | DPO |
| Eis | Audit trail for every assessment decision | huidig | DPO |
| Node | EU container platform | nieuw | Platform team |
| Randvoorwaarde | Delivery before December next year | huidig | Programme board |
| Randvoorwaarde | No increase in run cost | huidig | CFO |
| Capability | Payment execution | huidig | Finance |
| Applicatiecomponent | Payment hub | huidig | Finance IT |
| Capability | Fraud screening | huidig | Risk |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims platform | bedient | Assess claim | — |
| Claims platform | bedient | Payment hub | — |
| EU container platform | is toegewezen aan | Claims platform | — |
| Claims platform | realiseert | Claims assessment | — |
| Payment hub | realiseert | Payment execution | — |
| Assess claim | realiseert | Claims assessment | — |
| Automatic intake of digital claim forms | realiseert | Settle claims within three days | — |
| Audit trail for every assessment decision | realiseert | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realiseert | Settle claims within three days | — |
| Head of claims | hangt samen met | Claims handling is too slow | — |
| Chief information officer | hangt samen met | Mainframe support ends | — |
| Data protection officer | hangt samen met | Claimant data stays inside the EU | — |
| No in-house mainframe skills remain | beïnvloedt | Mainframe support ends | — |
| Manual re-keying causes most delay | beïnvloedt | Claims handling is too slow | — |
| Claims platform | realiseert | Automatic intake of digital claim forms | — |
| Claims platform | realiseert | Run on supported technology | — |
| EU container platform | realiseert | Claimant data stays inside the EU | — |

## Gelaagd overzicht (detail 2 van 3)

**Doel.** Laat het hele model in één plaat zien, laag voor laag.

**Bedoeld voor.** enterprise-architect, opdrachtgever, solution-architect.

**Wat deze plaat laat zien.** Alles wat is vastgelegd, gestapeld van motivatie bovenaan tot technologie en het implementatieplan onderaan. De overzichtsplaat; het detail staat op de andere platen.

> Detailplaat 2 van 3 voor dit gezichtspunt, gegroepeerd op realization-relaties. Zie de overzichtsplaat voor het geheel.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Resource | Claims assessor team | huidig | Head of claims |
| Waardestroom | Report a claim | huidig | Head of claims |
| Waardestroom | Assess the claim | huidig | Head of claims |
| Waardestroom | Settle the claim | huidig | Finance |
| Handelwijze | Buy a claims package | huidig | — |
| Handelwijze | Extend case management | huidig | — |
| Bedrijfsactor | Claims department | huidig | Head of claims |
| Bedrijfsactor | Finance department | huidig | CFO |
| Bedrijfsrol | Claims assessor | huidig | — |
| Bedrijfsrol | Payments officer | huidig | — |
| Bedrijfsproces | Register claim | gewijzigd | Claims department |
| Bedrijfsproces | Pay claim | huidig | Finance department |
| Bedrijfsdienst | Claims handling | huidig | Head of claims |
| Bedrijfsobject | Claim | huidig | Head of claims |
| Data-object | Claim record | nieuw | Claims IT |
| Data-object | Payment instruction | huidig | Finance IT |
| Bedrijfsobject | Policy | huidig | Underwriting |
| Product | Home insurance | huidig | Product management |
| Applicatiecomponent | Mainframe claims engine | vervalt | IT operations |
| Applicatiedienst | Claim registration service | nieuw | Claims IT |
| Applicatiedienst | Assessment support service | nieuw | Claims IT |
| Applicatiedienst | Payment execution service | huidig | Finance IT |
| Applicatie-interface | Claims REST API | nieuw | — |
| Node | Mainframe | vervalt | IT operations |
| Systeemsoftware | PostgreSQL 16 | nieuw | Platform team |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Claims department | is toegewezen aan | Register claim | — |
| Finance department | is toegewezen aan | Pay claim | — |
| Claims handling | bedient | Register claim | — |
| Home insurance | bundelt | Claims handling | — |
| Mainframe | is toegewezen aan | Mainframe claims engine | — |
| Report a claim | activeert | Assess the claim | — |
| Assess the claim | activeert | Settle the claim | — |
| Claim record | realiseert | Claim | — |
| Payment instruction | realiseert | Claim | — |

## Gelaagd overzicht (detail 3 van 3)

**Doel.** Laat het hele model in één plaat zien, laag voor laag.

**Bedoeld voor.** enterprise-architect, opdrachtgever, solution-architect.

**Wat deze plaat laat zien.** Alles wat is vastgelegd, gestapeld van motivatie bovenaan tot technologie en het implementatieplan onderaan. De overzichtsplaat; het detail staat op de andere platen.

> Detailplaat 3 van 3 voor dit gezichtspunt, gegroepeerd op realization-relaties. Zie de overzichtsplaat voor het geheel.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Technologiedienst | Managed database service | nieuw | Platform team |
| Artefact | Claims platform container image | nieuw | — |
| Netwerk | Internal service network | huidig | — |
| Werkpakket | Build the claims platform | huidig | Claims IT |
| Op te leveren product | Claims platform in production | huidig | Claims IT |
| Plateau | Parallel running | huidig | — |
| Werkpakket | Migrate claims data | huidig | Data team |
| Op te leveren product | Migrated claims history | huidig | Data team |
| Plateau | Target | huidig | — |
| Werkpakket | Decommission the mainframe | huidig | IT operations |
| Plateau | Today | huidig | — |
| Hiaat | No automated intake today | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Build the claims platform | realiseert | Claims platform in production | — |
| Migrate claims data | realiseert | Migrated claims history | — |
| Claims platform in production | realiseert | Parallel running | — |
| Migrated claims history | realiseert | Target | — |
| Today | activeert | Parallel running | — |
| Parallel running | activeert | Target | — |

## Implementatie en migratie

**Doel.** Laat het werk zien, wat het oplevert en waar het uitkomt.

**Bedoeld voor.** deliverymanager, opdrachtgever, product owner.

**Wat deze plaat laat zien.** Werkpakketten met hun op te leveren producten en de plateaus die daarmee worden bereikt. De plaat die een stuurgroep kan gebruiken zonder architectuurbriefing.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Werkpakket | Build the claims platform | huidig | Claims IT |
| Werkpakket | Migrate claims data | huidig | Data team |
| Werkpakket | Decommission the mainframe | huidig | IT operations |
| Op te leveren product | Claims platform in production | huidig | Claims IT |
| Op te leveren product | Migrated claims history | huidig | Data team |
| Plateau | Today | huidig | — |
| Plateau | Parallel running | huidig | — |
| Plateau | Target | huidig | — |
| Hiaat | No automated intake today | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Build the claims platform | realiseert | Claims platform in production | — |
| Migrate claims data | realiseert | Migrated claims history | — |
| Claims platform in production | realiseert | Parallel running | — |
| Migrated claims history | realiseert | Target | — |
| Today | activeert | Parallel running | — |
| Parallel running | activeert | Target | — |

## Migratie

**Doel.** Laat de stabiele tussentoestanden zien, op volgorde.

**Bedoeld voor.** deliverymanager, enterprise-architect.

**Wat deze plaat laat zien.** Vandaag, de tussentoestanden en de doeltoestand, van links naar rechts getekend, met de hiaten die elke stap dicht. Gebruik deze plaat om over volgorde te praten zonder over ontwerp te praten.

### Elementen op deze plaat

| Type | Naam | Status | Eigenaar |
|---|---|---|---|
| Plateau | Today | huidig | — |
| Plateau | Parallel running | huidig | — |
| Plateau | Target | huidig | — |
| Hiaat | No automated intake today | huidig | — |

### Relaties op deze plaat

| Van | Relatie | Naar | Opmerking |
|---|---|---|---|
| Today | activeert | Parallel running | — |
| Parallel running | activeert | Target | — |

## Niet-gegenereerde gezichtspunten

Elk gezichtspunt in het register had genoeg invoer om te worden gegenereerd.

## Aannameregister

| Aanname | Wie kan het bevestigen | Hoe en wanneer |
|---|---|---|
| Mainframe support genuinely ends in December next year | Vendor account manager | Confirm in writing at the next quarterly review. |
| Claims volume stays within 10 percent of today | Head of claims | Check against the annual plan before the design is frozen. |

## Openstaande vragen

Deze vragen zijn gesteld maar niet beantwoord. Elk antwoord voegt detail toe of maakt een gezichtspunt mogelijk.

**Applicaties**

- Werken sommige van die systemen alleen als geheel? Benoem die set. *(Met een samenwerking laat je een groep systemen als één geheel zien zonder te doen alsof het één applicatie is.)*
**Technologie**

- Is er fysieke hardware die er hier toe doet? *(Apparaten worden getekend als onderdeel van de node waar ze bij horen. In ArchiMate 3.2 is een device geen soort node meer, dus die relatie wordt expliciet gelegd.)*

---

*Gegenereerd door de ArchiMate Gezichtspunt-interviewer. Elk element en elke relatie hierboven is tijdens het interview door een mens ingevoerd of overgenomen. De keuze van gezichtspunten, de structuur van de platen en deze samenvatting zijn met vaste regels uit die antwoorden afgeleid, zonder tussenkomst van een taalmodel. Er is nergens een taalmodel gebruikt.*
