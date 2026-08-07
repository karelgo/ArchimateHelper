# Claims platform renewal

*ArchiMate viewpoint summary, generated 2026-03-14T09:30:00Z from session `0123456789abcdef0123456789abcdef` (schema 1.0).*

| | |
|---|---|
| **Purpose** | Replace the mainframe claims engine with a supported platform before vendor support ends. |
| **Decision this supports** | Whether to buy a claims package or extend the existing case management system. |
| **Audience** | executive sponsor, business owner, solution architect, security officer |
| **In scope** | Claims intake, assessment and payment for private lines. |
| **Out of scope** | Commercial lines, fraud investigation tooling, the customer portal. |
| **Time horizon** | next (6-18 months) |
| **Parts of the architecture described** | Motivation, Strategy, Business, Application, Technology and Physical, Implementation and Migration |

## What was captured

| Layer | Elements | Types |
|---|---:|---|
| Motivation | 18 | Assessment (2), Constraint (2), Driver (2), Goal (2), Outcome (2), Principle (2), Requirement (3), Stakeholder (3) |
| Strategy | 9 | Capability (3), Course of Action (2), Resource (1), Value Stream (3) |
| Business | 11 | Business Actor (2), Business Object (2), Business Process (3), Business Role (2), Business Service (1), Product (1) |
| Application | 9 | Application Component (3), Application Interface (1), Application Service (3), Data Object (2) |
| Technology and Physical | 6 | Artifact (1), Communication Network (1), Node (2), System Software (1), Technology Service (1) |
| Implementation and Migration | 9 | Deliverable (2), Gap (1), Plateau (3), Work Package (3) |
| **Total** | **62** | 43 relationships |

## Viewpoints that were generated

| Page | Viewpoint | Elements | Relationships |
|---|---|---:|---:|
| Stakeholder | Stakeholder | 11 | 4 |
| Goal Realization | Goal Realization | 13 | 3 |
| Requirements Realization | Requirements Realization | 11 | 6 |
| Motivation | Motivation | 18 | 8 |
| Capability Map | Capability Map | 12 | 6 |
| Value Stream | Value Stream | 11 | 3 |
| Business Process Cooperation | Business Process Cooperation | 13 | 6 |
| Product | Product | 12 | 5 |
| Application Structure | Application Structure | 9 | 3 |
| Application Cooperation | Application Cooperation | 9 | 3 |
| Application Usage | Application Usage | 19 | 15 |
| Technology | Technology | 6 | 1 |
| Deployment | Deployment | 14 | 7 |
| Information Structure | Information Structure | 6 | 2 |
| Layered (summary) | Layered | 25 | 25 |
| Layered (detail 1 of 3) | Layered | 25 | 17 |
| Layered (detail 2 of 3) | Layered | 25 | 9 |
| Layered (detail 3 of 3) | Layered | 12 | 6 |
| Implementation and Migration | Implementation and Migration | 9 | 6 |
| Migration | Migration | 4 | 2 |

Each page below is one tab in the accompanying `.drawio` file, in the same order.

## Stakeholder

**Purpose.** Shows who cares about this project and what is pushing them.

**Intended for.** executive sponsor, business owner, enterprise architect.

**What this view shows.** Every person or group with a stake in the outcome, and the pressures and goals each of them is attached to. Read it to check that nobody important is missing and that every stated driver has somebody behind it.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Stakeholder | Head of claims | as-is | M. Vermeer |
| Stakeholder | Chief information officer | as-is | — |
| Stakeholder | Data protection officer | as-is | — |
| Driver | Mainframe support ends | as-is | — |
| Driver | Claims handling is too slow | as-is | — |
| Assessment | No in-house mainframe skills remain | as-is | — |
| Assessment | Manual re-keying causes most delay | as-is | — |
| Goal | Settle claims within three days | as-is | Head of claims |
| Goal | Run on supported technology | as-is | CIO |
| Outcome | Median settlement time of three days | as-is | Head of claims |
| Outcome | Zero unsupported components in production | as-is | CIO |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Head of claims | is associated with | Claims handling is too slow | — |
| Chief information officer | is associated with | Mainframe support ends | — |
| No in-house mainframe skills remain | influences | Mainframe support ends | — |
| Manual re-keying causes most delay | influences | Claims handling is too slow | — |

## Goal Realization

**Purpose.** Shows how goals are broken down into things you can actually check.

**Intended for.** business owner, enterprise architect, product owner.

**What this view shows.** The chain from a goal down to the outcomes, principles and requirements that make it real. A goal with nothing under it is a goal nobody has worked out how to reach.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Driver | Mainframe support ends | as-is | — |
| Driver | Claims handling is too slow | as-is | — |
| Goal | Settle claims within three days | as-is | Head of claims |
| Goal | Run on supported technology | as-is | CIO |
| Outcome | Median settlement time of three days | as-is | Head of claims |
| Outcome | Zero unsupported components in production | as-is | CIO |
| Principle | Buy before build | as-is | Architecture board |
| Principle | Claimant data stays inside the EU | as-is | DPO |
| Requirement | Automatic intake of digital claim forms | as-is | Head of claims |
| Requirement | Audit trail for every assessment decision | as-is | DPO |
| Requirement | Straight-through processing for simple claims | as-is | Head of claims |
| Constraint | Delivery before December next year | as-is | Programme board |
| Constraint | No increase in run cost | as-is | CFO |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Automatic intake of digital claim forms | realizes | Settle claims within three days | — |
| Audit trail for every assessment decision | realizes | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realizes | Settle claims within three days | — |

## Requirements Realization

**Purpose.** Shows which part of the architecture satisfies each requirement.

**Intended for.** solution architect, product owner, delivery manager.

**What this view shows.** Each requirement next to the system, process or platform that satisfies it. This is the fastest way to find requirements that nothing in the design actually answers.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Goal | Settle claims within three days | as-is | Head of claims |
| Goal | Run on supported technology | as-is | CIO |
| Principle | Buy before build | as-is | Architecture board |
| Principle | Claimant data stays inside the EU | as-is | DPO |
| Requirement | Automatic intake of digital claim forms | as-is | Head of claims |
| Requirement | Audit trail for every assessment decision | as-is | DPO |
| Requirement | Straight-through processing for simple claims | as-is | Head of claims |
| Constraint | Delivery before December next year | as-is | Programme board |
| Constraint | No increase in run cost | as-is | CFO |
| Application Component | Claims platform | new | Claims IT |
| Node | EU container platform | new | Platform team |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Automatic intake of digital claim forms | realizes | Settle claims within three days | — |
| Audit trail for every assessment decision | realizes | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realizes | Settle claims within three days | — |
| Claims platform | realizes | Automatic intake of digital claim forms | — |
| Claims platform | realizes | Run on supported technology | — |
| EU container platform | realizes | Claimant data stays inside the EU | — |

## Motivation

**Purpose.** Shows the whole reasoning behind the project in one picture.

**Intended for.** enterprise architect, executive sponsor.

**What this view shows.** Stakeholders, drivers, assessments, goals, outcomes, principles, requirements and constraints together. Use it when somebody asks why the project exists at all.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Stakeholder | Head of claims | as-is | M. Vermeer |
| Stakeholder | Chief information officer | as-is | — |
| Stakeholder | Data protection officer | as-is | — |
| Driver | Mainframe support ends | as-is | — |
| Driver | Claims handling is too slow | as-is | — |
| Assessment | No in-house mainframe skills remain | as-is | — |
| Assessment | Manual re-keying causes most delay | as-is | — |
| Goal | Settle claims within three days | as-is | Head of claims |
| Goal | Run on supported technology | as-is | CIO |
| Outcome | Median settlement time of three days | as-is | Head of claims |
| Outcome | Zero unsupported components in production | as-is | CIO |
| Principle | Buy before build | as-is | Architecture board |
| Principle | Claimant data stays inside the EU | as-is | DPO |
| Requirement | Automatic intake of digital claim forms | as-is | Head of claims |
| Requirement | Audit trail for every assessment decision | as-is | DPO |
| Requirement | Straight-through processing for simple claims | as-is | Head of claims |
| Constraint | Delivery before December next year | as-is | Programme board |
| Constraint | No increase in run cost | as-is | CFO |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Automatic intake of digital claim forms | realizes | Settle claims within three days | — |
| Audit trail for every assessment decision | realizes | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realizes | Settle claims within three days | — |
| Head of claims | is associated with | Claims handling is too slow | — |
| Chief information officer | is associated with | Mainframe support ends | — |
| Data protection officer | is associated with | Claimant data stays inside the EU | — |
| No in-house mainframe skills remain | influences | Mainframe support ends | — |
| Manual re-keying causes most delay | influences | Claims handling is too slow | — |

## Capability Map

**Purpose.** Shows what the organisation must be able to do.

**Intended for.** executive sponsor, enterprise architect.

**What this view shows.** The abilities the organisation needs, with the resources behind them and the systems and processes that make them work. Deliberately free of technology detail.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Capability | Claims assessment | as-is | Head of claims |
| Capability | Payment execution | as-is | Finance |
| Capability | Fraud screening | as-is | Risk |
| Resource | Claims assessor team | as-is | Head of claims |
| Value Stream | Report a claim | as-is | Head of claims |
| Value Stream | Assess the claim | as-is | Head of claims |
| Value Stream | Settle the claim | as-is | Finance |
| Course of Action | Buy a claims package | as-is | — |
| Course of Action | Extend case management | as-is | — |
| Business Process | Assess claim | changed | Claims department |
| Application Component | Claims platform | new | Claims IT |
| Application Component | Payment hub | as-is | Finance IT |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims platform | serves | Assess claim | — |
| Claims platform | serves | Payment hub | — |
| Claims platform | realizes | Claims assessment | — |
| Payment hub | realizes | Payment execution | — |
| Assess claim | realizes | Claims assessment | — |
| Claims assessor team | is assigned to | Claims assessment | — |

## Value Stream

**Purpose.** Shows the stages of delivering value, in order.

**Intended for.** business owner, product owner.

**What this view shows.** The path from a customer's first contact to the value they receive, drawn left to right. Gaps between stages are usually where the handover problems live.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Capability | Claims assessment | as-is | Head of claims |
| Capability | Payment execution | as-is | Finance |
| Capability | Fraud screening | as-is | Risk |
| Resource | Claims assessor team | as-is | Head of claims |
| Value Stream | Report a claim | as-is | Head of claims |
| Value Stream | Assess the claim | as-is | Head of claims |
| Value Stream | Settle the claim | as-is | Finance |
| Business Actor | Claims department | as-is | Head of claims |
| Business Actor | Finance department | as-is | CFO |
| Business Role | Claims assessor | as-is | — |
| Business Role | Payments officer | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims assessor team | is assigned to | Claims assessment | — |
| Report a claim | triggers | Assess the claim | — |
| Assess the claim | triggers | Settle the claim | — |

## Business Process Cooperation

**Purpose.** Shows how business processes hand work to each other.

**Intended for.** business owner, delivery manager, solution architect.

**What this view shows.** The processes in the order they run, with the people who carry them out and the information they touch. Read it to find the handovers where work waits.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Business Actor | Claims department | as-is | Head of claims |
| Business Actor | Finance department | as-is | CFO |
| Business Role | Claims assessor | as-is | — |
| Business Role | Payments officer | as-is | — |
| Business Process | Register claim | changed | Claims department |
| Business Process | Assess claim | changed | Claims department |
| Business Process | Pay claim | as-is | Finance department |
| Business Service | Claims handling | as-is | Head of claims |
| Business Object | Claim | as-is | Head of claims |
| Business Object | Policy | as-is | Underwriting |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims department | is assigned to | Register claim | — |
| Claims department | is assigned to | Assess claim | — |
| Finance department | is assigned to | Pay claim | — |
| Register claim | triggers | Assess claim | — |
| Assess claim | triggers | Pay claim | — |
| Claims handling | serves | Register claim | — |

## Product

**Purpose.** Shows what the organisation offers and what sits behind each offer.

**Intended for.** business owner, product owner, supplier.

**What this view shows.** Each product with the services it bundles and the processes and systems that deliver them. Useful when a commercial decision has architectural consequences.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Business Actor | Claims department | as-is | Head of claims |
| Business Actor | Finance department | as-is | CFO |
| Business Role | Claims assessor | as-is | — |
| Business Role | Payments officer | as-is | — |
| Business Process | Register claim | changed | Claims department |
| Business Process | Assess claim | changed | Claims department |
| Business Process | Pay claim | as-is | Finance department |
| Business Service | Claims handling | as-is | Head of claims |
| Product | Home insurance | as-is | Product management |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims department | is assigned to | Register claim | — |
| Claims department | is assigned to | Assess claim | — |
| Finance department | is assigned to | Pay claim | — |
| Claims handling | serves | Register claim | — |
| Home insurance | aggregates | Claims handling | — |

## Application Structure

**Purpose.** Shows what the applications are made of.

**Intended for.** application architect, solution architect.

**What this view shows.** The application components with their interfaces, the services they offer and the data they own. It answers 'what is in there', not 'who uses it'.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Application Component | Mainframe claims engine | removed | IT operations |
| Application Component | Claims platform | new | Claims IT |
| Application Component | Payment hub | as-is | Finance IT |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |
| Application Interface | Claims REST API | new | — |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims platform | serves | Payment hub | — |
| Claims platform | accesses | Claim record | read/write |
| Payment hub | accesses | Payment instruction | write |

## Application Cooperation

**Purpose.** Shows which applications depend on which.

**Intended for.** application architect, infrastructure engineer, security officer.

**What this view shows.** The dependencies between applications, and what flows across them. This is the page that tells you what breaks when one system is switched off.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Application Component | Mainframe claims engine | removed | IT operations |
| Application Component | Claims platform | new | Claims IT |
| Application Component | Payment hub | as-is | Finance IT |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |
| Application Interface | Claims REST API | new | — |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims platform | serves | Payment hub | — |
| Claims platform | accesses | Claim record | read/write |
| Payment hub | accesses | Payment instruction | write |

## Application Usage

**Purpose.** Shows how applications support business processes.

**Intended for.** business owner, application architect, product owner.

**What this view shows.** Each business process with the applications and application services that support it, and the data involved. The page a business reader is most likely to recognise themselves in.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Business Actor | Claims department | as-is | Head of claims |
| Business Actor | Finance department | as-is | CFO |
| Business Role | Claims assessor | as-is | — |
| Business Role | Payments officer | as-is | — |
| Business Process | Register claim | changed | Claims department |
| Business Process | Assess claim | changed | Claims department |
| Business Process | Pay claim | as-is | Finance department |
| Business Service | Claims handling | as-is | Head of claims |
| Business Object | Claim | as-is | Head of claims |
| Business Object | Policy | as-is | Underwriting |
| Application Component | Mainframe claims engine | removed | IT operations |
| Application Component | Claims platform | new | Claims IT |
| Application Component | Payment hub | as-is | Finance IT |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |
| Application Interface | Claims REST API | new | — |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims department | is assigned to | Register claim | — |
| Claims department | is assigned to | Assess claim | — |
| Finance department | is assigned to | Pay claim | — |
| Register claim | triggers | Assess claim | — |
| Assess claim | triggers | Pay claim | — |
| Claims handling | serves | Register claim | — |
| Claims platform | serves | Register claim | — |
| Claims platform | serves | Assess claim | — |
| Payment hub | serves | Pay claim | — |
| Mainframe claims engine | serves | Assess claim | — |
| Claims platform | serves | Payment hub | — |
| Claims platform | accesses | Claim record | read/write |
| Payment hub | accesses | Payment instruction | write |
| Claim record | realizes | Claim | — |
| Payment instruction | realizes | Claim | — |

## Technology

**Purpose.** Shows the platforms, software and networks underneath everything.

**Intended for.** infrastructure engineer, security officer, solution architect.

**What this view shows.** Nodes, system software, devices, networks and the technology services they provide. Where questions about support, capacity and network exposure land.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Node | EU container platform | new | Platform team |
| Node | Mainframe | removed | IT operations |
| System Software | PostgreSQL 16 | new | Platform team |
| Technology Service | Managed database service | new | Platform team |
| Artifact | Claims platform container image | new | — |
| Communication Network | Internal service network | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| EU container platform | is composed of | PostgreSQL 16 | — |

## Deployment

**Purpose.** Shows what runs where.

**Intended for.** infrastructure engineer, application architect.

**What this view shows.** Each application component with the node that runs it and the artifacts that are actually deployed. The page you need before a migration, a capacity discussion or an incident review.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Application Component | Mainframe claims engine | removed | IT operations |
| Application Component | Claims platform | new | Claims IT |
| Application Component | Payment hub | as-is | Finance IT |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |
| Node | EU container platform | new | Platform team |
| Node | Mainframe | removed | IT operations |
| System Software | PostgreSQL 16 | new | Platform team |
| Technology Service | Managed database service | new | Platform team |
| Artifact | Claims platform container image | new | — |
| Communication Network | Internal service network | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims platform | serves | Payment hub | — |
| Claims platform | accesses | Claim record | read/write |
| Payment hub | accesses | Payment instruction | write |
| EU container platform | is assigned to | Claims platform | — |
| Mainframe | is assigned to | Mainframe claims engine | — |
| EU container platform | is composed of | PostgreSQL 16 | — |
| Managed database service | serves | Claims platform | — |

## Information Structure

**Purpose.** Shows the information the organisation works with and how it is held.

**Intended for.** data protection officer, application architect, business owner.

**What this view shows.** Business objects with the data objects and artifacts that represent them. Read it to check that every piece of business information has somewhere to live, and that nothing is stored twice under different names.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Business Object | Claim | as-is | Head of claims |
| Business Object | Policy | as-is | Underwriting |
| Product | Home insurance | as-is | Product management |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |
| Artifact | Claims platform container image | new | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claim record | realizes | Claim | — |
| Payment instruction | realizes | Claim | — |

## Layered (summary)

**Purpose.** Shows the whole model in one picture, layer by layer.

**Intended for.** enterprise architect, executive sponsor, solution architect.

**What this view shows.** Everything captured, stacked from motivation at the top down to technology and the implementation plan. The overview page; the other pages are where the detail lives.

> This viewpoint holds 62 elements, more than the 25 that fit on one readable page. This page shows the 25 most connected of them. The full set is split across 3 detail pages grouped by realization relationships.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Stakeholder | Head of claims | as-is | M. Vermeer |
| Stakeholder | Chief information officer | as-is | — |
| Driver | Mainframe support ends | as-is | — |
| Driver | Claims handling is too slow | as-is | — |
| Goal | Settle claims within three days | as-is | Head of claims |
| Principle | Claimant data stays inside the EU | as-is | DPO |
| Requirement | Automatic intake of digital claim forms | as-is | Head of claims |
| Capability | Claims assessment | as-is | Head of claims |
| Value Stream | Assess the claim | as-is | Head of claims |
| Business Actor | Claims department | as-is | Head of claims |
| Business Process | Register claim | changed | Claims department |
| Business Process | Assess claim | changed | Claims department |
| Business Process | Pay claim | as-is | Finance department |
| Business Service | Claims handling | as-is | Head of claims |
| Business Object | Claim | as-is | Head of claims |
| Application Component | Mainframe claims engine | removed | IT operations |
| Application Component | Claims platform | new | Claims IT |
| Application Component | Payment hub | as-is | Finance IT |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |
| Node | EU container platform | new | Platform team |
| Deliverable | Claims platform in production | as-is | Claims IT |
| Deliverable | Migrated claims history | as-is | Data team |
| Plateau | Parallel running | as-is | — |
| Plateau | Target | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims department | is assigned to | Register claim | — |
| Claims department | is assigned to | Assess claim | — |
| Register claim | triggers | Assess claim | — |
| Assess claim | triggers | Pay claim | — |
| Claims handling | serves | Register claim | — |
| Claims platform | serves | Register claim | — |
| Claims platform | serves | Assess claim | — |
| Payment hub | serves | Pay claim | — |
| Mainframe claims engine | serves | Assess claim | — |
| Claims platform | serves | Payment hub | — |
| Claims platform | accesses | Claim record | read/write |
| Payment hub | accesses | Payment instruction | write |
| EU container platform | is assigned to | Claims platform | — |
| Claims platform | realizes | Claims assessment | — |
| Assess claim | realizes | Claims assessment | — |
| Automatic intake of digital claim forms | realizes | Settle claims within three days | — |
| Head of claims | is associated with | Claims handling is too slow | — |
| Chief information officer | is associated with | Mainframe support ends | — |
| Claims platform | realizes | Automatic intake of digital claim forms | — |
| EU container platform | realizes | Claimant data stays inside the EU | — |
| Claims platform in production | realizes | Parallel running | — |
| Migrated claims history | realizes | Target | — |
| Parallel running | triggers | Target | — |
| Claim record | realizes | Claim | — |
| Payment instruction | realizes | Claim | — |

## Layered (detail 1 of 3)

**Purpose.** Shows the whole model in one picture, layer by layer.

**Intended for.** enterprise architect, executive sponsor, solution architect.

**What this view shows.** Everything captured, stacked from motivation at the top down to technology and the implementation plan. The overview page; the other pages are where the detail lives.

> Detail page 1 of 3 for this viewpoint, grouped by realization relationships. See the summary page for the overview.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Stakeholder | Head of claims | as-is | M. Vermeer |
| Stakeholder | Chief information officer | as-is | — |
| Stakeholder | Data protection officer | as-is | — |
| Driver | Mainframe support ends | as-is | — |
| Driver | Claims handling is too slow | as-is | — |
| Assessment | No in-house mainframe skills remain | as-is | — |
| Assessment | Manual re-keying causes most delay | as-is | — |
| Goal | Settle claims within three days | as-is | Head of claims |
| Goal | Run on supported technology | as-is | CIO |
| Requirement | Automatic intake of digital claim forms | as-is | Head of claims |
| Requirement | Straight-through processing for simple claims | as-is | Head of claims |
| Capability | Claims assessment | as-is | Head of claims |
| Business Process | Assess claim | changed | Claims department |
| Application Component | Claims platform | new | Claims IT |
| Outcome | Median settlement time of three days | as-is | Head of claims |
| Outcome | Zero unsupported components in production | as-is | CIO |
| Principle | Buy before build | as-is | Architecture board |
| Principle | Claimant data stays inside the EU | as-is | DPO |
| Requirement | Audit trail for every assessment decision | as-is | DPO |
| Node | EU container platform | new | Platform team |
| Constraint | Delivery before December next year | as-is | Programme board |
| Constraint | No increase in run cost | as-is | CFO |
| Capability | Payment execution | as-is | Finance |
| Application Component | Payment hub | as-is | Finance IT |
| Capability | Fraud screening | as-is | Risk |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims platform | serves | Assess claim | — |
| Claims platform | serves | Payment hub | — |
| EU container platform | is assigned to | Claims platform | — |
| Claims platform | realizes | Claims assessment | — |
| Payment hub | realizes | Payment execution | — |
| Assess claim | realizes | Claims assessment | — |
| Automatic intake of digital claim forms | realizes | Settle claims within three days | — |
| Audit trail for every assessment decision | realizes | Claimant data stays inside the EU | — |
| Straight-through processing for simple claims | realizes | Settle claims within three days | — |
| Head of claims | is associated with | Claims handling is too slow | — |
| Chief information officer | is associated with | Mainframe support ends | — |
| Data protection officer | is associated with | Claimant data stays inside the EU | — |
| No in-house mainframe skills remain | influences | Mainframe support ends | — |
| Manual re-keying causes most delay | influences | Claims handling is too slow | — |
| Claims platform | realizes | Automatic intake of digital claim forms | — |
| Claims platform | realizes | Run on supported technology | — |
| EU container platform | realizes | Claimant data stays inside the EU | — |

## Layered (detail 2 of 3)

**Purpose.** Shows the whole model in one picture, layer by layer.

**Intended for.** enterprise architect, executive sponsor, solution architect.

**What this view shows.** Everything captured, stacked from motivation at the top down to technology and the implementation plan. The overview page; the other pages are where the detail lives.

> Detail page 2 of 3 for this viewpoint, grouped by realization relationships. See the summary page for the overview.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Resource | Claims assessor team | as-is | Head of claims |
| Value Stream | Report a claim | as-is | Head of claims |
| Value Stream | Assess the claim | as-is | Head of claims |
| Value Stream | Settle the claim | as-is | Finance |
| Course of Action | Buy a claims package | as-is | — |
| Course of Action | Extend case management | as-is | — |
| Business Actor | Claims department | as-is | Head of claims |
| Business Actor | Finance department | as-is | CFO |
| Business Role | Claims assessor | as-is | — |
| Business Role | Payments officer | as-is | — |
| Business Process | Register claim | changed | Claims department |
| Business Process | Pay claim | as-is | Finance department |
| Business Service | Claims handling | as-is | Head of claims |
| Business Object | Claim | as-is | Head of claims |
| Data Object | Claim record | new | Claims IT |
| Data Object | Payment instruction | as-is | Finance IT |
| Business Object | Policy | as-is | Underwriting |
| Product | Home insurance | as-is | Product management |
| Application Component | Mainframe claims engine | removed | IT operations |
| Application Service | Claim registration service | new | Claims IT |
| Application Service | Assessment support service | new | Claims IT |
| Application Service | Payment execution service | as-is | Finance IT |
| Application Interface | Claims REST API | new | — |
| Node | Mainframe | removed | IT operations |
| System Software | PostgreSQL 16 | new | Platform team |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Claims department | is assigned to | Register claim | — |
| Finance department | is assigned to | Pay claim | — |
| Claims handling | serves | Register claim | — |
| Home insurance | aggregates | Claims handling | — |
| Mainframe | is assigned to | Mainframe claims engine | — |
| Report a claim | triggers | Assess the claim | — |
| Assess the claim | triggers | Settle the claim | — |
| Claim record | realizes | Claim | — |
| Payment instruction | realizes | Claim | — |

## Layered (detail 3 of 3)

**Purpose.** Shows the whole model in one picture, layer by layer.

**Intended for.** enterprise architect, executive sponsor, solution architect.

**What this view shows.** Everything captured, stacked from motivation at the top down to technology and the implementation plan. The overview page; the other pages are where the detail lives.

> Detail page 3 of 3 for this viewpoint, grouped by realization relationships. See the summary page for the overview.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Technology Service | Managed database service | new | Platform team |
| Artifact | Claims platform container image | new | — |
| Communication Network | Internal service network | as-is | — |
| Work Package | Build the claims platform | as-is | Claims IT |
| Deliverable | Claims platform in production | as-is | Claims IT |
| Plateau | Parallel running | as-is | — |
| Work Package | Migrate claims data | as-is | Data team |
| Deliverable | Migrated claims history | as-is | Data team |
| Plateau | Target | as-is | — |
| Work Package | Decommission the mainframe | as-is | IT operations |
| Plateau | Today | as-is | — |
| Gap | No automated intake today | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Build the claims platform | realizes | Claims platform in production | — |
| Migrate claims data | realizes | Migrated claims history | — |
| Claims platform in production | realizes | Parallel running | — |
| Migrated claims history | realizes | Target | — |
| Today | triggers | Parallel running | — |
| Parallel running | triggers | Target | — |

## Implementation and Migration

**Purpose.** Shows the work, what it produces and where it lands.

**Intended for.** delivery manager, executive sponsor, product owner.

**What this view shows.** Work packages with their deliverables and the plateaus those deliverables reach. The page a steering group can use without an architecture briefing.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Work Package | Build the claims platform | as-is | Claims IT |
| Work Package | Migrate claims data | as-is | Data team |
| Work Package | Decommission the mainframe | as-is | IT operations |
| Deliverable | Claims platform in production | as-is | Claims IT |
| Deliverable | Migrated claims history | as-is | Data team |
| Plateau | Today | as-is | — |
| Plateau | Parallel running | as-is | — |
| Plateau | Target | as-is | — |
| Gap | No automated intake today | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Build the claims platform | realizes | Claims platform in production | — |
| Migrate claims data | realizes | Migrated claims history | — |
| Claims platform in production | realizes | Parallel running | — |
| Migrated claims history | realizes | Target | — |
| Today | triggers | Parallel running | — |
| Parallel running | triggers | Target | — |

## Migration

**Purpose.** Shows the stable states you pass through, in order.

**Intended for.** delivery manager, enterprise architect.

**What this view shows.** Today, the intermediate states and the target, drawn left to right, with the gaps that each step closes. Use it to argue about sequencing without arguing about design.

### Elements on this page

| Type | Name | Status | Owner |
|---|---|---|---|
| Plateau | Today | as-is | — |
| Plateau | Parallel running | as-is | — |
| Plateau | Target | as-is | — |
| Gap | No automated intake today | as-is | — |

### Relationships on this page

| From | Relationship | To | Note |
|---|---|---|---|
| Today | triggers | Parallel running | — |
| Parallel running | triggers | Target | — |

## Viewpoints that were not generated

Every viewpoint in the registry had enough input to be generated.

## Assumption register

| Assumption | Who can confirm it | How and by when |
|---|---|---|
| Mainframe support genuinely ends in December next year | Vendor account manager | Confirm in writing at the next quarterly review. |
| Claims volume stays within 10 percent of today | Head of claims | Check against the annual plan before the design is frozen. |

## Open questions

These questions were shown but left unanswered. Each one, if answered, adds detail or unlocks a viewpoint.

**Applications**

- Do any of those systems only work as a set? Name the set. *(A collaboration lets you show a group of systems acting as one without pretending it is a single application.)*
**Technology**

- Is any physical hardware important here? *(Devices are drawn as part of the node they belong to. In ArchiMate 3.2 a device is no longer a kind of node, so the two are related explicitly.)*

---

*Generated by the ArchiMate Viewpoint Interviewer. Every element and relationship above was entered or accepted by a person during the interview. The choice of viewpoints, the diagram structure and this summary are derived from those answers by fixed rules, with no language model involved. No language model was used at any point.*
