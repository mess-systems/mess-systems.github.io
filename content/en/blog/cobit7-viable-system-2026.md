---
title: "COBIT 7 and the Viable System Model: what I found in a single footnote"
date: 2026-12-26T16:18:00+03:00
weight: 36
draft: false
description: "While studying COBIT 7, I ran into a footnote in the principles chapter pointing to a HICSS 2018 paper that maps a real company’s IT governance system onto Stafford Beer’s Viable System Model. A short overview of COBIT 7 and a walkthrough of the Acerta case."
---

I am studying ISACA’s new [COBIT 7](https://www.isaca.org/resources/cobit), launched on [19 November 2026](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform). In the chapter on governance system principles, there is a footnote on the sixth principle pointing to the [Huygh and De Haes HICSS-51 (2018) paper](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf) on applying [Stafford Beer](https://en.wikipedia.org/wiki/Stafford_Beer)’s [Viable System Model (VSM)](https://en.wikipedia.org/wiki/Viable_system_model) to IT governance.

Below is a brief overview of COBIT 7, followed by a breakdown of the paper and its Acerta case study.

## What COBIT 7 is

{{< glossary_tooltip text="COBIT" term_id="cobit" >}} 7 is ISACA’s umbrella framework for {{< glossary_tooltip text="enterprise governance of information and technology (EGIT)" term_id="egit" >}}. It complements {{< glossary_tooltip text="DTEF" term_id="dtef" >}} ([Digital Trust Ecosystem Framework](https://www.isaca.org/digital-trust)) and includes five core publications: the introduction and methodology, the catalog of {{< glossary_tooltip text="governance and management objectives" term_id="governance-and-management-objectives" >}}, the *Design Guide*, the *Implementation Guide*, and a new guide for assessing and managing the performance of a {{< glossary_tooltip text="governance system" term_id="governance-system" >}}.

Early in the book, the authors state what COBIT is not: it is not a full description of the IT environment, not a business process framework, and not a technical standard. It does not make decisions for a company — it does not choose the strategy, architecture or budget. It defines the components describing which decisions should be taken, how and by whom.

### Governance distinct from management

The basic split in COBIT separates {{< glossary_tooltip text="governance" term_id="governance" >}} from {{< glossary_tooltip text="management" term_id="management" >}}:

- **Governance** (**EDM** domain, 5 objectives): the board or governing body evaluates stakeholder needs, sets direction through prioritization and decision making, and monitors achievement.
- **Management** (4 domains, 35 objectives): executive management plans, builds, runs and monitors activities within the direction set by governance. The domains are **APO** (14 objectives — strategy, architecture, risk, security, data), **BAI** (11 — programs, requirements, changes, projects), **DSS** (6 — operations, incidents, continuity, controls), and **MEA** (4 — monitoring, internal control, compliance, assurance).

That is 40 objectives in total. Their count and titles did not change from COBIT 2019, but details inside the objectives, process activities, and role-based descriptions of organizational structures were updated.

The seven types of {{< glossary_tooltip text="governance system components" term_id="governance-system-components" >}} from which a system is built are:

1. processes;
2. organizational structures;
3. information;
4. people, skills and competencies;
5. principles, policies and procedures;
6. culture, ethics and behavior;
7. services, infrastructure and applications.

### Principles

Chapter 3 defines two sets of {{< glossary_tooltip text="COBIT principles" term_id="cobit-principles" >}}. The first is six principles for a governance system:

1. provide stakeholder value (balancing benefits, risk and resources);
2. holistic approach (the seven component types work together);
3. dynamic governance system: whenever a factor changes — strategy, technology or environment — its impact on the system must be considered; the book explicitly states that a dynamic view leads toward a *"viable and future-proof EGIT system"*;
4. governance distinct from management;
5. tailored to enterprise needs through design factors;
6. end-to-end governance system: it should cover the entire enterprise — not just the IT department, but *"all technology and information processing the enterprise puts in place to achieve its goals, regardless of where the processing is located in the enterprise"*. This is the sentence carrying the footnote to Huygh and De Haes.

The second set is three principles for the framework itself: based on a conceptual model (to maintain consistency and enable automation), open and flexible (allowing new focus areas to be added), and aligned to major standards.

### Design factors and the goals cascade

To avoid treating all 40 objectives with equal priority, COBIT uses {{< glossary_tooltip text="design factors" term_id="design-factors" >}} and the {{< glossary_tooltip text="goals cascade" term_id="goals-cascade" >}} (stakeholder drivers → enterprise goals → alignment goals → governance and management objectives).

COBIT 7 now has 13 design factors — the [ISACA press release](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform) highlights two new ones: *Organizational Health Context* and *Information/Data Management Strategies*. The others are enterprise strategy, enterprise goals, I&T risk profile (with AI scenarios added), I&T-related issues, security threat landscape, compliance requirements, role of I&T, sourcing model, IT implementation methods (accounting for AI and cloud), technology adoption strategy, and enterprise size.

Existing {{< glossary_tooltip text="focus areas" term_id="focus-areas" >}} from the COBIT 2019 family (SMEs, information security, I&T risk, DevOps) remain usable because the 40-objective core structure is preserved.

### What improved in COBIT 7

Section 3.4, *“COBIT 7 Improvements”*, names four areas:

- **Flexibility and openness** — design factors and an open architecture for adding focus areas.
- **Currency and relevance** — alignment with current standards, regulations, AI risks, and cloud delivery.
- **Prescriptive application** — the framework is described as both descriptive and prescriptive: an instantiated model tailored to an enterprise acts as a prescription for building its governance system.
- **Performance management of I&T** — the assessment model is integrated into the conceptual model and supports three levels: board-level assessment, high-level objective assessment, and detailed component capability assessment.

In addition, the [ISACA announcement](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform) notes that the *Design Guide* workflow was simplified from four steps to three, organizational structures were rewritten by role rather than task, and design factor scoring distinguishes between the current situation and a forward-looking view.

## That footnote: Huygh and De Haes (HICSS-51, 2018)

The footnote points to *“Using the Viable System Model to Study IT Governance Dynamics: Evidence from a Single Case Study”* (Tim Huygh and Steven De Haes, University of Antwerp; [PDF](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf), [ScholarSpace record](https://hdl.handle.net/10125/50501)). In COBIT 7’s acknowledgments, Steven De Haes is listed among the book’s *Expert Reviewers*.

The authors draw on {{< glossary_tooltip text="management cybernetics" term_id="management-cybernetics" >}} and Stafford Beer’s {{< glossary_tooltip text="Viable System Model (VSM)" term_id="viable-system-model" >}}, as well as the Conant–Ashby {{< glossary_tooltip text="good regulator theorem" term_id="good-regulator-theorem" >}} ([details](https://en.wikipedia.org/wiki/Good_regulator)): to control a complex system, you need a model of it containing all essential aspects. Their analysis rests on four VSM concepts:

- **{{< glossary_tooltip text="viability" term_id="viability" >}}** — the ability to keep fulfilling a purpose amid environmental complexity and change;
- **{{< glossary_tooltip text="requisite variety" term_id="requisite-variety" >}}** ([cybernetic variety](https://en.wikipedia.org/wiki/Variety_(cybernetics))) — Ashby’s law: the variety of the controller must be at least as great as that of what is being controlled;
- **{{< glossary_tooltip text="recursion" term_id="recursion" >}}** — every viable system contains embedded viable systems and is contained in a larger one;
- **{{< glossary_tooltip text="transduction" term_id="transduction" >}}** — translating messages between parts of the system into terms the receiver understands while preserving the intended variety.

### The Acerta case

The authors tested the VSM on **Acerta**, a Belgian HR services provider (payroll, social security, child benefits, and administrative processes). At the time of the study, Acerta had more than 1,300 employees across 38 offices, turnover just over €160M in 2015, and an IT budget of €49M (about 70% for *run the business* and 30% for *change the business*; roughly 30% of total company expenses).

They interviewed four roles: the CIO (four meetings), the IT governance manager, the managing director of payroll services (the largest IT project budget), and the enterprise architect of internal service domains.

Acerta’s practices mapped onto the five VSM subsystems, the audit channel, and communication loops across **two levels of recursion**: the corporate level (`recursion 0`) and the business domain level (`recursion -1`).

| VSM element | Corporate level (`recursion 0`) | Business domain level (`recursion -1`) |
| --- | --- | --- |
| **{{< glossary_tooltip text="S1" term_id="vsm-system-1" >}}** (operations) | Activity Steering Committee (ASC) in each business domain, managing the domain’s IT assets | Project Steering Committees (PSC) and Maintenance Steering Committees (MSC) |
| **{{< glossary_tooltip text="S2" term_id="vsm-system-2" >}}** (coordination) | Enterprise Architecture Forum (EAF): aligns IT assets across domains and supports change management | Release management: coordinates the transition from *change* to *run* |
| **{{< glossary_tooltip text="S3" term_id="vsm-system-3" >}}** (control and cohesion) | Hard legal and corporate requirements (for example, IT security requirements enforced via the risk committee) | ASC: splits the domain IT budget across investments, projects, functional maintenance, and *break & fix* |
| **{{< glossary_tooltip text="S3*" term_id="vsm-system-3-star" >}}** (independent audit bypassing local management) | Externalized IT audit and IT crisis simulations | — |
| **{{< glossary_tooltip text="S4" term_id="vsm-system-4" >}}** (intelligence) | EAF tracks emerging technologies and their potential applications at Acerta | Domain council chaired by the domain enterprise architect: discusses new application opportunities |
| **{{< glossary_tooltip text="S5" term_id="vsm-system-5" >}}** (identity and policy) | Board-level oversight: yearly IT strategy from the CIO, IT metrics in monthly reports (*transduction*), and a dedicated monitoring committee for a major strategic project (*new wages engine*) | Business domain managing director: translates Acerta’s strategy and values to the domain level |
| **{{< glossary_tooltip text="S3–S4 homeostat" term_id="s3-s4-homeostat" >}}** (balancing present and future) | Strategic planning and long-term IT budgeting between EAF and executive committee under supervisory board oversight | Portfolio management and project prioritization under the domain managing director |

The paper also highlights the **{{< glossary_tooltip text="algedonic channel" term_id="algedonic-channel" >}}** — a fast track carrying alarm signals straight to the top, bypassing ordinary filters. At Acerta it works in two ways: a PSC escalates to the executive committee and supervisory board when a project goes off track, and when a *very high* operational incident occurs, the incident management system automatically emails the entire executive committee.

### Dynamics, not a frozen chart

The paper focuses on dynamics — how the system adjusts its own variety in response to environmental complexity:

- When the major *new wages engine* project started, the supervisory board created a dedicated monitoring committee. The CIO told the authors there was a 99% chance the committee would not stay after the project finished, though it could return for another project of similar scale.
- Meeting frequency shifts with complexity: the EAF moved from biweekly to weekly during major strategic changes, and domain councils meet more often when the project pipeline is heavier.
- Meeting composition adapts to the agenda: domain councils invite specialist technical architects for the specific issues being discussed.
- Business case depth depends on investment size and type — mandatory compliance projects get less detailed business cases.

The authors conclude that Acerta’s practices map well onto the structure and logic of the VSM, so the VSM can serve as a *blueprint* — a prescriptive account of which functions belong in any IT governance system, how they relate, and what dynamics emerge. That exact word — *prescriptive* — appears in Section 3.4 of COBIT 7 as well.

They are upfront about limitations. It is a single descriptive case study of a company chosen specifically for its heavy IT dependence and recent investment in governance. At the time of writing, the reference framework cited was still COBIT 5 (2012). Generalizing requires longitudinal studies (such as *action research*), extreme-case sampling, and *design science* tailored to contexts like SMEs or inter-organizational setups.

## Why this footnote matters to me

Viable systems interest me deeply. I reread Beer’s books and see parallels with how companies are changing today. The Viable System Model was one of the reasons this blog started: it led me to the work of [Russell Ackoff](https://en.wikipedia.org/wiki/Russell_L._Ackoff), and mess.systems grew out of that.

## Links

- [ISACA — COBIT](https://www.isaca.org/resources/cobit)
- [ISACA — COBIT 7 launch press release (19 November 2026)](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform)
- [ISACA — Digital Trust Ecosystem Framework (DTEF)](https://www.isaca.org/digital-trust)
- [Huygh, T., De Haes, S. — Using the Viable System Model to Study IT Governance Dynamics (HICSS-51, 2018, PDF)](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf)
- [Huygh, T., De Haes, S. — ScholarSpace record (hdl:10125/50501)](https://hdl.handle.net/10125/50501)
- [Viable system model (Wikipedia)](https://en.wikipedia.org/wiki/Viable_system_model)
- [Stafford Beer (Wikipedia)](https://en.wikipedia.org/wiki/Stafford_Beer)
- [Russell L. Ackoff (Wikipedia)](https://en.wikipedia.org/wiki/Russell_L._Ackoff)
- [Good regulator theorem — Conant & Ashby (Wikipedia)](https://en.wikipedia.org/wiki/Good_regulator)
- [Variety in cybernetics (Wikipedia)](https://en.wikipedia.org/wiki/Variety_(cybernetics))
- [mess.systems glossary](/glossary/)
