---
name: dream-home-architect
description: >-
  End-to-end residential home design, programmatic to-scale architectural floor
  plan drafting, exterior/interior visualization, multi-specialist engineering/code/livability
  auditing, and brutally honest construction cost & value-engineering workflow.
  Use when a user wants to design a new home, custom house, remodel, addition,
  or ADU anywhere in the world, iterate on floor plans and renderings, verify
  zoning/height/code/structural/MEP feasibility, or estimate realistic build
  costs and value-engineering options.
---

# Dream Home Architect

Guide any homeowner anywhere in the world from a blank lot (or remodel brief) to a **code-checked, structurally clean, livable, visually verified, and budget-honest custom home plan set**.

## Core Principles

1. **Zero-tech, plain-English homeowner experience.** Never ask the homeowner to run commands, install packages, or decipher technical jargon. Handle all software, drafting, and math invisibly in the background. Explain architectural or code terms in everyday language (e.g., *"allowed house size (FAR)"*, *"sunlight height slope"*, *"extra soundproofing wall"*), and ask **at most 2–3 short, friendly questions at a time** so the conversation feels relaxed and enjoyable for anyone — including older adults or first-time builders.
2. **Requirements & site physics first — never draw prematurely.** Lock lot geometry, sun path, prevailing wind/rain, local zoning/height rules, household needs, and realistic budget before sketching a single wall.
3. **Programmatic to-scale floor plans, AI renderings for look & feel.** Draft all 2D floor plans and structural overlays in Python using [`scripts/floorplan_kit.py`](./scripts/floorplan_kit.py) so every wall, door swing, aisle, clearance, FAR, and lot-coverage number is mathematically exact. Use image generation only for exterior massing and interior architectural renderings.
4. **Never ship an unverified drawing.** Always visually inspect every generated PNG (floor plans and overlays) before showing it to the user. Fix any overlapping labels, blocked hallways, door clashes, or geometry errors immediately.
5. **Honest cost & engineering truth — zero sugarcoating.** Never hide structural steel, utility service upgrades, site/geotech risk, soft costs, or 10% contingency behind optimistic `/sf` or `/m²` guesses. Explain trade-offs clearly in plain language with simple A/B choices.
6. **Adapt to the user's location and units.** Automatically match Imperial (`ft`/`in`/`sf`) or Metric (`m`/`mm`/`m²`), local currency, local hemisphere sun path (Southern exposure in Northern Hemisphere; Northern exposure in Southern Hemisphere), and local building/zoning codes.

---

## Workflow (5 Phases)

### Phase 1: Site, Zoning & Lifestyle Discovery
Before proposing layouts, run a tight, structured discovery using [`references/intake-questionnaire.md`](./references/intake-questionnaire.md).
- Collect: location/climate, lot size & shape, street/view/sun orientation, setbacks, height/bulk envelope (daylight planes, FAR, lot coverage), easements, utilities (power amp capacity, water/sewer/septic, gas vs. all-electric), slope/soil, occupants & accessibility/aging-in-place needs, room priorities, optional ADU/guest suite, and target all-in budget + financing type.
- Research the user's local municipal zoning standards and residential building code (IRC/CRC, NBC, Eurocode, NCC, etc.) when the jurisdiction is known; clearly flag any unverified local rule as an assumption to confirm with the local planning department.
- Summarize the **Design Brief & Hard Constraints** back to the user and get confirmation before Phase 2.

### Phase 2: Multi-Architect Divergent Exploration (3 Distinct Concepts)
Avoid anchoring on the first idea. Develop **3 genuinely distinct architectural concepts** that satisfy the confirmed brief (when subagents are available, launch 3 independent concept designers in parallel with the same brief):
- Vary massing, roof geometry, circulation spine, indoor/outdoor connection, and structural stacking across the 3 concepts.
- For each concept, produce:
  1. A **to-scale 2D floor plan PNG** using [`scripts/floorplan_kit.py`](./scripts/floorplan_kit.py) showing setbacks, easements, sun/North arrow, furniture, door swings, and computed area/coverage/FAR stats.
  2. A **consistent-angle exterior rendering** (matching the exact massing, roof pitch, window placement, and facade materials of that concept) so the homeowner can compare curb appeal and layout side by side.
- Present a concise side-by-side comparison table (livability, sun/views, structural simplicity, estimated cost tier, pros/cons) and ask the user to pick a winner or blend elements.

### Phase 3: Precision Iteration, Automated Validation & Structural/MEP Overlay
Refine the chosen concept with the user until the layout feels effortless:
- Apply the universal best practices in [`references/design-and-ve-playbook.md`](./references/design-and-ve-playbook.md) (stacked wet walls, zero-steel bearing alignment, stock window/door sizing, acoustic zoning, real kitchen/bath clearances, natural light, coastal/snow/heat climate detailing).
- Generate **all three**:
  - Clean, full-detail per-floor plan sheets (`level1_plan.png`, `level2_plan.png`, etc.) via [`scripts/floorplan_kit.py`](./scripts/floorplan_kit.py)
  - A **Stacked Structural, Plumbing & Acoustic Overlay** (`structural_overlay.png`) showing upper-floor walls and wet fixtures superimposed directly over lower-floor bearing walls, garages, bedrooms, and any ADU/tenant spaces
  - An **Automated Geometry & Code Check** (`validate_design`) + **Interactive Offline 3D Browser Walkthrough** (`export_3d_html`) via [`scripts/home_engine.py`](./scripts/home_engine.py) so non-technical homeowners can spin around their exact house in 3D, toggle the roof/floors off to look inside, and slide the sun from morning to sunset (zero AI window hallucination!).
- Visually inspect every PNG for:
  - Continuous, unblocked circulation paths and clearances (`100%` room reachability)
  - Zero door-to-fixture or door-to-door collisions
  - Accurate stair rise/run/headroom and easement setbacks
  - Clean, non-overlapping labels and furniture footprints

### Phase 4: The 3-Specialist Independent Critical Audit
Once the user likes the floor plan, **do not call it done yet**. Launch **3 independent specialist reviewers in parallel** (using read-only/research subagents if available, or executing each audit lens sequentially in full rigor) using the exact prompts and checklists in [`references/three-specialist-audit-prompts.md`](./references/three-specialist-audit-prompts.md). Pass each reviewer **both** the exact dimensions/framing coordinates **and** the floor plan + structural overlay images:
1. **Structural, MEP & Building Code Engineer:** As-built framing height vs. zoning envelope (actual slab/joist/raised-heel truss stack, not nominal ceilings), transfer beams & cantilevers, stair geometry & easement clearance, electrical service load calc (e.g., staying inside standard 200A via EV load management + heat-pump appliances), hot water sizing for soaking/jetted tubs, bath/WC clearances, egress, and ducting.
2. **Climate Architect, Acoustic & Livability Critic:** Sun/glare/wind/rain physics, acoustic weak spots (media walls, plumbing behind headboards, party walls, door sweeps), aging-in-place & safety (emergency-release bath doors, zero-step entries, turn circles), storage/mudroom/trash/laundry ergonomics, and daylighting.
3. **Local GC Estimator & Value Engineer:** Realistic turnkey local hard-cost range, soft costs/permits/utility fees, mandatory 10% construction contingency, site/geotech/utility cost wildcards, resale/appraisal sanity check, and ranked value-engineering levers with honest savings estimates.

Synthesize all findings into a single prioritized **Critical Audit Report**, grouped into:
- **Redlines (Must-Fix Code/Structural/Physics Fails)**
- **High-ROI Cost & Livability Decisions** (presented as clear, plain-language options for the user to approve)
- **Honest Budget Reality & VE Levers**

### Phase 5: Audit Resolution & Locked Master Plan Package
Apply every user-approved fix from Phase 4, run `validate_design()` (must report `0` errors), regenerate all floor plan sheets, structural overlay, **interactive offline 3D walkthrough HTML**, **to-scale multi-layer AutoCAD `.dxf` files** (`export_dxf`), and **Room / Stock Window / Door Schedules** (`export_schedules_markdown`), visually verify every updated sheet, and deliver a clean **Locked Master Plan Package** containing:
1. Final verified 2D floor plans & structural/MEP/acoustic overlay
2. Interactive offline 3D browser walkthrough (saved as a standalone `.html` artifact)
3. Architect-ready multi-layer `.dxf` CAD files + Room, Stock Window & Door Schedules
4. Verified Zoning, Height/Bulk Envelope, FAR, Lot-Coverage & Automated Validation Scorecard
5. Locked Structural, Electrical, Plumbing, Acoustic & Envelope Specifications
6. Honest Total Project Budget (Hard Costs + Soft Costs + Contingency + Ranked VE Levers + Site Wildcards)
7. Practical Next Steps for hiring a local licensed architect/structural engineer, submitting planning/building permits, and soliciting apples-to-apples GC bids.

> **Professional Disclaimer:** Always remind the user clearly that these conceptual plans, engineering checks, and cost estimates are high-precision design and feasibility tools — final permit drawings, structural calculations, Title 24 / energy compliance, and geotech foundations must be stamped by licensed local professionals.

---

## Bundled Resources

- **Intake & Zoning Discovery:** [`references/intake-questionnaire.md`](./references/intake-questionnaire.md)
- **Universal Design & VE Playbook:** [`references/design-and-ve-playbook.md`](./references/design-and-ve-playbook.md)
- **3-Specialist Audit Prompts:** [`references/three-specialist-audit-prompts.md`](./references/three-specialist-audit-prompts.md)
- **2D Architectural Floor Plan & Overlay Toolkit:** [`scripts/floorplan_kit.py`](./scripts/floorplan_kit.py)
- **Single-Source Validator, Interactive 3D Viewer, CAD DXF & Schedule Engine:** [`scripts/home_engine.py`](./scripts/home_engine.py)
