# Multi-Stage Adversarial Agent Audit & Cost-Cutting System (v3.0)

Single-agent self-review consistently misses subtle geometric clashes, hidden code traps, and tens of thousands of dollars in over-specification. Use these three battle-tested parallel subagent stages (invoking read-only/research subagents concurrently with exact file paths to floor plans, validator scripts, DXFs, and handoff specs).

> **Always give every specialist:** (1) exact site/zoning/climate parameters, (2) absolute paths to all floor plan PNGs, CAD `.dxf` files, validator scripts, and spec documents, and (3) a strict mandate to verify real math — zero fluff, zero sugarcoating.

---

## Stage 4A: Deep Forensic Multi-Specialist Audit (8–12 Parallel Agents for New Builds / ADUs)

Launch these independent reviewers concurrently once a floor plan reaches v1 maturity (scale down to the 3-agent fast track in [`three-specialist-audit-prompts.md`](./three-specialist-audit-prompts.md) for small remodels):

| # | Subagent Role | Core Forensic Mandate (Verify From Drawings + Math) |
| :-: | :--- | :--- |
| **1** | **Zoning & Height-Envelope Planner** | Independently verify net vs. gross lot area (subtracting road/access easements), lot coverage, FAR, ADU statutory exemptions, setbacks, and **real-grade** height/daylight planes using actual survey grade + slab + joists + raised energy heels + gutters. |
| **2** | **Structural & Geotech Engineer** | Trace every upper-floor wall load down to foundation; flag floating walls, hidden steel beams, collector drag (`Ω₀`), portal-frame aspect ratios (`h/w`), uplift hold-downs, slab/footing conflicts with easements, and depressed shower/sill pours. |
| **3** | **Site Civil, Grading & Stormwater Engineer** | Check finish-floor elevation vs. street curb flowline for **true gravity drainage** (`≥ 0.5%` PVC slope), curb-cut clearance from catch basins/utility vaults (including curb flares!), vehicle turning sweeps, stormwater retention area, and trash/utility access. |
| **4** | **Fire, Life Safety & Building Code Inspector** | Verify every bedroom emergency escape & rescue opening (EERO) clear dimensions + exterior landing (and solar fire-pathway clearance below EEROs!), every safety/tempered glazing location (doors, wet zones, stairs, low sills), fire-rated separations, sprinklers, and non-cross-interconnected multi-unit alarms. |
| **5** | **MEP, All-Electric & Solar PV Engineer** | Run realistic electrical service load calcs, panel working clearances (`30"×36"` unobstructed), HVAC zoning & outdoor unit noise/setbacks, water heater sizing & location/air volume, mandatory solar PV kW vs. physical panel packing inside hip/ridge/fire setbacks, and kitchen exhaust makeup-air thresholds. |
| **6** | **Climate Envelope & Durability Auditor** | Check local climate risks (marine salt spray, wind-driven rain, snow/ice dams, desert heat): flashing heights (`≥ 12"` / `300mm` on roof-to-wall window transitions), roofing pitch minimums, vapor/condensation control in vented vs. unvented attics, sill pans, and fastener corrosion resistance. |
| **7** | **Floor Plan Livability Critic** | Walk every room with a virtual ruler: door swings vs. vanities/toilets/beds/closets, stair headroom along the actual sloped nosing line, pantry/storage access, dining/island aisles, furniture fit (real King `80"×84"`, Queen `64"×84"`), and sightlines. |
| **8** | **Accessibility & Aging-in-Place Specialist** | Check ground-floor accessible suite: `≥ 54"` entry foyer, `60"` turn circles, dual-side `≥ 36"` bed transfers, curbless roll-in shower, out-swing rescue bathroom door, WC centerline (`16"–18"`) & lavatory spacing, and zero-step exterior access path. |
| **9** | **Acoustic & Privacy Specialist** | Audit shared party walls (SFR/ADU), bedroom-to-living walls, plumbing stacks behind headboards, ceiling/floor impact noise above sleeping zones, outdoor condenser dBA at property lines, and window sightlines. |
| **10** | **ADU / Secondary Unit ROI Analyst** *(if applicable)* | Verify legal minimum bedroom areas (`≥ 70 sf` / `≥ 7'-0"` dim), kitchen work flow, in-unit laundry, private outdoor courtyard & separate entry, tenant utility access, and realistic local market rent. |
| **11** | **Local GC Cost & Financing/Appraisal Underwriter** | Estimate realistic turnkey local GC hard cost by CSI division (zero fantasy `/sf` averages), soft costs + contingency + carry interest, lender/appraisal value (NOV/ARV), and lender Minimum Property Requirements (MPRs). |
| **12** | **Pre-Con CAD & QA Director** | Audit DXF syntax (`AC1009` pure ASCII, valid layers, `A-DOOR` entities, unified wall centerlines), 1:1 coordinate/count parity across validator, plans, schedules, and PDFs, and run a strict confidentiality/leak scan on external files. |

---

## Stage 4B: Surgical 4-Specialist Final Sign-Off Audit (After Applying Stage 4A Fixes)

**Why Stage 4B is mandatory:** Fixing 10–15 findings in Stage 4A almost always introduces 3–6 subtle second-order ripple bugs (e.g., shifting a vanity into a door swing, moving a water heater into a too-shallow enclosure, widening a curb cut into an entry walk, or drawing solar boxes across hip lines). Before freezing for bidding or VE, launch **4 fast parallel delta-checkers**:

1. **Zoning, Height-Envelope & Site Civil Sign-Off:** Re-check real-grade height margins, gravity drain inverts all the way to street flowline, curb-flare vs. utility/walkway clearance, equipment cabinet depths vs. real equipment diameters, and exterior service paving.
2. **Structural, Fire & Solar/MEP Sign-Off:** Verify beam widths fit inside stud walls (no protruding curbs into tubs!), beam depths fit inside floor joists, sprinkler riser/electrical panel clearance vs. stairways/corridors, exact panel-by-panel solar fit inside hip/ridge/fire setbacks, and vertical duct chase alignment from floor to floor.
3. **Livability, ADA & ADU Micro-Geometry Sign-Off:** Check EVERY modified door swing with exact arc math, confirm every closet/pantry actually has a full-height door under stairs, verify exact WC-to-lavatory and closet-to-door-jamb clearances, and check real furniture/appliance dimensions.
4. **Pre-Con CAD, Schedule & Confidentiality QA Director:** Programmatically validate all DXF files (pure ASCII, zero invalid header tags, `A-DOOR` entities present, exact roof geometry), verify 1:1 numbering parity on Tempered/EERO glazing schedules across Markdown & PDF, and confirm **0 confidential leaks**.

---

## Stage 5: Brutally Honest 5-Specialist Cost-Cutting & Value-Engineering (VE) Audit

Whenever the homeowner wants to slash hard construction costs without sacrificing livability or appraisal value, launch **5 parallel VE specialists** using real local trade bids + realistic `20–25%` GC OH&P:

1. **Structural, Framing, Roof & Foundation VE Specialist:**
   - Hunt down the **"Single-Beam Steel Tax"** (isolated steel beams, prefabricated steel shear panels, or welded steel awnings that trigger crane/ironworker/welding inspection mobilization on a wood-framed home — replace with top-flush glulams, site-built structural plywood portal piers, stock flush LVLs, and wood-framed awnings).
   - Hunt down the **"2nd Roofing Trade + Foam Tax"** (small specialty standing-seam metal roofs, above-deck Polyiso hot-roof stacks, and unvented closed-cell SPF + intumescent ignition barriers — replace with single-trade Class H architectural shingles, vented blown-insulation truss attics, and scissor-truss vaults).
   - Flag geotech-gated foundation savings (monolithic/PT slab vs. stem-walls; concentric vs. eccentric footings) and keep them clearly marked as geotech-contingent.
2. **Envelope, Glazing, Siding & Finishes VE Specialist:**
   - Audit glazing: compare dark-exterior fiberglass vs. **non-warping white/light high-DP coastal/climate vinyl** (or Hybrid), delete redundant exterior doors/sidelites/clerestories, swap non-egress operable units to fixed glass, and shift sills/openings slightly to legally eliminate unnecessary tempered glass units.
   - Audit cladding & hardware: 2-trade mixed siding/stucco → **1-trade durable cladding** over drainage-plane WRB; blanket marine stainless everywhere → **targeted exposed-only stainless** (using code `ZMAX/HDG` on concealed dry connectors); custom shop-bent window pans → rigid sloped PVC pans on windows (keeping soldered stainless on ground-level doors).
   - Audit interior finishes: seamless solid-surface (`Onyx`/`Swanstone`) surrounds in secondary/ADU baths, regional prefab quartz slabs, hybrid flooring (hardwood in main living + waterproof pad-backed LVP in upper/ADU), hybrid cabinetry (semi-custom main + stock plywood shaker in ADU/vanities), painted solid-core MDF shaker doors, and semi-frameless shower glass.
3. **MEP, Solar, HVAC & Acoustic VE Specialist:**
   - Audit hot water: replace pricey outdoor split specialty water heaters + exterior enclosures + hard-piped recirc loops with **standard dry indoor HPWHs** placed in unconditioned garage alcoves or interior utility closets (`4–8 ft` from wet cores).
   - Audit HVAC & ventilation: consolidate redundant outdoor condensers into one multi-zone inverter unit; check whether local energy code actually mandates balanced ERVs or allows **quiet continuous `0.3-sone` exhaust bath fans** (`-$10k–$18k` saved!).
   - Audit acoustics (**80/20 Sweet Spot**): keep code/privacy-critical decoupled party walls, drop boutique adhesives (Green Glue), wrap standard ABS/PVC DWV in mineral wool instead of cast-iron stacks, keep floor acoustic mats ONLY over sleeping rooms (never over garages!), and swap `$3k–$4k` wall-hung toilet carriers for `$350` floor-mount ADA comfort-height toilets.
   - Audit solar: right-size to exact energy-code minimum on 1–2 sun-facing single-racking roof planes, and compare **Owner-Direct cash ownership** vs. **Prepaid Lease/PPA** (flagging lender DTI impacts honestly!).
4. **Site Civil, Concrete, Drainage & Hardscape VE Specialist:**
   - Replace commercial linear threshold slot drains (`$10k–$18k`) with a simple continuous perimeter slab water-step notch + `2%` sloped landing/patio to standard PVC catch basins.
   - Simplify stormwater to the exact legal small-project exemption (e.g., 1 unlined vegetated swale + 1 single gravity tightline instead of commercial bioretention cells, dual tightlines, and deep gravel trenches).
   - **Separate CO / Lender-MPR Mandatory Scope from Post-CO Owner-Direct Deferrals:** Keep curb cut, driveway, front entry walk, basic stormwater, code exterior door landings, and soil stabilization inside the GC contract — strip excess patios, interlocking pavers, decorative bin enclosures, gates, privacy fences, loose appliances (fridges/W/D), and closet organizers out of the 20–25% GC-marked-up loan!
5. **Master GC Estimator & Appraisal Guardrail Director:**
   - Produce a **16-Division CSI Baseline Breakdown** showing exact direct trade costs + General Conditions + GC O&P + Fixed-Price Contingency.
   - Quantify **Competitive Volume-GC Bidding** (`5–7` mid-size regional volume GCs vs. `2–3` boutique local custom builders).
   - Build **Zero-Double-Counting Cumulative Packages** (applying a conservative `0.85×` bundling factor across trades):
     - **Package 1 — Zero-Pain Trim** (invisible cuts, `$0` appraisal hit)
     - **Package 2 — Smart VE (Peak Equity / LTV Ratio)** (best savings with full program & appraisal intact)
     - **Package 3 — Max Budget Floor** (maximum smart savings without cutting square footage)
   - Publish a strict **"DO NOT CUT" Appraisal & Rental Guardrail List** — explicitly running the math showing why **cutting `150–200 sf` of dry framing destroys more appraised value (`$300–$400/sf`+) than it saves in marginal framing cost (`~$180–$220/sf`)!**
