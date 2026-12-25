# Dream Home Architect (v3.0)

**Design your dream home from anywhere in the world — no architecture or computer skills needed.**

Just give this link to **Antigravity**, and it will set itself up automatically, ask you a few friendly questions about your land and lifestyle, draw real to-scale floor plans, build an **interactive 3D model you can spin around**, generate accurate photorealistic pictures of your house, stress-test everything with a **full team of virtual engineering, architecture, code, and cost-cutting specialists**, export real AutoCAD `.dxf` files, and hand you a clean permit- and contractor-ready design package.

---

## Easiest Way to Use (Just Copy & Paste!)

Open a new chat in **Antigravity** and paste this exact message:

> **Please install the Dream Home Architect skill from `https://github.com/richardm82/dream-home-architect` and help me design my dream home. Please walk me through it step by step in plain English.**

That's it! Antigravity will install the skill automatically and start asking you simple questions one step at a time.

---

## Instructions for AI Agents (Antigravity Auto-Install)

When a user pastes this repository URL and asks to install or use this skill, **do everything automatically — never ask the user to run terminal commands or copy files manually**:

1. Clone this repository into a temporary folder (or directly into the global skills folder):
   ```bash
   git clone https://github.com/richardm82/dream-home-architect.git /tmp/dream-home-architect
   ```
2. Install the skill so it stays available in future conversations:
   - **If `save_skill` tool is available:** call `save_skill(skill_dir="/tmp/dream-home-architect", overwrite=true)`.
   - **Otherwise (local workspace/desktop):** copy `/tmp/dream-home-architect` to `~/.gemini/config/skills/dream-home-architect` (or `.agents/skills/dream-home-architect`).
3. Ensure Python `matplotlib` and `numpy` are available (install quietly if missing: `pip install matplotlib numpy`).
4. Read `SKILL.md` in full, greet the user warmly in plain everyday language, and begin **Phase 1** by asking just **2–3 short, easy questions** (where the home will be, rough lot size or address if known, and who will be living there).

---

## What This Skill Does (6 Simple Steps)

1. **Step 1 — Get to Know Your Land & Lifestyle:** Learns your location, climate, sunlight, local building rules, who will live in the home (including single-story or aging-in-place needs), and your target budget before drawing anything.
2. **Step 2 — 3 Completely Different Home Concepts:** Creates **3 distinct house layouts** with real to-scale floor plans and exterior renderings so you can compare looks, sunlight, and room flow side by side.
3. **Step 3 — Fine-Tune Your Favorite Layout + Spin It in 3D:** Adjusts room sizes, kitchen/living flow, porches/decks, accessibility, and storage until it feels like home — plus generates an **interactive 3D model you can spin around in your browser** (toggle the roof or upper floor off to look inside every room, and slide the sun from morning to sunset!) backed by automated code & clearance math checks.
4. **Step 4 — Multi-Specialist Virtual Engineering & Sign-Off Audits:** Independently stress-tests your drawings with a parallel team of virtual experts (Structural, Zoning/Height, Site Civil, Fire/Code, Electrical/Plumbing/Solar, Climate Durability, Livability, Accessibility, Acoustics, ADU/Rental ROI, and CAD QA) — followed by a **4-specialist Final Sign-Off check** after fixes to guarantee zero hidden door-swing, beam, or drainage clashes.
5. **Step 5 — Brutally Honest 5-Specialist Cost-Cutting (Value Engineering) Audit:** Breaks down realistic local contractor costs trade by trade and gives you a clear menu of smart ways to cut **\$100k–\$300k+ of hidden contractor bloat** (like eliminating unnecessary steel beams, extra roofing trades, and marked-up sitework) *without* shrinking your home or hurting resale value.
6. **Step 6 — Accurate Renderings, AutoCAD `.dxf` Files & Clean Bidding Pack:** Generates visually verified, geometry-accurate exterior and interior pictures of your exact home, exports clean layered AutoCAD `.dxf` files and Room/Window/Door Schedules, verifies zero private financial info leaks into external files, and creates a printable design pack ready for your local licensed architect, engineer, and contractors.

---

## Contents
```text
dream-home-architect/
├── SKILL.md                                     # Core 6-phase multi-agent workflow (v3.0)
├── README.md                                    # 1-step setup guide (humans + AI auto-install)
├── references/
│   ├── intake-questionnaire.md                  # Phase 1 site, zoning & lifestyle intake
│   ├── multi-agent-audit-system.md              # Phase 4 & 5 multi-agent forensic, sign-off & 5-agent VE prompts
│   ├── three-specialist-audit-prompts.md        # Fast 3-specialist audit prompts (remodels / quick pass)
│   └── design-and-ve-playbook.md                # Universal structural, envelope, MEP, CAD & VE rules (v3.0)
└── scripts/
    ├── floorplan_kit.py                         # Reusable Python to-scale 2D floor plan & overlay toolkit
    └── home_engine.py                           # Automated validator + Interactive 3D HTML + CAD DXF + Schedules
```

> **Important Note:** Floor plans, 3D models, CAD files, engineering checks, and cost estimates created with this skill are conceptual planning tools to help you make smart decisions early. Final permit drawings, structural calculations, energy compliance, and foundation plans should always be reviewed and stamped by licensed local professionals in your area.
