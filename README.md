# Dream Home Architect

**Design your dream home from anywhere in the world — no architecture or computer skills needed.**

Just give this link to **Antigravity**, and it will set itself up automatically, ask you a few friendly questions about your land and lifestyle, draw real to-scale floor plans and pictures of your house, check everything with 3 virtual experts (Engineer, Architect, and Local Builder), and give you honest construction cost numbers.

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

## What This Skill Does (5 Simple Steps)

1. **Step 1 — Get to Know Your Land & Lifestyle:** Learns your location, climate, sunlight, local building rules, who will live in the home (including single-story or aging-in-place needs), and your target budget before drawing anything.
2. **Step 2 — 3 Completely Different Home Concepts:** Creates **3 distinct house layouts** with real to-scale floor plans and exterior renderings so you can compare looks, sunlight, and room flow side by side.
3. **Step 3 — Fine-Tune Your Favorite Layout + Spin It in 3D:** Adjusts room sizes, kitchen/living flow, porches/decks, accessibility, and storage until it feels like home — plus generates an **interactive 3D model you can spin around in your browser** (toggle the roof or upper floor off to look inside every room, and slide the sun from morning to sunset!) and a stacked structural & plumbing check sheet.
4. **Step 4 — Automated Math Check + 3-Expert Reality Check:** Runs an automated reachability & door-clash validator, then reviews your drawings and measurements through 3 independent specialist lenses:
   - **Engineer & Code Reviewer** (structure, height limits, electrical capacity, stairs, bathroom clearances)
   - **Architect & Everyday Living Critic** (sunlight, wind/rain comfort, quiet bedrooms, aging-in-place safety)
   - **Honest Local Builder & Cost Estimator** (real local construction cost, permits, contingency, and smart ways to save money without sacrificing comfort)
5. **Step 5 — Final Master Plan Package (Ready for Your Local Architect):** Applies your chosen improvements, verifies every drawing, and hands you a complete package — **2D floor plans, interactive 3D browser viewer, real AutoCAD `.dxf` CAD files, Room/Window/Door Schedules, and an honest budget summary** ready for licensed local architects, engineers, and builders.

---

## Contents
```text
dream-home-architect/
├── SKILL.md                                     # Core 5-phase agent workflow
├── README.md                                    # 1-step setup guide (humans + AI auto-install)
├── references/
│   ├── intake-questionnaire.md                  # Phase 1 site, zoning & lifestyle intake
│   ├── design-and-ve-playbook.md                # Universal structural, MEP, acoustic & cost-saving rules
│   └── three-specialist-audit-prompts.md        # Phase 4 parallel 3-specialist audit prompts
└── scripts/
    ├── floorplan_kit.py                         # Reusable Python to-scale 2D floor plan & overlay toolkit
    └── home_engine.py                           # Automated validator + Interactive 3D HTML + CAD DXF + Schedules
```

> **Important Note:** Floor plans, engineering checks, and cost estimates created with this skill are conceptual planning tools to help you make smart decisions early. Final permit drawings, structural calculations, and foundation plans should always be reviewed and stamped by licensed local professionals in your area.
