"""Transparent recommendation rules for MBA360.

Every career interest maps to a list of required skills. Each skill carries a
priority (1 = most important), a focus area and the concrete action suggested
when the student has not yet shown enough evidence. Edit this file to change
the advice - there is no hidden model.
"""

FOCUS_AREAS = ["Finance", "Marketing", "Operations", "Analytics", "Leadership", "Communication"]
ACTIVITY_TYPES = ["course", "project", "certificate", "event", "practice"]

# Evidence weight per activity type (completed activities only).
TYPE_WEIGHT = {"course": 2, "project": 2, "certificate": 2, "event": 1, "practice": 1}
# Score thresholds -> skill level.
LEVELS = [(4, "Proficient"), (2, "Developing"), (0.01, "Beginner")]
COVERED_SCORE = 2          # score needed for a skill to count as "covered"
AREA_TARGET_SCORE = 8      # score at which a focus area shows 100%

def _s(name, area, priority, kind, action):
    return {"skill": name, "area": area, "priority": priority, "kind": kind, "action": action}

UNIVERSAL = [
    _s("Leadership", "Leadership", 6, "event", "Join a case competition or lead a team project"),
    _s("Communication", "Communication", 7, "practice", "Present a short analysis to peers and collect feedback"),
]

RULES = {
    "Finance": [
        _s("Financial Accounting", "Finance", 5, "course", "Complete a financial accounting module"),
        _s("Financial Modelling", "Finance", 1, "course", "Complete a financial modelling module"),
        _s("Valuation", "Finance", 2, "project", "Build a valuation mini-project"),
        _s("Excel & Power BI", "Analytics", 3, "practice", "Practise Excel / Power BI with a finance dataset"),
        _s("Industry Exposure", "Finance", 4, "event", "Attend a finance industry session"),
    ],
    "Marketing": [
        _s("Marketing Fundamentals", "Marketing", 5, "course", "Complete a marketing strategy module"),
        _s("Market Research", "Marketing", 1, "project", "Run a small customer survey and summarise the findings"),
        _s("Digital Marketing", "Marketing", 2, "course", "Finish a digital marketing certification"),
        _s("Consumer Analytics", "Analytics", 3, "practice", "Analyse a campaign dataset in Excel / Power BI"),
        _s("Industry Exposure", "Marketing", 4, "event", "Attend a marketing industry session"),
    ],
    "Operations": [
        _s("Operations Management", "Operations", 5, "course", "Complete an operations management module"),
        _s("Supply Chain", "Operations", 1, "course", "Complete a supply chain analytics module"),
        _s("Process Improvement", "Operations", 2, "project", "Map and improve a real process (Lean mini-project)"),
        _s("Excel & Power BI", "Analytics", 3, "practice", "Build an inventory dashboard in Excel / Power BI"),
        _s("Industry Exposure", "Operations", 4, "event", "Attend an operations industry session"),
    ],
    "Analytics": [
        _s("Statistics", "Analytics", 5, "course", "Complete a statistics refresher"),
        _s("SQL", "Analytics", 1, "course", "Complete a SQL module and practise joins"),
        _s("Python", "Analytics", 2, "course", "Complete a Python for data analysis course"),
        _s("Data Visualisation", "Analytics", 3, "project", "Publish a dashboard project"),
        _s("Industry Exposure", "Analytics", 4, "event", "Attend an analytics industry session"),
    ],
}

INTERESTS = list(RULES.keys())

def required_skills(interest):
    return RULES.get(interest, []) + UNIVERSAL

def all_skill_names():
    names = []
    for lst in list(RULES.values()) + [UNIVERSAL]:
        for r in lst:
            if r["skill"] not in names:
                names.append(r["skill"])
    return names

def score_to_level(score):
    for threshold, label in LEVELS:
        if score >= threshold:
            return label
    return "None"

def skill_scores(activities):
    """activities: iterable of Activity rows (only completed ones count as evidence)."""
    scores = {}
    for a in activities:
        if a.status != "completed" or not a.skill:
            continue
        scores[a.skill] = scores.get(a.skill, 0) + TYPE_WEIGHT.get(a.type, 1)
    return scores

def roadmap(interest, activities):
    """Return per-skill rows with level, covered flag and the suggested action."""
    scores = skill_scores(activities)
    rows = []
    for r in required_skills(interest):
        sc = scores.get(r["skill"], 0)
        rows.append({**r, "score": sc, "level": score_to_level(sc), "covered": sc >= COVERED_SCORE})
    rows.sort(key=lambda x: x["priority"])
    return rows

def wellbeing_actions(stats):
    """stats: dict from wellbeing_stats(). Returns list of (title, reason)."""
    out = []
    if stats["count"] == 0:
        out.append(("Log at least two well-being check-ins each week", "No check-ins recorded this month."))
        return out
    if stats["avg_sleep"] is not None and stats["avg_sleep"] < 7:
        out.append(("Set a sleep routine: aim for 7+ hours", f"Average sleep is {stats['avg_sleep']:.1f} h."))
    if stats["avg_stress"] is not None and stats["avg_stress"] >= 3.5:
        out.append(("Schedule a weekly stress reset (walk, break or talk to someone)", f"Average stress is {stats['avg_stress']:.1f}/5."))
    if stats["exercise_per_week"] < 90:
        out.append(("Add three short activity sessions this week", f"About {stats['exercise_per_week']:.0f} min of exercise per week."))
    if not out:
        out.append(("Keep your current well-being routine", "Sleep, stress and activity look sustainable."))
    return out
