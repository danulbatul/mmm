"""
"In this town / In this world" story generator - runs 100% locally on Ollama (no Claude tokens).
Follows FORMAT.md: 4 shapes + the creator's 5 rules.
  A = secret last day        B = rule + loophole
  C = "it was me all along"  D = serial cliffhanger (part 1, ends on a comment poll)

Usage:
  python generate_stories.py --account in-this-town -n 5      # hero, shape, opener from accounts.json
  python generate_stories.py --account the-dome -m qwen3:8b
  python generate_stories.py -n 10 --shape C                   # no account: fresh hero name each time
  python generate_stories.py --opener "In this world" --shape B
  python generate_stories.py --rule "every lie you tell shows up as a bruise on the person you lied to"
  python generate_stories.py --out test_out                    # write somewhere else

Output (in --out, default ./out):
  <id>.json   story + shot list (hud / overlay / pause_before per shot, end_card) -> feed to make_voice.py
  <id>.txt    narration only
  stories.csv one row per story (your tracking sheet)
"""
import argparse, csv, json, random, re, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
USED = HERE / "used_rules.txt"
FORMAT_MD = HERE / "FORMAT.md"
ACCOUNTS = HERE / "accounts.json"
OLLAMA = "http://localhost:11434/api/chat"

# Reusable building blocks - build these ONCE (Blender / Roblox Studio), every story only uses these.
SETS = ["HOUSE_KITCHEN", "HOUSE_LIVING_ROOM", "HOUSE_BEDROOM", "HOUSE_PORCH", "BATHROOM", "STREET", "TOWN_SQUARE",
        "LAKE_DOCK", "SHOP", "SCHOOL_HALL", "SCHOOL_CLASSROOM", "HOSPITAL_ROOM", "FIELD_SUNSET", "NIGHT_SKY",
        "LIGHT_STAIRS"]
CHARACTERS = ["NARRATOR_KID", "NARRATOR_TEEN", "DAD", "MOM", "GRANDPA", "GRANDMA", "SIBLING_KID",
              "STRANGER_KID", "TOWNSPERSON", "VILLAIN", "CROWD", "DOG"]
EXPRESSIONS = ["neutral", "smile", "sad", "crying", "shocked", "laughing", "angry", "scared"]
CAMERAS = ["static", "slow_push_in", "slow_pan", "wide_establishing", "close_up"]
TIMES = ["morning", "day", "sunset", "night", "dawn"]
OPENERS = ["In this town", "In this world", "In our town"]
WORDS_PER_SHOT = 7          # ~2-3 s shots at ~200 words/min

# Rules already used (reference reels + stories made so far) - seeded into used_rules.txt if missing.
SEED_RULES = [
    "the day before you die, your shadow leaves you",
    "everyone has a dial behind their ear that turns off surprises, and it only turns one way",
    "when someone dies, you can still see them in mirrors for seven days",
    "say something angry and it comes true",
    "the air in the dome costs a coin for every ten breaths",
    "on your last day, the birds stop singing near you",
    "you can give someone one of your days by holding their hand at midnight",
    "on your last day, every dog you pass sits down and bows its head",
    "the night before you leave this world, the lake stops echoing your voice",
    "when someone forgets you, you vanish for them",
    "every time you say 'I love you', you get one inch shorter",
]

CREATOR_RULES = """\
RULES FROM THE CHANNEL THESE VIDEOS COPY (with their real view counts):
- HOOK IN 2 SECONDS: the first sentence is {hook_kind}. Never "hello", never a slow set-up.
- SAY THE HERO'S NAME EARLY: people remember a person, not a rule. {hero_line}
- STAKES BY SECOND 15: the person the hero loves most is named within the first ~45 words.
- HIDE THE TWIST IN PLAIN SIGHT: 1-3 small, ordinary-looking details that only make sense afterwards.
  Viewers who catch them feel smart; the rest rewatch. Never explain them at length.
- THE ENDING MUST COST SOMETHING: someone is lost, a price is paid, something can't be undone.
  Their happy endings got 17k-44k views; "I lost my sister forever" got 1.3M. NO fully happy endings."""

SHAPES = {
    "A": {"name": "secret last day", "words": (170, 260), "example": """\
"In this town, the day before you die, your shadow leaves you." Fine print: everyone sees it except you; the rule
is never tell them. Teen narrator sees Dad has no shadow, takes him fishing, Dad lets him drive, hugs too long.
At sunset a kid on the dock points: "Why don't you guys have shadows?" - both were dying, each giving the other
a last day. Ending: they sit on the dock until sunrise and walk into the light together.""", "beats": """\
1. RULE: the first sentence is exactly "{opener}, <one strange rule about life, death or time>." Max 15 words.
2. FINE PRINT: 2-3 short sentences: who can see it, what you must never do. It MUST matter again at the end.
3. TEXTURE: 1-2 specific, slightly funny examples of ordinary townspeople living with the rule.
4. HERO + STAKES: "I'm <name>. I'm <age>." and the loved one the rule seems to hit (dad, mom, grandparent,
   sibling or dog), all within the first ~45 words.
5. THE DAY: the town's convention is to never tell them. The hero gives them one perfect day: 3-5 small,
   specific, tender moments (simple actions, no speeches). Plant 1-2 clues as ordinary details.
6. TWIST: revealed by a small outside detail (a stranger points, a reflection, a sign, a dog). It reframes
   everything: the other person knew too / it was really the hero's day / they were doing it for each other.
7. ENDING: it costs something - someone is gone. The LAST line calls back the rule or a line said earlier.""",
        "end_card": 'a short comment question ("Would you tell them?") or "Rewatch it.\\nWatch <who/what>."'},
    "B": {"name": "rule + loophole", "words": (260, 380), "example": """\
"In this world, everyone can turn off surprises." Fine print: a dial behind your ear, one click = fewer
surprises, and it only turns one way. Texture: Grandma is on 3 clicks so the doorbell doesn't make her jump;
the mailman is on 5 so dogs don't scare him (the dogs find this boring). The hero, 11, loves surprises and
hides notes everywhere. Dad clicks after every bad thing: 7, 8, 9... then 10, and he goes flat - surprises
slide past him, even hugs. The hero notices Dad still listens to the TV weather forecast. Loophole: a surprise
is only something you didn't see coming - so he announces it like a forecast: "Tomorrow at 7, your son will
hug you. Chance of hugs: 100%." Dad hugs back. The dial never comes back. Last line: "No surprises." """, "beats": """\
1. RULE: the first sentence is exactly "{opener}, <one strange rule that applies to everyone>." Max 15 words.
2. FINE PRINT: 2-3 short sentences: what it costs, what can never be undone. It MUST matter again at the end.
3. TEXTURE: 2-3 specific, slightly funny examples of ordinary people living with the rule.
4. HERO + STAKES: "I'm <name>. I'm <age>.", one quirk that pays off later, and the loved one - all within
   the first ~45 words.
5. ESCALATION: the rule slowly takes the loved one. Make the damage COUNTABLE (clicks, inches, days, coins)
   and say the numbers as they change ("Six. Then seven."). The hero tries 2-3 obvious fixes that fail.
6. LOOPHOLE: the hero notices one small, ordinary detail (planted earlier) and finds a clever loophole that
   uses the rule's own fine print against it.
7. ENDING: it works only partly and it COSTS something that never comes back. The LAST line calls back the
   title, the rule, or a line said earlier.""",
        "end_card": 'a short comment question ("What would you trade?") or "Rewatch it.\\nWatch <detail>."'},
    "C": {"name": "it was me all along", "words": (150, 240), "example": """\
"In our town, when someone dies, you can still see them in mirrors for seven days. Then they're gone."
Texture: Grandpa Joe spent his seven days making faces in the car mirrors of everyone he didn't like.
Hero Theo: "My mom died six days ago. She's still in the bathroom mirror." She just puts her hand on the glass
and cries. Clues: she still has the cast on her arm; nobody at school talks to him; Dad sits on his bed in the
dark; he can't read the cards on the flowers - "the handwriting was all weird." Day seven: steam on the mirror,
she writes "I'm sorry I was driving. I love you." - the first thing he could read all week. He looks at his
hand on the glass: he can see the tiles through it. She wasn't in the mirror. He was. Then the steam fades,
and so does he. End card: "Rewatch it. Try to read anything." """, "beats": """\
1. RULE: the first sentence is exactly "{opener}, <one strange rule about death, memory or time>." Max 15 words.
2. FINE PRINT: 1-2 short sentences (how long it lasts, who it affects). It decides the ending.
3. TEXTURE: 1-2 slightly funny examples of townspeople using the rule.
4. HERO + STAKES: "I'm <name>." and the loved one the hero BELIEVES the rule is about, within ~45 words.
5. CLUES: 2-3 ordinary-looking details that are quietly wrong (nobody answers the hero, the hero can't read,
   a parent sits in the dark, someone still wears a cast/bandage, food is never set for the hero).
   Say them plainly and move on - never point at them.
6. FLIP: in the last 2-4 lines one physical detail proves the rule was about the HERO, not the loved one
   (it was me all along).
7. ENDING: the hero fades / leaves / pays the price. Short, quiet last line.""",
        "end_card": '"Rewatch it.\\nTry to <find the clue>." e.g. "Rewatch it.\\nTry to read anything."'},
    "D": {"name": "serial cliffhanger (part 1)", "words": (330, 480), "example": """\
"I was holding my breath to save money when the meterman pushed me on the stomach. You see, our city is sealed
under a glass dome because the air outside is poison, and the company charges you for every breath." Everyone
wears a meter: ten clicks, one coin. Hero "Blue" (he holds his breath until his lips turn blue) raises his little
sister Eva on laundromat money - if anything happens to him, nobody pays for Eva's air. Villain catchphrase:
"Ooh, that's a coin, Blue." The meterman accuses him of cheating his meter; cheaters go in the airlock, a glass
room with a vent to the outside. Public punishment, the villain takes bets, countdown said out loud:
"One minute... Two minutes." He rips off his meter and swings it at the glass - it cracks - "I put everything
I had left into one last swing." CUT. End card: "Run away with Eva or fight back? Tell me in the comments." """,
        "beats": """\
1. ACTION FIRST: the first sentence drops us mid-action: "I was <doing something odd because of the rule>
   when <the villain> <did something to me>." Max 20 words.
2. WORLD: "You see, our <city/school/town> ..." explain the world's rule and its price with concrete numbers
   or signs ("ten clicks, one coin"). 2-4 sentences.
3. HERO + STAKES: the hero's name or nickname and why ("Blue, because..."), and a little sibling who
   depends on the hero - within the first ~45 words.
4. VILLAIN: one villain with a catchphrase he says at least twice.
5. ESCALATION: the hero's way of coping gets him accused; a public punishment; a crowd; a countdown said
   out loud ("One minute. Two minutes."). Plant 1 small detail that will matter in part 2.
6. CUT AT THE PEAK: the last line is mid-action and unresolved (no ending, no explanation).""",
        "end_card": 'a comment poll: "<choice A> or <choice B>?\\nTell me in the comments."'},
}

PROMPT = """Write ONE story script for a viral vertical-video series of 3D animated sad stories.
Shape of this episode: "{shape_name}".

EXAMPLE OF THIS SHAPE (a real hit - do NOT copy its rule, names or events):
{example}

{creator}

FOLLOW THESE BEATS IN ORDER:
{beats}

STYLE: {wmin}-{wmax} words in total. Short, simple, spoken sentences. Plain words. Dialogue in double quotes, max
6 words each. No moral, never "and that's when I learned".
LOGIC: one rule, one hero, one loved one. The rule works the same way from start to end and every event
follows from it. The "rule" field is the same rule as in the story.
Never write counters or labels (like "DAD: 9/10") inside the narration - they go only in "hud".
{rule_line}
NEVER reuse these rules or close variants: {used}
{ideas}
First write the whole story in "narration". Then split exactly that text into {smin}-{smax} SHORT shots of
about 6-9 words each (2-3 seconds; split long sentences at commas). Each shot "line" is the exact narration text
spoken over it; all lines in order = the full story.
- set: one of {sets}
- characters: only from {chars} (can be empty)
- hud: on 3-6 shots, a short on-screen counter that tracks the stakes, e.g. "DAD: 9/10", "2 COINS", "DAY 6 OF 7",
  "7:02 AM". Set it on the shot where the number changes (it stays on screen until changed). Otherwise "".
- overlay (optional, 1-3 in the whole story): big text at a key moment, e.g. "CHANCE OF HUGS: 100%", "2:00".
- pause_before: use it exactly once - 1.0 to 1.6 seconds of silence right before the twist/flip line.

rule: the world's rule in under 15 words.
title: 2-4 words, ideally the last line or the heart of the rule.
end_card: {end_card} Max 2 short lines, separated by \\n.
caption: one short emotional line for the post caption, no hashtags.
hashtags: 5 tags without '#', must include "{tag}", "3danimation", "sadstory".
"""

STOP = set("the a an and or of to in on at by for with from is are be was it its this that you your they their "
           "them when every each one can has have will".split())


def keywords(s):
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 2 and w not in STOP}


def similar(a, b):
    ka, kb = keywords(a), keywords(b)
    return bool(ka and kb) and len(ka & kb) / min(len(ka), len(kb)) >= 0.5


def load_used():
    used = [l.strip() for l in USED.read_text(encoding="utf-8").splitlines() if l.strip()] if USED.exists() else []
    added = [r for r in SEED_RULES if not any(similar(r, u) for u in used)]
    if added:
        used += added
        USED.write_text("\n".join(used) + "\n", encoding="utf-8")
    return used


def load_accounts():
    return json.loads(ACCOUNTS.read_text(encoding="utf-8")) if ACCOUNTS.exists() else {}


def rule_bank(used):
    """Unused rule ideas from FORMAT.md's '## Rule bank' list."""
    if not FORMAT_MD.exists():
        return []
    m = re.search(r"## Rule bank.*?\n(.*?)(?:\n## |\Z)", FORMAT_MD.read_text(encoding="utf-8"), re.S)
    ideas = re.findall(r"^\s*\d+\.\s+(.+)$", m.group(1), re.M) if m else []
    return [i.strip() for i in ideas if not any(similar(i, u) for u in used)]


def shot_range(shape):
    wmin, wmax = SHAPES[shape]["words"]
    return max(8, round(wmin / WORDS_PER_SHOT * 0.7)), round(wmax / WORDS_PER_SHOT * 1.3)


def tag_for(shape, opener):
    if shape == "D" or not opener:
        return "3dstory"
    return opener.lower().replace(" ", "")


def build_prompt(shape, opener, hero=None, age=None, rule="", used=(), bank=()):
    info = SHAPES[shape]
    smin, smax = shot_range(shape)
    if hero:
        hero_line = (f'The hero IS "{hero}"' + (f", age {age}" if age else "")
                     + f'. Say "I\'m {hero}." (or "They call me {hero}.") within the first 15 seconds.')
    else:
        hero_line = 'Give the hero a fresh common first name and say it early ("I\'m <name>. I\'m <age>.").'
    hook_kind = ("an action already happening (mid-scene)" if shape == "D"
                 else f'the strange rule itself, starting with "{opener},"')
    ideas = ("Optional unused rule ideas (pick one or invent a better one): "
             + "; ".join(random.sample(list(bank), min(5, len(bank))))) if bank and not rule else ""
    rule_line = ""
    if rule:
        rule_line = (f'Use this world rule: "{rule}".' if shape == "D" else f'Use this rule: "{opener}, {rule}."')
    return PROMPT.format(
        shape_name=info["name"], example=info["example"],
        creator=CREATOR_RULES.format(hook_kind=hook_kind, hero_line=hero_line),
        beats=info["beats"].format(opener=opener), wmin=info["words"][0], wmax=info["words"][1],
        smin=smin, smax=smax, rule_line=rule_line, used="; ".join(list(used)[-60:]) or "none", ideas=ideas,
        sets=", ".join(SETS), chars=", ".join(CHARACTERS), end_card=info["end_card"], tag=tag_for(shape, opener))


def schema_for(shape):
    smin, smax = shot_range(shape)
    shot = {"type": "object", "properties": {
        "line": {"type": "string"},
        "set": {"type": "string", "enum": SETS},
        "characters": {"type": "array", "items": {"type": "string", "enum": CHARACTERS}},
        "expression": {"type": "string", "enum": EXPRESSIONS},
        "camera": {"type": "string", "enum": CAMERAS},
        "time": {"type": "string", "enum": TIMES},
        "hud": {"type": "string"},                    # required but may be "" -> forces the model to think about it
        "overlay": {"type": "string"},
        "pause_before": {"type": "number"}},
        "required": ["line", "set", "characters", "expression", "camera", "time", "hud"]}
    # maxItems stops small models from looping until the token limit. Do NOT add string maxLength:
    # a big one breaks Ollama's grammar parser, small ones make CPU sampling many times slower.
    return {"type": "object", "properties": {     # order matters: draft story first, then shots
        "rule": {"type": "string"},
        "narration": {"type": "string"},
        "shots": {"type": "array", "items": shot, "minItems": max(6, smin - 4), "maxItems": smax + 4},
        "end_card": {"type": "string"},
        "title": {"type": "string"},
        "caption": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}, "maxItems": 6}},
        "required": ["rule", "narration", "shots", "end_card", "title", "caption", "hashtags"]}


def ask(model, prompt, schema):
    body = {"model": model, "stream": False, "format": schema,
            "messages": [{"role": "user", "content": prompt}],
            "options": {"temperature": 0.8, "num_ctx": 8192, "num_predict": 6144}}
    if model.startswith("gpt-oss"):
        body["think"] = "low"
    elif model.startswith("qwen3"):
        body["think"] = False
    for _ in range(2):
        req = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                resp = json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            if "think" in msg and "think" in body:   # model without thinking support
                body.pop("think")
                continue
            raise RuntimeError(msg)
        m, info = resp["message"], f"done_reason={resp.get('done_reason')}, {resp.get('eval_count')} tokens"
        # qwen3-vl + think=false + format puts the JSON in "thinking" and leaves "content" empty
        text = re.sub(r"<think>.*?</think>", "", m.get("content") or m.get("thinking") or "", flags=re.S)
        i, j = text.find("{"), text.rfind("}")
        if i < 0 or j < i:
            raise RuntimeError(f"no JSON in reply ({info})")
        try:
            return json.loads(text[i:j + 1])
        except json.JSONDecodeError as e:
            raise RuntimeError(f"broken JSON ({info}): {e}")
    raise RuntimeError("ollama request failed")


def clean_shots(shots):
    """Normalise optional fields: hud only where it changes, max 3 overlays, max 2 pauses (0.6-1.6 s)."""
    cur, overlays, pauses = None, 0, []
    for i, sh in enumerate(shots):
        sh["line"] = re.sub(r"\s+", " ", sh["line"]).strip()
        h = sh.pop("hud", None)
        if isinstance(h, str) and h.strip() and h.strip().upper() != cur:
            cur = sh["hud"] = h.strip().upper()[:30]
        o = sh.pop("overlay", None)
        if isinstance(o, str) and o.strip() and overlays < 3:
            sh["overlay"] = o.strip().upper()[:40]
            overlays += 1
        p = sh.pop("pause_before", None)
        if isinstance(p, (int, float)) and p > 0:
            pauses.append((p, i))
    for p, i in sorted(pauses, reverse=True)[:2]:
        shots[i]["pause_before"] = round(min(1.6, max(0.6, float(p))), 2)
    return [sh for sh in shots if sh["line"]]


def clean_end_card(t):
    t = (t or "").replace("\\n", "\n").strip()
    lines = [l.strip() for l in t.splitlines() if l.strip()][:2]
    return "\n".join(l[:60] for l in lines)


def validate(s, shape, used, hero=None):
    n = s["narration"]
    words = len(n.split())
    wmin, wmax = SHAPES[shape]["words"]
    if shape != "D" and not re.match(r'^["\']?in (this|our) (town|world)\b', n, re.I):
        return "doesn't start with 'In this town' / 'In this world' / 'In our town'"
    if not wmin * 0.8 <= words <= wmax * 1.2:
        return f"{words} words (want {wmin}-{wmax})"
    shots = len(s["shots"])
    if not words / WORDS_PER_SHOT * 0.7 <= shots <= words / WORDS_PER_SHOT * 1.3 + 2:
        return f"{shots} shots for {words} words (want ~{round(words / WORDS_PER_SHOT)}, 2-3 s each)"
    if words < 0.85 * len(s.get("draft", n).split()):
        return "shots dropped part of the story"
    if hero and not re.search(rf"\b{re.escape(hero)}\b", " ".join(n.split()[:50]), re.I):
        return f"hero name '{hero}' not said in the first 15 seconds"
    if not s.get("end_card"):
        return "no end_card"
    if any(c in sh.get(k, "") for sh in s["shots"] for k in ("hud", "overlay") for c in "{}"):
        return "hud/overlay contains { or }"
    if any(similar(s["rule"], u) for u in used):
        return f"rule repeats an old one: {s['rule']}"
    return None


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40] or "story"


def write_csv(path, row):
    cols = ["id", "title", "shape", "rule", "words", "shots", "caption", "hashtags",
            "account", "posted", "views_48h", "views_7d", "avg_watch%"]
    rows = []
    if path.exists():                                       # keep old rows, add any new columns
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    rows.append(row)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    accounts = load_accounts()
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=3)
    ap.add_argument("-m", "--model", default="gpt-oss:20b")
    ap.add_argument("--account", default="", choices=[""] + list(accounts),
                    help="use hero / shape / opener from accounts.json")
    ap.add_argument("--shape", default="random", choices=["A", "B", "C", "D", "random"])
    ap.add_argument("--opener", default="random", choices=OPENERS + ["random"])
    ap.add_argument("--rule", default="", help="force a specific rule (first story only)")
    ap.add_argument("--out", default=str(HERE / "out"))
    a = ap.parse_args()

    acc = accounts.get(a.account, {}) if a.account else {}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    used = load_used()
    made = 0
    while made < a.n:
        shape = a.shape if a.shape != "random" else (acc.get("shape") or random.choice("ABCD"))
        if a.opener != "random":
            opener = a.opener
        elif acc.get("opener"):
            opener = acc["opener"]
        elif shape == "C":
            opener = random.choice(OPENERS)
        else:
            opener = random.choice(OPENERS[:2])
        if shape == "D":
            opener = ""
        hero, age = acc.get("hero"), acc.get("age")
        prompt = build_prompt(shape, opener, hero, age, a.rule, used, rule_bank(used))

        story, err, t = None, None, time.time()
        for attempt in range(1, 4):
            try:
                s = ask(a.model, prompt, schema_for(shape))
            except Exception as e:
                err = f"ollama error: {e}"
                print(f"  try {attempt}: {err}")
                continue
            s["draft"] = s["narration"]
            s["shots"] = clean_shots(s["shots"])
            s["narration"] = " ".join(sh["line"] for sh in s["shots"])   # lines are the source of truth
            s["end_card"] = clean_end_card(s.get("end_card"))
            err = validate(s, shape, used, hero)
            if not err:
                story = s
                break
            print(f"  try {attempt}: rejected ({err})")
        if not story:
            print(f"  skipped after 3 tries ({err})")
            made += 1
            continue

        title = story["title"].strip() or "Untitled"
        sid = f"{time.strftime('%Y%m%d-%H%M%S')}-{slug(title)}"
        result = {"title": title, "shape": shape, "opener": opener, "account": a.account or None, "hero": hero,
                  "rule": story["rule"].strip(), "narration": story["narration"], "shots": story["shots"],
                  "end_card": story["end_card"], "caption": story["caption"].strip(),
                  "hashtags": [h.lstrip("#").strip() for h in story["hashtags"]][:5], "model": a.model}
        (out / f"{sid}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        (out / f"{sid}.txt").write_text(result["narration"], encoding="utf-8")
        write_csv(out / "stories.csv", {
            "id": sid, "title": title, "shape": shape, "rule": result["rule"],
            "words": len(result["narration"].split()), "shots": len(result["shots"]),
            "caption": result["caption"], "hashtags": " ".join("#" + h for h in result["hashtags"]),
            "account": a.account})
        used.append(re.sub(r"\s+", " ", result["rule"]))
        USED.write_text("\n".join(used) + "\n", encoding="utf-8")
        made += 1
        print(f"[{made}/{a.n}] {sid}  shape {shape}, {len(result['narration'].split())} words, "
              f"{len(result['shots'])} shots ({time.time() - t:.0f}s)")
        a.rule = ""


if __name__ == "__main__":
    main()
