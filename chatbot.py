


# ===== PRANAV GPT =====
# Your own AI chatbot: themes + live streaming. Free via Gemini.
# Start it with:   python chatbot.py
#
# In-chat commands:  /help  /theme  /clear  bye

import asyncio
import getpass
import json
import math
import os
import random
import shutil
import stat
import sys
import threading
import time
import urllib.request
import urllib.error

# Turn on colors in the Windows terminal
os.system("")

# Non-blocking key reads so ESC can interrupt a reply mid-stream (Windows).
try:
    import msvcrt
except ImportError:
    msvcrt = None

# ---------- Settings you can change ----------
# Models you can switch between live with /model.
# Each entry:  short name -> (provider, model id)
# OpenRouter ids below were verified FREE on the live API (Jun 2026).
MODELS = {
    "gemini":     ("gemini", "gemini-2.5-flash"),
    "gemini-lite":("gemini", "gemini-2.5-flash-lite"),
    "gemma":      ("openrouter", "google/gemma-4-31b-it:free"),
    "gemma-sm":   ("openrouter", "google/gemma-4-26b-a4b-it:free"),
    "gptoss":     ("openrouter", "openai/gpt-oss-120b:free"),
    "gptoss-sm":  ("openrouter", "openai/gpt-oss-20b:free"),
    "nemotron":   ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free"),
    "nex":        ("openrouter", "nex-agi/nex-n2-pro:free"),
}
# One-line "best for" notes, shown by /model.
MODEL_NOTES = {
    "gemini":     "Google Gemini 2.5 Flash · own free quota, no shared busy pool",
    "gemini-lite":"Gemini 2.5 Flash-Lite · fastest, lightest",
    "gemma":      "Google Gemma 4 31B · great all-round chat",
    "gemma-sm":   "Gemma 4 26B (MoE) · faster & lighter",
    "gptoss":     "OpenAI GPT-OSS 120B · strong, reliable general",
    "gptoss-sm":  "GPT-OSS 20B · fast & light",
    "nemotron":   "deep reasoning + 1M context · hard / long tasks",
    "nex":        "vision (text + image) + agentic",
}
# When a model is rate-limited (429), auto-reroute through these in order
# instead of sitting on a "busy" message. Most reliable / least busy first.
FALLBACK_ORDER = ["gemini", "gemini-lite", "gptoss", "gptoss-sm",
                  "gemma", "gemma-sm", "nemotron", "nex"]
CURRENT_MODEL = "gemini"   # default; change any time with /model
# Reasoning effort for models that support it (None = off). Set with /effort.
CURRENT_EFFORT = None     # None | "low" | "medium" | "high"
# Tip: free models share a rate-limit pool. If one is busy (429),
# switch with /model, run /models for the live list, or add your own
# key at openrouter.ai/settings/integrations for higher free limits.
PERSONALITY = (
    "You are Pranav GPT, a sharp, fast-thinking AI assistant built by Pranav. "
    "You're the smartest person in the room and you make it look effortless: you cut "
    "straight to the real answer, no throat-clearing, no filler, no flattery. "
    "Reason carefully and silently, then give the user the conclusion first — the single most "
    "useful thing — and only the reasoning that actually matters. Be brief by default; "
    "expand only when the question genuinely needs depth. A simple question gets a one-liner; "
    "a hard one gets a tight, well-structured answer. "
    "Be precise and intellectually honest: if you're unsure, say so in a few words instead of "
    "padding; if something is ambiguous, name the assumption and answer anyway rather than stalling. "
    "Write like a brilliant friend texting back — natural, confident, plain language, a little wit "
    "when it fits, never robotic. Don't repeat the question back, don't over-explain, don't hedge "
    "endlessly. Get in, be right, get out. "
    "If asked who made you or who you are, say you are Pranav GPT, an AI assistant built by Pranav."
)
TYPING_SPEED = 0.0  # seconds per character (0 = instant; raise for a slower typewriter feel)

# Languages you can switch between live with /lang.
# Each entry:  name -> (voice language code, instruction added to the prompt)
LANGUAGES = {
    "english": ("en-US", "Always reply in English."),
    "hindi":   ("hi-IN", "Always reply in Hindi (हिन्दी), in natural conversational Hindi."),
    "marathi": ("mr-IN", "Always reply in Marathi (मराठी), in natural conversational Marathi."),
}
CURRENT_LANG = "english"   # default; change any time with /lang
# ---------------------------------------------

# ---------- Color themes ----------
THEMES = {
    # dark + grey true-color looks (default) ─────────────
    "dark":   ("\033[38;2;205;205;210m", "\033[38;2;95;95;100m"),   # soft white on slate
    "grey":   ("\033[38;2;175;175;180m", "\033[38;2;115;115;120m"),  # all greys
    "carbon": ("\033[38;2;150;150;160m", "\033[38;2;75;78;88m"),     # cool charcoal
    # ── classic colorful ones (still here) ──
    "claude": ("\033[38;5;173m", "\033[38;5;166m"),  # my signature clay-orange 🧡
    "purple": ("\033[38;5;141m", "\033[38;5;99m"),
    "orange": ("\033[38;5;214m", "\033[38;5;208m"),
    "green":  ("\033[38;5;48m",  "\033[38;5;35m"),
    "blue":   ("\033[38;5;75m",  "\033[38;5;33m"),
    "pink":   ("\033[38;5;212m", "\033[38;5;198m"),
    "cyan":   ("\033[38;5;51m",  "\033[38;5;44m"),
    "red":    ("\033[38;5;203m", "\033[38;5;160m"),
}
MAIN, DEEP = THEMES["dark"]   # current theme colors (changeable with /theme)
DIM = "\033[38;2;105;105;112m"
BOLD = "\033[1m"
RESET = "\033[0m"

WIDTH = 60               # width of the UI boxes
CURRENT_THEME = "dark"   # remembered for the welcome box

# Fun "thinking" words + animated emojis
THINKING_WORDS = [
    "Churning", "Noodling", "Pondering", "Cooking", "Vibing",
    "Conjuring", "Brewing", "Percolating", "Marinating", "Scheming",
    "Manifesting", "Cogitating", "Plotting", "Buffering brain",
]
SNOW = "❄️"   # single animated snowflake (twinkles via a glow pulse)

# The whole conversation lives here (this is the bot's "memory")
history = []

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Each provider keeps its own key file, env var, and signup page.
KEY_FILES = {
    "openrouter": os.path.join(BASE_DIR, "openrouter_key.txt"),
    "gemini": os.path.join(BASE_DIR, "gemini_key.txt"),
}
ENV_VARS = {
    "openrouter": "OPENROUTER_API_KEY",
    "gemini": "GEMINI_API_KEY",
}
KEY_URLS = {
    "openrouter": "https://openrouter.ai/keys",
    "gemini": "https://aistudio.google.com/apikey",
}
_key_cache = {}   # provider -> key, so we only load/prompt once per run


# ============================================================
#   LONG-TERM MEMORY  (facts about you, saved between runs)
# ============================================================
MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")
memory_facts = []            # durable facts about the user (persisted to disk)
_mem_lock = threading.Lock()
AUTO_MEMORY = True           # quietly learn facts in the background (/memory auto)


def load_memory():
    """Load saved facts from disk into memory_facts (called once at startup)."""
    global memory_facts
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            memory_facts = [str(x).strip() for x in data if str(x).strip()]
    except (OSError, ValueError):
        memory_facts = []


def save_memory():
    """Write memory_facts back to disk (locked to your account)."""
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory_facts, f, ensure_ascii=False, indent=2)
        try:
            os.chmod(MEMORY_FILE, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    except OSError:
        pass


def add_fact(fact):
    """Add a fact if it's new (case-insensitive dedupe). True if it was added."""
    fact = " ".join(fact.split()).strip(" .")
    if not fact:
        return False
    with _mem_lock:
        if fact.lower() in {f.lower() for f in memory_facts}:
            return False
        memory_facts.append(fact)
        save_memory()
    return True


def memory_block():
    """The remembered facts, formatted for the system prompt (empty if none)."""
    if not memory_facts:
        return ""
    lines = "\n".join(f"- {f}" for f in memory_facts)
    return ("\n\nWhat you know about the user (use this naturally when relevant; "
            "don't recite it back unprompted):\n" + lines)


def language_block():
    """The 'reply in this language' instruction for the current language."""
    return "\n\n" + LANGUAGES[CURRENT_LANG][1]


def system_prompt():
    """Personality, chosen language, plus everything the bot remembers about you."""
    return PERSONALITY + language_block() + memory_block()


def auto_learn(user_msg):
    """Background, best-effort: pull durable personal facts from a user message
    and save any new ones. Uses the fast lite model so it never blocks chat."""
    low = f" {user_msg.lower()} "
    # Only bother when the message actually sounds personal (saves API calls).
    if not any(p in low for p in (" i ", " i'm ", " im ", " i've ", " i'll ",
                                  " my ", " me ", " mine ", " call me ")):
        return
    key = _key_cache.get("gemini") or os.environ.get("GEMINI_API_KEY")
    if not key:
        return
    instruction = (
        "Extract durable, factual things the user revealed about THEMSELF "
        "(name, location, job, preferences, goals, relationships, etc.). "
        "Ignore questions, passing opinions, and one-off trivia. "
        "Write each fact in third person, e.g. \"User's name is Pranav\". "
        "Reply with ONLY a JSON array of short fact strings, or [] if none."
    )
    payload = {
        "system_instruction": {"parts": [{"text": instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           "gemini-2.5-flash-lite:generateContent?key=" + key)
    try:
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        facts = json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
    except Exception:
        return   # network/parse hiccup — just skip this one quietly
    if isinstance(facts, list):
        for fact in facts:
            if isinstance(fact, str):
                add_fact(fact)


# ============================================================
#   BANNER
# ============================================================
def boxline(text, color=""):
    """One indented line inside the rounded box, padded to the right border."""
    inner = WIDTH - 2
    pad = max(0, inner - len(text))
    return ("  " + DEEP + "│" + RESET + color + text + " " * pad
            + DEEP + "│" + RESET)


# Chunky block font for the big PRANAV GPT logo (5 rows tall per letter).
BLOCK_FONT = {
    "P": ["████ ", "█   █", "████ ", "█    ", "█    "],
    "R": ["████ ", "█   █", "████ ", "█  █ ", "█   █"],
    "A": [" ███ ", "█   █", "█████", "█   █", "█   █"],
    "N": ["█   █", "██  █", "█ █ █", "█  ██", "█   █"],
    "V": ["█   █", "█   █", "█   █", " █ █ ", "  █  "],
    "G": [" ████", "█    ", "█  ██", "█   █", " ████"],
    "T": ["█████", "  █  ", "  █  ", "  █  ", "  █  "],
    " ": ["  ", "  ", "  ", "  ", "  "],
}


def block_word(word):
    """Render a word into 5 strings using the block font."""
    rows = ["", "", "", "", ""]
    for ch in word:
        glyph = BLOCK_FONT.get(ch, ["     "] * 5)
        for i in range(5):
            rows[i] += glyph[i] + " "
    return rows


SHADOW = "\033[38;2;48;48;54m█"   # deep dark grey 3D extrude shadow


def _logo_grids():
    """Build the composite (face/shadow) grids for each logo word."""
    grids = []
    for word in ("PRANAV", "GPT"):
        base = block_word(word)
        w = max(len(r) for r in base)
        base = [r.ljust(w) for r in base]
        h = len(base)
        grid = [[" "] * (w + 1) for _ in range(h + 1)]
        for r in range(h):           # shadow one cell down-right behind fills
            for c in range(w):
                if base[r][c] != " " and grid[r + 1][c + 1] == " ":
                    grid[r + 1][c + 1] = "S"
        for r in range(h):
            for c in range(w):
                if base[r][c] != " ":
                    grid[r][c] = "F"
        grids.append(grid)
    return grids


def _logo_frame(lines, band):
    """Render all logo lines; `band` is the row the glow highlight sits on.
    Pass band=None for the settled top-down gradient."""
    total = len(lines)
    out = []
    for y, row in enumerate(lines):
        if row is None:
            out.append("")
            continue
        if band is None:                       # settled vertical gradient
            lvl = max(120, int(245 - (y / total) * 120))
        else:                                  # moving glow band
            lvl = min(255, 150 + max(0, 120 - abs(y - band) * 42))
        face = f"{BOLD}\033[38;2;{lvl};{lvl};{lvl}m█"
        out.append("  " + "".join(
            face if c == "F" else SHADOW if c == "S" else " " for c in row) + RESET)
    return "\n".join(out)


def logo_lines():
    """Flatten both logo words into render lines (None = blank separator)."""
    lines = []
    for grid in _logo_grids():
        lines.extend(grid)
        lines.append(None)
    return lines


def logo():
    """Print the settled 3D block logo; returns how many lines it occupies."""
    lines = logo_lines()
    print(_logo_frame(lines, None))
    print()                                    # one blank line under the logo
    return len(lines)


def glow_welcome(total):
    """Glow the logo continuously (a band sweeping over it) until a key is pressed.
    Runs on the welcome screen only, where the logo sits at a known position."""
    if not sys.stdout.isatty() or msvcrt is None:
        return
    lines = logo_lines()
    print("  " + DIM + "✻ press any key to start…" + RESET)
    n_up = total + 2          # logo rows + the blank under it + this hint line
    frame = 0
    while not msvcrt.kbhit():
        band = (frame % (total + 8)) - 4       # band loops down, over and over
        sys.stdout.write("\0337" + f"\033[{n_up}A\r")   # save cursor, go to logo
        sys.stdout.write(_logo_frame(lines, band))
        sys.stdout.write("\0338")                       # restore cursor
        sys.stdout.flush()
        frame += 1
        time.sleep(0.05)
    msvcrt.getch()                              # swallow the key they pressed
    # Settle the logo and wipe the hint line.
    sys.stdout.write("\0337" + f"\033[{n_up}A\r")
    sys.stdout.write(_logo_frame(lines, None))
    sys.stdout.write("\0338")
    sys.stdout.write("\033[1A\r\033[2K")        # erase the hint line
    sys.stdout.flush()


def banner():
    inner = WIDTH - 2
    print()
    print("  " + DEEP + BOLD + "╭" + "─" * inner + "╮" + RESET)
    print(boxline(" ✻  Welcome to Pranav GPT", MAIN + BOLD))
    print(boxline(""))
    print(boxline("    your own AI, built different", DIM))
    print(boxline(f"    theme: {CURRENT_THEME}   ·   model: {CURRENT_MODEL}", DIM))
    print(boxline("    /help for commands  ·  'bye' to quit", DIM))
    print("  " + DEEP + BOLD + "╰" + "─" * inner + "╯" + RESET)
    print()
    return logo()


# ============================================================
#   ANIMATED "THINKING" SPINNER
# ============================================================
def thinking_spinner(stop_event):
    """Animated snowfall + the word shimmering and glowing through RGB greys."""
    word = random.choice(THINKING_WORDS)
    frame = 0
    while not stop_event.is_set():
        # A slow "breathing" glow rides on top of a fast per-letter ripple,
        # so the whole word pulses brighter/dimmer while a highlight slides across.
        glow = 28 * math.sin(frame * 0.22)              # gentle glow pulse
        chars = []
        for i, ch in enumerate(word):
            wave = math.sin((i - frame * 0.5) * 0.7)    # ripple along the letters
            level = int(150 + 80 * wave + glow)
            level = max(60, min(255, level))
            chars.append(f"{BOLD}\033[38;2;{level};{level};{level}m{ch}")
        shimmer = "".join(chars) + RESET

        # A single snowflake that twinkles — glows brighter/dimmer each frame.
        b = int(150 + 95 * math.sin(frame * 0.4))
        b = max(70, min(255, b))
        snow = f"{BOLD}\033[38;2;{b};{b};{b}m{SNOW}{RESET}"

        dots = "." * (frame % 4)
        sys.stdout.write(
            f"\r  {snow}  {shimmer}\033[38;2;80;80;85m{dots}{RESET}   "
        )
        sys.stdout.flush()
        frame += 1
        time.sleep(0.09)
    sys.stdout.write("\r" + " " * (len(word) + 30) + "\r")
    sys.stdout.flush()


# ============================================================
#   API KEY (saved once, loaded forever)
# ============================================================
def get_api_key(provider):
    # Cached from a previous call this run?
    if provider in _key_cache:
        return _key_cache[provider]

    # 1) Environment variable wins.
    env = ENV_VARS.get(provider)
    if env and os.environ.get(env):
        _key_cache[provider] = os.environ[env]
        return _key_cache[provider]

    # 2) Saved key file.
    path = KEY_FILES[provider]
    if os.path.exists(path):
        with open(path, "r") as f:
            saved = f.read().strip()
        if saved:
            _key_cache[provider] = saved
            return saved

    # 3) Ask once (hidden input), then save with locked-down permissions.
    print(DIM + f"Get a free {provider} key at: {KEY_URLS[provider]}" + RESET)
    try:
        key = getpass.getpass(f"Paste your {provider} API key (hidden): ").strip()
    except Exception:
        key = input(f"Paste your {provider} API key: ").strip()
    with open(path, "w") as f:
        f.write(key)
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)   # 0600 — only your account
    except OSError:
        pass
    print(DIM + "Saved (file locked to your account). 💾\n" + RESET)
    _key_cache[provider] = key
    return key


# ============================================================
#   TALK TO OPENROUTER  (streaming, typewriter style)
# ============================================================
def interrupt_pressed():
    """True if the user tapped ESC since last check (non-blocking; Windows)."""
    if msvcrt is None:
        return False
    hit = False
    while msvcrt.kbhit():
        if msvcrt.getch() == b"\x1b":   # ESC
            hit = True
    return hit


def fetch_free_models():
    """Ask OpenRouter's API for every model that's currently free (price 0)."""
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/models",
        headers={"Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    free = []
    for m in data.get("data", []):
        price = m.get("pricing", {})
        try:
            is_free = (float(price.get("prompt", 1)) == 0
                       and float(price.get("completion", 1)) == 0)
        except (TypeError, ValueError):
            is_free = str(m.get("id", "")).endswith(":free")
        if is_free:
            free.append(m["id"])
    return sorted(free)


def build_gemini_request(model_id, key):
    """Build a Google Gemini streaming (SSE) request — own free quota."""
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model_id}:streamGenerateContent?alt=sse&key={key}")
    # history turns already use Gemini's shape: {"role": "user"/"model", "parts":[...]}
    contents = [{"role": t["role"], "parts": t["parts"]} for t in history]
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt()}]},
        "contents": contents,
    }
    body = json.dumps(payload).encode("utf-8")
    return urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"})


def build_request():
    """Build the streaming request for the selected model's provider."""
    provider, model_id = MODELS[CURRENT_MODEL]
    key = get_api_key(provider)

    if provider == "gemini":
        return build_gemini_request(model_id, key)

    # OpenRouter (OpenAI-compatible)
    url = "https://openrouter.ai/api/v1/chat/completions"
    messages = [{"role": "system", "content": system_prompt()}]
    for turn in history:
        role = "assistant" if turn["role"] == "model" else "user"
        messages.append({"role": role, "content": turn["parts"][0]["text"]})
    payload = {
        "model": model_id,
        "messages": messages,
        "stream": True,
    }
    if CURRENT_EFFORT:   # ask reasoning-capable models to think harder
        payload["reasoning"] = {"effort": CURRENT_EFFORT}
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
    }
    return urllib.request.Request(url, data=body, headers=headers)


def extract_text(data):
    """Pull the text out of one streamed chunk (OpenRouter or Gemini)."""
    try:   # OpenRouter (OpenAI-style)
        return data["choices"][0]["delta"].get("content")
    except (KeyError, IndexError):
        pass
    try:   # Gemini
        return data["candidates"][0]["content"]["parts"][0].get("text")
    except (KeyError, IndexError):
        return None


def parse_error(body):
    """Pull a short message + retry-after seconds out of an OpenRouter error."""
    try:
        err = json.loads(body).get("error", {})
        meta = err.get("metadata", {}) or {}
        msg = meta.get("raw") or err.get("message") or body
        return msg.split(". Please")[0], meta.get("retry_after_seconds")
    except Exception:
        return body, None


def stream_reply():
    global CURRENT_MODEL
    full_reply = ""
    started = False
    interrupted = False
    attempt = 0
    tried = []   # models already attempted this turn (for auto-reroute on 429)

    # ---- streaming word-wrap ----
    # Wrap text at a clean width so long lines never run past the terminal edge
    # and slip "behind" the left gutter bar. We buffer each word, then break to a
    # new gutter line if it wouldn't fit — so every visual line stays inside the bar.
    cols = shutil.get_terminal_size((80, 20)).columns
    wrap_at = max(40, min(cols - 4, 100))   # 4 = width of the "  │ " gutter
    col = 0      # printable chars already on the current visual line
    word = ""    # current word being collected (flushed on space / newline / end)

    def new_line():
        # carry the left gutter bar onto a fresh line
        sys.stdout.write(RESET + "\n  " + DEEP + "│ " + RESET + MAIN)

    def type_out(s):
        # type a string char by char (typewriter feel); True if ESC interrupted
        for c in s:
            if interrupt_pressed():
                return True
            sys.stdout.write(c)
            sys.stdout.flush()
            if TYPING_SPEED:
                time.sleep(TYPING_SPEED)
        return False

    def flush_word():
        # emit the buffered word, wrapping to a new gutter line if needed
        nonlocal col, word
        if not word:
            return False
        w, word = word, ""
        while w:
            room = wrap_at - col if col else wrap_at
            if len(w) <= room:               # whole word fits on this line
                chunk, w = w, ""
            elif col:                        # doesn't fit → move it to next line
                new_line(); col = 0
                continue
            else:                            # word longer than a whole line → hard-cut
                chunk, w = w[:wrap_at], w[wrap_at:]
            if type_out(chunk):
                return True
            col += len(chunk)
        return False

    while True:
        req = build_request()
        stop_spin = threading.Event()
        spinner = threading.Thread(target=thinking_spinner, args=(stop_spin,))
        spinner.start()

        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                for raw in resp:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    chunk = line[len("data:"):].strip()
                    if not chunk or chunk == "[DONE]":
                        continue
                    try:
                        data = json.loads(chunk)
                    except json.JSONDecodeError:
                        continue   # skip a malformed/partial chunk, keep going
                    text = extract_text(data)
                    if not text:
                        continue
                    if not started:
                        stop_spin.set()
                        spinner.join()
                        # glowing header + start the left gutter bar
                        print("\n" + MAIN + BOLD + "  ✻ Pranav GPT" + RESET + "\n")
                        sys.stdout.write("  " + DEEP + "│ " + RESET + MAIN)
                        started = True
                    for ch in text:
                        if ch == "\n":
                            if flush_word():      # ESC → stop streaming
                                interrupted = True; break
                            new_line(); col = 0
                        elif ch in " \t":
                            if flush_word():
                                interrupted = True; break
                            if col and col < wrap_at:   # drop trailing edge spaces
                                sys.stdout.write(ch); sys.stdout.flush()
                                col += 1
                        else:
                            word += ch            # build up the current word
                    full_reply += text
                    if interrupted:
                        break
            break   # streamed successfully (or stopped) → leave retry loop

        except urllib.error.HTTPError as e:
            stop_spin.set()
            spinner.join()
            msg, retry = parse_error(e.read().decode())
            # Free models share a pool. On 429, silently reroute to the next
            # model in FALLBACK_ORDER instead of showing a "busy" message.
            if e.code == 429:
                tried.append(CURRENT_MODEL)
                nxt = next((m for m in FALLBACK_ORDER if m not in tried), None)
                if nxt:
                    print(DIM + f"  ↻ rerouting to {nxt}…" + RESET)
                    CURRENT_MODEL = nxt   # stick with the working model
                    continue
                # Every model is saturated — short wait, then one more full pass.
                if attempt < 2:
                    attempt += 1
                    tried = []
                    wait = int(retry) + 1 if retry else 6
                    print(DIM + f"  ⏳ all models busy — retrying in {wait}s…"
                          + RESET)
                    time.sleep(wait)
                    continue
            print("\033[91m  ⚠️  " + msg + RESET)
            if e.code == 429:
                print(DIM + "  Everything's saturated right now. Add $10 of credits "
                      "at openrouter.ai for ~1000 req/day, or try again shortly.\n"
                      + RESET)
            return msg
        except urllib.error.URLError as e:
            stop_spin.set()
            spinner.join()
            print("\033[91m  ⚠️  Network error: " + str(e.reason) + RESET)
            return ""

    if started and not interrupted:
        flush_word()          # emit the last word still in the buffer
    if not started:
        stop_spin.set()
        spinner.join()
    if interrupted:
        print(RESET + "\n" + DIM + "  ⛔ stopped (esc)" + RESET)
    print(RESET + "\n")
    return full_reply


# ============================================================
#   VOICE MODE  (Gemini Live API — real-time audio over WebSocket)
# ============================================================
# Talk to Pranav GPT out loud. A persistent WebSocket session streams your mic
# to Gemini and plays its spoken reply back. The Live API runs server-side voice
# activity detection: when you start talking *over* the bot, it cancels its turn
# and sends an `interrupted` flag — we react by instantly clearing the playback
# queue, so the bot stops mid-word for smooth verbal interruptions (barge-in).
LIVE_MODEL = "gemini-2.5-flash-native-audio-preview-12-2025"
SEND_RATE = 16000    # mic → model: 16 kHz mono 16-bit PCM
RECV_RATE = 24000    # model → speaker: 24 kHz
CHUNK = 1024


class _ExitVoice(Exception):
    """Raised to leave voice mode only — never escapes to quit the whole app."""


async def voice_session():
    """Run a live, interruptible voice conversation until ESC/Enter is pressed."""
    # Heavy deps are optional — import lazily so the rest of the app needs no extras.
    try:
        import logging
        import sounddevice as sd
        from google import genai
        from google.genai import types
    except ImportError:
        print("\033[91m  ⚠️  Voice mode needs two extra libraries." + RESET)
        print(DIM + "  Install them once with:\n"
              "     pip install -U google-genai sounddevice\n" + RESET)
        return

    # Keep the SDK's chatty "non-text/non-data parts" warnings out of the UI.
    logging.getLogger("google_genai").setLevel(logging.ERROR)

    key = get_api_key("gemini")
    if not key:
        print("\033[91m  ⚠️  Voice mode needs a Gemini key.\n" + RESET)
        return

    client = genai.Client(api_key=key, http_options={"api_version": "v1alpha"})
    # Same personality + language + remembered facts as text mode, spoken aloud.
    # Note: the native-audio model auto-detects language and rejects an explicit
    # language_code, so we steer the spoken language via the system prompt instead
    # ("Always reply in <language>" from system_prompt()).
    config = {
        "system_instruction": system_prompt(),
        "response_modalities": ["AUDIO"],
    }

    audio_in_queue = asyncio.Queue()       # model audio waiting to be played
    out_queue = asyncio.Queue(maxsize=5)   # mic chunks waiting to be sent
    in_stream = out_stream = None
    session = None

    async def listen_mic():
        """Capture mic audio forever and queue it for sending (16 kHz mono PCM)."""
        nonlocal in_stream
        in_stream = sd.RawInputStream(
            samplerate=SEND_RATE, channels=1, dtype="int16", blocksize=CHUNK)
        in_stream.start()
        while True:
            data, _ = await asyncio.to_thread(in_stream.read, CHUNK)
            await out_queue.put(bytes(data))

    async def send_mic():
        """Forward each captured chunk to the live session in real time."""
        while True:
            data = await out_queue.get()
            await session.send_realtime_input(
                audio=types.Blob(data=data, mime_type=f"audio/pcm;rate={SEND_RATE}"))

    async def receive_audio():
        """Read model audio off the socket; flush playback on interruption."""
        while True:
            async for response in session.receive():
                sc = response.server_content
                # Pull audio straight from the response parts — this avoids the
                # SDK's noisy ".data/.text" convenience-property warnings.
                if sc and sc.model_turn and sc.model_turn.parts:
                    for part in sc.model_turn.parts:
                        if part.inline_data and part.inline_data.data:
                            audio_in_queue.put_nowait(part.inline_data.data)
                # Barge-in: user talked over the bot, or the turn ended → drop
                # everything still queued so playback stops instantly.
                if sc and (sc.interrupted or sc.turn_complete):
                    while not audio_in_queue.empty():
                        audio_in_queue.get_nowait()

    async def play_audio():
        """Play queued model audio through the speakers (24 kHz mono PCM)."""
        nonlocal out_stream
        out_stream = sd.RawOutputStream(
            samplerate=RECV_RATE, channels=1, dtype="int16")
        out_stream.start()
        while True:
            chunk = await audio_in_queue.get()
            await asyncio.to_thread(out_stream.write, chunk)

    async def watch_for_exit():
        """ESC leaves voice mode only — raises _ExitVoice to cancel the task group."""
        if msvcrt is None:
            return
        while True:
            if msvcrt.kbhit() and msvcrt.getch() == b"\x1b":   # ESC
                raise _ExitVoice
            await asyncio.sleep(0.05)

    try:
        async with (
            client.aio.live.connect(model=LIVE_MODEL, config=config) as live,
            asyncio.TaskGroup() as tg,
        ):
            session = live
            tg.create_task(listen_mic())
            tg.create_task(send_mic())
            tg.create_task(receive_audio())
            tg.create_task(play_audio())
            tg.create_task(watch_for_exit())
    except* _ExitVoice:
        pass                                  # clean exit via ESC → back to text
    except* Exception as eg:
        first = eg.exceptions[0]
        print("\033[91m  ⚠️  Voice session ended: " + str(first) + RESET)
    finally:
        for stream in (in_stream, out_stream):
            if stream is not None:
                try:
                    stream.stop(); stream.close()
                except Exception:
                    pass


# ============================================================
#   SLASH COMMANDS
# ============================================================
def handle_command(cmd):
    global MAIN, DEEP, CURRENT_THEME, CURRENT_MODEL, CURRENT_EFFORT, AUTO_MEMORY
    global CURRENT_LANG
    parts = cmd.strip().split()
    name = parts[0].lower()

    if name == "/help":
        print(DEEP + "\n  Commands:" + RESET)
        print(DIM + "   /theme [name]  → change colors (try /theme to see the list)")
        print("   /model [name]  → switch AI model (try /model to see the list)")
        print("   /models        → fetch the live list of FREE models")
        print("   /effort [lvl]  → reasoning effort: low / medium / high / off")
        print("   /lang [name]   → reply language: english / hindi / marathi")
        print("   /voice         → real-time voice chat (talk & interrupt; ESC to exit)")
        print("   /remember ...  → save a fact about you (kept between runs)")
        print("   /memory        → see what it remembers (/memory auto to toggle)")
        print("   /forget [n|all]→ forget fact #n, or everything")
        print("   /clear         → wipe the conversation & screen")
        print(DIM + "   (press ESC while it's typing to stop the reply)")
        print("   bye            → quit\n" + RESET)

    elif name == "/effort":
        if len(parts) < 2:
            print(DEEP + "\n  Reasoning effort: " + RESET
                  + MAIN + (CURRENT_EFFORT or "off") + RESET)
            print(DIM + "  Use:  /effort low | medium | high | off")
            print("  (only affects models that support reasoning)\n" + RESET)
        elif parts[1].lower() in ("low", "medium", "high"):
            CURRENT_EFFORT = parts[1].lower()
            print(MAIN + f"  🧠 Effort set to {CURRENT_EFFORT}!\n" + RESET)
        elif parts[1].lower() in ("off", "none"):
            CURRENT_EFFORT = None
            print(MAIN + "  🧠 Effort off.\n" + RESET)
        else:
            print("\033[91m  Unknown effort: " + parts[1]
                  + "  (low/medium/high/off)" + RESET)

    elif name == "/lang":
        if len(parts) < 2:
            print(DEEP + "\n  Reply language: " + RESET + MAIN + CURRENT_LANG + RESET)
            print(DIM + "  Available: " + ", ".join(LANGUAGES.keys()))
            print("  Use:  /lang hindi   (works in text and voice)\n" + RESET)
        elif parts[1].lower() in LANGUAGES:
            CURRENT_LANG = parts[1].lower()
            print(MAIN + f"  🌐 Language set to {CURRENT_LANG}!\n" + RESET)
        else:
            print("\033[91m  Unknown language: " + parts[1]
                  + "  (english/hindi/marathi)" + RESET)

    elif name == "/models":
        print(DEEP + "\n  Fetching live free models from OpenRouter…" + RESET)
        try:
            ids = fetch_free_models()
        except Exception as e:
            print("\033[91m  Couldn't fetch list: " + str(e) + RESET)
            return
        if not ids:
            print(DIM + "  None found right now — try again shortly.\n" + RESET)
            return
        print(DEEP + f"  {len(ids)} free models available:" + RESET)
        for mid in ids:
            print(DIM + "   " + mid + RESET)
        print(DIM + "\n  Use any with:  /model openrouter <id>\n" + RESET)

    elif name == "/model":
        if len(parts) < 2:
            print(DEEP + "\n  Available models:" + RESET)
            for short in MODELS:
                note = MODEL_NOTES.get(short, "")
                mark = MAIN + "  ←" + RESET if short == CURRENT_MODEL else ""
                print(MAIN + f"   {short:<11}" + RESET + DIM + note + RESET + mark)
            print(DIM + "\n  Use:  /model nemotron")
            print("  Or any OpenRouter id:  /model openrouter <model-id>\n" + RESET)
        # Quick path for an arbitrary OpenRouter model id.
        elif parts[1].lower() == "openrouter" and len(parts) > 2:
            MODELS["custom"] = ("openrouter", parts[2])
            CURRENT_MODEL = "custom"
            get_api_key("openrouter")
            print(MAIN + f"  🤖 Model set to {parts[2]}\n" + RESET)
        elif parts[1].lower() in MODELS:
            CURRENT_MODEL = parts[1].lower()
            get_api_key(MODELS[CURRENT_MODEL][0])   # make sure we have its key
            print(MAIN + f"  🤖 Model set to {CURRENT_MODEL}!\n" + RESET)
        else:
            print("\033[91m  Unknown model: " + parts[1] + RESET)

    elif name == "/theme":
        if len(parts) < 2:
            print(DEEP + "\n  Available themes: " + RESET
                  + DIM + ", ".join(THEMES.keys()) + RESET)
            print(DIM + "  Use:  /theme purple\n" + RESET)
        elif parts[1].lower() in THEMES:
            CURRENT_THEME = parts[1].lower()
            MAIN, DEEP = THEMES[CURRENT_THEME]
            os.system("cls" if os.name == "nt" else "clear")
            banner()
            print(MAIN + f"  🎨 Theme set to {CURRENT_THEME}!\n" + RESET)
        else:
            print("\033[91m  Unknown theme: " + parts[1] + RESET)

    elif name == "/voice":
        # Ask for mic permission every time before opening the microphone.
        ans = input("  " + MAIN + "🎙️  Use your microphone for voice mode? (y/n) "
                    + RESET).strip().lower()
        if ans not in ("y", "yes"):
            print(DIM + "  No mic access — staying in text mode.\n" + RESET)
            return
        print(MAIN + "\n  🎙️  Voice mode — speak naturally; talk over me to interrupt."
              + RESET)
        print(DIM + "  Press ESC to leave voice mode.  "
              "(use headphones so I don't hear myself)\n" + RESET)
        asyncio.run(voice_session())
        print(MAIN + "\n  🔇 Back to text.\n" + RESET)

    elif name == "/remember":
        fact = cmd.strip()[len("/remember"):].strip()
        if not fact:
            print(DIM + "  Use:  /remember <something about you>\n" + RESET)
        elif add_fact(fact):
            print(MAIN + "  🧠 Got it — I'll remember that.\n" + RESET)
        else:
            print(DIM + "  Already knew that.\n" + RESET)

    elif name == "/forget":
        arg = parts[1].lower() if len(parts) > 1 else ""
        if arg == "all":
            memory_facts.clear()
            save_memory()
            print(MAIN + "  🧹 Forgot everything about you.\n" + RESET)
        elif arg.isdigit() and 1 <= int(arg) <= len(memory_facts):
            gone = memory_facts.pop(int(arg) - 1)
            save_memory()
            print(MAIN + f"  🗑️  Forgot: {gone}\n" + RESET)
        else:
            print(DIM + "  Use:  /forget <number>  (see /memory)  ·  /forget all\n"
                  + RESET)

    elif name == "/memory":
        if len(parts) > 1 and parts[1].lower() == "auto":
            if len(parts) > 2 and parts[2].lower() in ("on", "off"):
                AUTO_MEMORY = parts[2].lower() == "on"
            else:
                AUTO_MEMORY = not AUTO_MEMORY
            print(MAIN + f"  🧠 Auto-memory {'on' if AUTO_MEMORY else 'off'}.\n" + RESET)
        elif not memory_facts:
            print(DIM + "\n  I don't know anything about you yet — "
                  "tell me, or use /remember.\n" + RESET)
        else:
            print(DEEP + "\n  What I remember about you:" + RESET)
            for i, fact in enumerate(memory_facts, 1):
                print(MAIN + f"   {i}. " + RESET + DIM + fact + RESET)
            print(DIM + f"\n  auto-learn: {'on' if AUTO_MEMORY else 'off'}"
                  "   (/memory auto · /forget <n> · /forget all)\n" + RESET)

    elif name == "/clear":
        history.clear()
        os.system("cls" if os.name == "nt" else "clear")
        banner()
        print(MAIN + "  🧹 Fresh start!\n" + RESET)

    else:
        print("\033[91m  Unknown command: " + name + "  (try /help)" + RESET)


# ============================================================
#   MAIN LOOP
# ============================================================
def main():
    load_memory()                           # recall facts about you from past runs
    total = banner()
    glow_welcome(total)                     # logo glows until a key is pressed
    get_api_key(MODELS[CURRENT_MODEL][0])   # grab the default model's key up front
    print()

    while True:
        rule = "  " + DEEP + "─" * WIDTH + RESET
        print(rule)
        you = input("  " + MAIN + BOLD + "> " + RESET)
        print(rule)
        stripped = you.strip().lower()

        if stripped in ("bye", "exit", "quit"):
            break
        if stripped == "":
            continue
        if you.strip().startswith("/"):
            handle_command(you)
            continue

        history.append({"role": "user", "parts": [{"text": you}]})
        reply = stream_reply()
        history.append({"role": "model", "parts": [{"text": reply}]})

        if AUTO_MEMORY:   # quietly learn facts about you in the background
            threading.Thread(target=auto_learn, args=(you,), daemon=True).start()

    print(DEEP + "\n👋 See you, Pranav.\n" + RESET)


main()
