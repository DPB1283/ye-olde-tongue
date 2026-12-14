#!/usr/bin/env python3
"""
Ye Olde Tongue - turneth thy modern babble into gloriously daft medieval speech.

    medieval                     interactive mode (type, get medieval back)
    medieval how are you bro     translate the words after the command
    medieval -l 5 hello there    1 light, 2 normal, 3 thick (default), 4 ye olde, 5 unhinged
    echo hi | medieval           translate piped text
    medieval --insult            hurl a random insult
    medieval --stats             count the word bank

The word bank lives in the bank/ folder next to this file. Every .txt in there is
loaded, so add thine own lines like:   pizza = flatbread of the Italians | cheese-wheel
"""
import argparse
import os
import random
import re
import subprocess
import sys
from pathlib import Path

from . import __version__

HERE = Path(__file__).resolve().parent
BANK_DIR = HERE / "bank"
REPO = "DPB1283/ye-olde-tongue"  # where --update downloads from
DOWNLOAD_URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"

# ---------------------------------------------------------------- bank loading


def load_bank():
    words, phrases, sections = {}, {}, {}
    for path in sorted(BANK_DIR.glob("*.txt")):
        section = None
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip().lower()
                sections.setdefault(section, [])
                continue
            if section:
                sections[section].append(line)
                continue
            if "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = " ".join(key.strip().lower().replace("’", "'").split())
            opts = [o.strip() for o in val.split("|") if o.strip()]
            if not key or not opts:
                continue
            parts = key.split(" ")
            target, k = (words, parts[0]) if len(parts) == 1 else (phrases, tuple(parts))
            bucket = target.setdefault(k, [])
            for o in opts:
                if o not in bucket:
                    bucket.append(o)
    return words, phrases, sections


WORDS, PHRASES, SECTIONS = load_bank()
MAX_PHRASE = max((len(k) for k in PHRASES), default=1)

# ---------------------------------------------------------------- grammar bits

# Verb forms after "thou"
THOU_CONJ = {
    "are": "art", "is": "art", "am": "art", "were": "wert", "was": "wast",
    "have": "hast", "has": "hast", "hath": "hast", "had": "hadst",
    "do": "dost", "does": "dost", "doth": "dost", "did": "didst",
    "will": "wilt", "shall": "shalt", "can": "canst", "cannot": "canst not",
    "could": "couldst", "would": "wouldst", "should": "shouldst",
    "may": "mayest", "might": "mightest", "must": "must",
    "say": "sayest", "says": "sayest", "saith": "sayest", "said": "saidst",
    "spake": "spakest", "know": "knowest", "wot": "wottest", "go": "goest",
    "be": "art",
}
# Irregular -eth forms (he/she/it)
ETH_IRREGULAR = {"say": "saith", "have": "hath", "do": "doth", "be": "is", "go": "goeth"}

BASE_VERBS = set("""
want desire crave wish need require like fancy favour love adore cherish hate loathe
despise abhor know think reckon deem suppose believe trow understand comprehend ken
see behold espy look gaze watch observe hear hearken listen say speak proclaim tell
talk converse prattle go venture journey come run flee walk wander stroll eat dine sup
feast drink quaff imbibe sleep slumber play frolic work labour toil make fashion forge
craft take seize give bestow grant get fetch procure obtain find discover help aid
succour try attempt endeavour start begin commence stop cease halt desist call summon
ask inquire beseech smell reek stink feel seem live dwell abide sing carol dance caper
laugh chortle cry weep wail fight duel brawl win triumph prevail lose kill slay smite
die perish read peruse write pen scribe learn glean teach instruct remember recall
forget hope pray care mean matter use wield employ buy purchase sell peddle hawk pay
bring carry bear hold clutch keep leave depart stay tarry wait bide hide conceal sit
stand fall tumble rise jump leap spring fly swim ride drive cook clean scrub scour
wash bathe wear don cheat swindle deceive lie swear vow promise agree concur argue
quarrel bicker squabble complain grumble lament bemoan worry fret change alter move
show reveal choose pick select decide resolve open close break shatter fix mend repair
build raise destroy steal pilfer filch purloin kiss embrace marry wed woo trust enjoy
relish delight suck rule reign shine hurt kick strike throw hurl fling catch snare
push shove pull haul grab snatch touch follow lead send dispatch return arrive smile
grin jest jape yell bellow scream shriek shout annoy vex irk bother trouble deserve
owe own possess happen belong serve obey wonder ponder stare glare beg tempt eat
wallop thrash trounce vanquish assail charge defend guard rescue deliver save build
hasten tremble shiver rejoice mourn grieve forgive pardon curse bless anger
""".split())

VOCATIVE = set("""
idiot idiots fool fools moron jerk loser dummy nerd clown weirdo creep coward liar freak
genius legend monster punk bastard asshole dork goober noob dweeb fiend villain thief
little big stupid dumb filthy dirty ugly sweet beautiful lucky lazy absolute utter
silly crazy beautiful handsome gorgeous magnificent glorious brave poor scoundrel rascal
knave peasant donkey pig rat snake toad cheater traitor baby boy girl kid kids
""".split())

# extra verbs listed under [verbs] in any bank file also get -est / -eth endings
BASE_VERBS |= {w.lower() for line in SECTIONS.get("verbs", []) for w in line.split()}

ADVERB_SKIP = {"really", "also", "still", "never", "always", "truly", "just", "even",
               "verily", "ever", "e'er", "ne'er", "oft", "surely", "only", "but", "not",
               "too", "so", "all", "both", "nevermore", "evermore", "actually",
               "honestly", "seriously", "literally", "totally", "definitely", "certainly",
               "probably", "maybe", "usually", "sometimes", "often", "basically", "kinda",
               "lowkey", "highkey", "absolutely", "completely", "sure", "forever"}

AUX = {"are", "were", "was", "is", "am", "have", "has", "had", "do", "does", "did",
       "will", "would", "can", "could", "shall", "should", "may", "might", "must",
       "don't", "dont", "doesn't", "didn't", "didnt", "can't", "cant", "won't", "wont",
       "wouldn't", "couldn't", "shouldn't", "aren't", "arent", "weren't", "haven't",
       "isn't", "wasn't", "gonna", "wanna", "gotta"}
CLAUSE_START = {"and", "but", "or", "so", "if", "when", "whenever", "while", "because",
                "cause", "cuz", "that", "then", "unless", "until", "till", "as", "where",
                "why", "how", "what", "who", "since", "though", "although", "once",
                "whether", "which", "now", "well", "oh", "hey", "yo", "ok", "okay",
                "yes", "no", "yeah", "please", "maybe", "also", "plus"}
PREPS = {"to", "for", "with", "at", "from", "about", "of", "by", "on", "in", "without",
         "against", "toward", "towards", "like", "than", "upon", "unto", "behind",
         "beside", "near", "around", "into", "onto", "over", "under", "after", "before",
         "beyond", "through", "past", "love", "hate", "miss", "see", "tell", "told",
         "thank", "know", "need", "want", "trust", "help", "call", "ask", "hear",
         "show", "give", "bring", "meet", "kill", "beat", "hit", "got", "get", "let",
         "make", "made", "saw", "heard", "found", "find", "took", "take", "pay", "owe"}

TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*|\s+|.", re.S)
VOWEL_START = re.compile(r"^[aeiouAEIOU]")
NOT_VOWEL_SOUND = re.compile(r"^(uni|use|usu|eu|one|once|ewe|uk|ur)", re.I)


def is_word(tok):
    return bool(tok) and (tok[0].isalnum())


# two-syllable verbs stressed at the end also double: thou expellest, he forgetteth
DOUBLE_END = set("""expel compel repel propel dispel admit commit permit submit omit emit
forget beget begin regret prefer refer confer defer occur recur incur deter equip
patrol control rebel upset outwit befit abet quit""".split())


def double_last(w):
    """chop -> chopp-, run -> runn-, but not jump, eat, look, fix, play."""
    if w in DOUBLE_END:
        return True
    m = re.fullmatch(r"([^aeiou]*)([aeiou])([^aeiouwxy])", w)
    return bool(m) and len(w) >= 3 and (m.group(1) != "" or len(w) == 3) \
        and not re.search(r"[aeiou]{2}", w)


def est(w):
    lw = w.lower()
    if lw in THOU_CONJ:
        return THOU_CONJ[lw]
    if lw.endswith("e"):
        return w + "st"
    if len(lw) > 1 and lw.endswith("y") and lw[-2] not in "aeiou":
        return w[:-1] + "iest"
    if double_last(lw):
        return w + w[-1] + "est"
    return w + "est"


def eth(w):
    lw = w.lower()
    if lw in ETH_IRREGULAR:
        return ETH_IRREGULAR[lw]
    if lw.endswith("ee"):
        return w + "th"
    if lw.endswith("e"):
        return w[:-1] + "eth"
    if len(lw) > 1 and lw.endswith("y") and lw[-2] not in "aeiou":
        return w[:-1] + "ieth"
    if double_last(lw):
        return w + w[-1] + "eth"
    return w + "eth"


def pluralize(w):
    lw = w.lower()
    if lw.endswith(("s", "x", "z", "ch", "sh")):
        return w if lw.endswith("s") else w + "es"
    if len(lw) > 1 and lw.endswith("y") and lw[-2] not in "aeiou":
        return w[:-1] + "ies"
    return w + "s"


def pluralize_phrase(rep):
    if " of " in rep:
        head, _, tail = rep.partition(" of ")
        parts = head.split(" ")
        parts[-1] = pluralize(parts[-1])
        return " ".join(parts) + " of " + tail
    parts = rep.split(" ")
    parts[-1] = pluralize(parts[-1])
    return " ".join(parts)


def conj_first(rep, fn):
    parts = rep.split(" ", 1)
    parts[0] = fn(parts[0])
    return " ".join(parts)


SHOUTING = False  # set per translation: is the whole input in caps?


def match_case(orig, rep):
    if not rep:
        return rep
    # a leading article is never capitalised mid-sentence (fix_caps handles sentence starts)
    rep = re.sub(r"^(The|A|An|Ye) (?=\w)", lambda m: m.group(1).lower() + " ", rep)
    letters = [c for c in orig if c.isalpha()]
    if len(letters) > 1 and all(c.isupper() for c in letters) and SHOUTING:
        return rep.upper()
    if orig[:1].isupper():
        # "Texas" -> "the Kingdom of Great Hats": keep the article small
        m = re.match(r"(the|a|an|ye) ([A-Za-z])", rep)
        if m:
            k = m.start(2)
            return rep[:k] + rep[k].upper() + rep[k + 1:]
        for i, c in enumerate(rep):
            if c.isalpha():
                return rep[:i] + c.upper() + rep[i + 1:]
    return rep


# ---------------------------------------------------------------- translation


LEVEL_NAMES = {1: "light", 2: "normal", 3: "thick", 4: "ye olde", 5: "unhinged"}
# per level: chance to skip an option that is just the original word,
# opener / closer / exclaim chances, insult-closer chance, mid-sentence interjection chance
LEVELS = {
    1: dict(avoid=0.0, open=0.0, close=0.0, excl=0.0, insult=0.0, mid=0.0),
    2: dict(avoid=0.6, open=0.25, close=0.25, excl=0.25, insult=0.0, mid=0.0),
    3: dict(avoid=0.95, open=0.45, close=0.4, excl=0.4, insult=0.1, mid=0.1),
    4: dict(avoid=1.0, open=0.65, close=0.55, excl=0.5, insult=0.2, mid=0.3),
    5: dict(avoid=1.0, open=0.95, close=0.85, excl=0.8, insult=0.5, mid=0.6),
}
PAST_IRREGULAR = {
    "smite": "smote", "slay": "slew", "speak": "spake", "take": "took", "give": "gave",
    "go": "went", "see": "saw", "bear": "bore", "behold": "beheld", "flee": "fled",
    "hold": "held", "bring": "brought", "buy": "bought", "fight": "fought", "think": "thought",
    "make": "made", "get": "got", "run": "ran", "eat": "ate", "drink": "drank", "sing": "sang",
    "swim": "swam", "write": "wrote", "ride": "rode", "fly": "flew", "wear": "wore",
    "break": "broke", "steal": "stole", "forsake": "forsook", "strike": "struck", "sit": "sat",
    "stand": "stood", "win": "won", "lose": "lost", "find": "found", "tell": "told",
    "say": "said", "know": "knew", "grow": "grew", "throw": "threw", "come": "came",
    "begin": "began", "do": "did", "have": "had", "keep": "kept", "sleep": "slept",
    "weep": "wept", "creep": "crept", "seek": "sought", "teach": "taught", "catch": "caught",
    "fall": "fell", "feel": "felt", "leave": "left", "lead": "led", "meet": "met",
    "send": "sent", "spend": "spent", "build": "built", "dig": "dug", "hide": "hid",
    "bite": "bit", "shake": "shook", "wake": "woke", "rise": "rose", "drive": "drove",
    "cleave": "clove", "sup": "supped", "quaff": "quaffed",
}
# words the ye-olde speller leaves alone
OLDE_SKIP = set("""the and for but not nor yet with from into onto upon unto this that than then
them they their there these those what when where which while who whom whose will shall
would could should must have hath hast had his her its our art thou thee thy thine ye
are was were been being did does doth dost not was say said""".split())


def ing(w):
    lw = w.lower()
    if lw.endswith("ie"):
        return w[:-2] + "ying"
    if lw.endswith("e") and not lw.endswith(("ee", "ye", "oe")):
        return w[:-1] + "ing"
    if double_last(lw):
        return w + w[-1] + "ing"
    return w + "ing"


def past(w):
    lw = w.lower()
    if lw in PAST_IRREGULAR:
        return PAST_IRREGULAR[lw]
    if lw.endswith("e"):
        return w + "d"
    if len(lw) > 1 and lw.endswith("y") and lw[-2] not in "aeiou":
        return w[:-1] + "ied"
    if double_last(lw):
        return w + w[-1] + "ed"
    return w + "ed"


def olde_spell(w):
    """shop -> shoppe, old -> olde, magic -> magick, called -> call'd."""
    lw = w.lower()
    if lw.endswith("ic") and len(lw) > 4:
        return w + "k"
    if lw.endswith(("ness", "less")) and len(lw) > 6:
        return w + "e"  # darknesse, uselesse
    if lw.endswith("ful") and len(lw) > 5:
        return w + "l"  # carefull
    if re.fullmatch(r"[a-z]{2,}[^aeiouy]y", lw) and len(lw) >= 4:
        return w[:-1] + "ie"  # very -> verie, happy -> happie
    if re.fullmatch(r"[a-z]+[^aeiou]ed", lw) and len(lw) > 5 and not lw.endswith(("eed", "ied")):
        return w[:-2] + "'d"
    if re.fullmatch(r"[^aeiou]*[aeiou][bdgklmnprt]", lw) and 3 <= len(lw) <= 4:
        return w + w[-1] + "e"  # shop -> shoppe, fun -> funne
    if re.fullmatch(r"[a-z]*[aeiou](ld|nd|rld|wn|rk|st)", lw) and len(lw) <= 6:
        return w + "e"  # old -> olde, land -> lande, town -> towne
    return w


class Translator:
    def __init__(self, level=3, rng=None):
        self.level = level
        self.rng = rng or random.Random()
        self.verbs = set(BASE_VERBS)
        for v in BASE_VERBS:
            for opt in WORDS.get(v, []):
                self.verbs.add(opt.split(" ")[0].lower())

    def pick(self, opts, orig=None):
        """Random option; at higher levels skip the one that is just the original word."""
        if orig is not None and len(opts) > 1:
            alts = [o for o in opts if o.lower() != orig.lower()]
            if alts and self.rng.random() < LEVELS[self.level]["avoid"]:
                return self.rng.choice(alts)
        return self.rng.choice(opts)

    # --- single words
    def lookup(self, low):
        if low in WORDS:
            return self.pick(WORDS[low], low)
        if "-" in low:  # know-it-all is a key; otherwise translate the pieces
            parts = [self.lookup(p) or p for p in low.split("-")]
            joined = "-".join(parts)
            return joined if joined != low else None
        if low.endswith("'s") and low[:-2] in WORDS:  # dad's -> father's
            return self.pick(WORDS[low[:-2]], low[:-2]) + "'s"
        cands = []  # hates -> hate before hat, goes -> go, flies -> fly
        if low.endswith("s") and not low.endswith(("ss", "us", "is")) and len(low) > 3:
            cands.append(low[:-1])
        if low.endswith("es") and len(low) > 3:
            cands.append(low[:-2])
        if low.endswith("ies") and len(low) > 4:
            cands.append(low[:-3] + "y")
        for stem in cands:
            if stem in BASE_VERBS:  # he wants -> he desireth
                rep = self.pick(WORDS[stem], stem) if stem in WORDS else stem
                return conj_first(rep, eth)
        for stem in cands:
            if stem in WORDS:  # cars -> horseless carriages
                return pluralize_phrase(self.pick(WORDS[stem], stem))
        # -ing / -ed forms of known verbs: scrubbing -> scouring, wandered -> roamed
        for suffix, fn in (("ing", ing), ("ed", past)):
            if low.endswith(suffix) and len(low) > len(suffix) + 2:
                base = low[:-len(suffix)]
                stems = [base, base + "e"]
                if len(base) > 2 and base[-1] == base[-2]:
                    stems.append(base[:-1])  # stopped -> stop
                if suffix == "ed" and base.endswith("i"):
                    stems.append(base[:-1] + "y")  # tried -> try
                for stem in stems:
                    if stem in BASE_VERBS and stem in WORDS:
                        return conj_first(self.pick(WORDS[stem], stem), fn)
        if low == "the" and self.rng.random() < {4: 0.3, 5: 0.5}.get(self.level, 0):
            return "ye"
        return None

    def you_form(self, prev, prevprev, nxt):
        """Pick thou / thee for 'you'. Returns (word, inverted_aux)."""
        if prev in AUX and (prevprev is None or prevprev in CLAUSE_START):
            return "thou", True  # are you -> art thou
        if nxt in VOCATIVE:
            return "thou", False  # you idiot -> thou clotpole
        if nxt in AUX or nxt in self.verbs:
            return "thou", False  # you are / you want
        if prev in PREPS:
            return "thee", False
        if nxt is None and prev in {"and", "or"}:
            return "thee", False
        if prev is None or prev in CLAUSE_START:
            return "thou", False
        return "thee", False

    @staticmethod
    def phrase_at(tokens, i, max_size=None):
        """Longest phrase starting at token i: (key, size, word_indexes, is_plural) or None."""
        n = len(tokens)
        idxs = [i]
        k = i + 1
        while k < n and len(idxs) < MAX_PHRASE:
            if tokens[k].isspace():
                k += 1
            elif is_word(tokens[k]):
                idxs.append(k)
                k += 1
            else:
                break
        top = min(len(idxs), max_size or len(idxs))
        for size in range(top, 1, -1):
            key = tuple(tokens[x].lower() for x in idxs[:size])
            if key in PHRASES:
                return key, size, idxs, False
            last, head = key[-1], key[:-1]
            for singular in ((last[:-3] + "y") if last.endswith("ies") else None,
                             last[:-1] if last.endswith("s") and not last.endswith("ss") else None,
                             last[:-2] if last.endswith("es") else None):
                if singular and head + (singular,) in PHRASES:
                    return head + (singular,), size, idxs, True
        return None

    def translate_words(self, text):
        tokens = TOKEN_RE.findall(text.replace("’", "'").replace("‘", "'"))
        out = []  # list of [text, is_word]
        last_word_idx = None
        thou_pending = False
        i, n = 0, len(tokens)

        def word_at(start, step):
            """Next/prev original word in this clause (stops at punctuation)."""
            j = start
            while 0 <= j < n:
                t = tokens[j]
                if is_word(t):
                    return t.lower()
                if not t.isspace():
                    return None
                j += step
            return None

        while i < n:
            tok = tokens[i]
            if not is_word(tok):
                out.append([tok, False])
                if not tok.isspace():
                    thou_pending = False
                i += 1
                continue

            rep, j = None, i + 1
            found = self.phrase_at(tokens, i)
            if found:
                key, size, idxs, plural = found
                # a later phrase that reaches further wins: "I passed out" -> "passed out"
                for pos in range(1, size):
                    other = self.phrase_at(tokens, idxs[pos])
                    if other and other[1] >= size and other[2][other[1] - 1] > idxs[size - 1]:
                        found = self.phrase_at(tokens, i, max_size=pos)
                        break
            if found:
                key, size, idxs, plural = found
                rep = self.pick(PHRASES[key], " ".join(key))
                if plural:
                    rep = pluralize_phrase(rep)
                j = idxs[size - 1] + 1

            low = tok.lower()
            new_pending = False
            if rep is None:
                if low in ("you", "u", "ya"):
                    prev = word_at(i - 1, -1)
                    prevprev = None
                    if prev is not None:
                        # find the word before prev
                        p = i - 1
                        while p >= 0 and not is_word(tokens[p]):
                            p -= 1
                        prevprev = word_at(p - 1, -1)
                    nxt = word_at(i + 1, 1)
                    if low == "ya" and nxt is None:
                        rep = "ye"
                    else:
                        rep, inverted = self.you_form(prev, prevprev, nxt)
                        if inverted and last_word_idx is not None:
                            prev_out = out[last_word_idx][0]
                            words_ = prev_out.split(" ")
                            conj = THOU_CONJ.get(words_[-1].lower())
                            if conj:
                                words_[-1] = match_case(words_[-1], conj)
                                out[last_word_idx][0] = " ".join(words_)
                        elif rep == "thou":
                            new_pending = True
                elif low in ("your", "ur", "yer"):
                    rep = "thy"
                elif low == "yours":
                    rep = "thine"
                elif low == "yourself":
                    rep = "thyself"
                elif low == "yourselves":
                    rep = "yourselves"
                else:
                    rep = self.lookup(low)
                if rep is None:
                    rep = tok
                elif rep != tok:
                    rep = match_case(tok, rep)
            else:
                rep = match_case(tok, rep)

            # conjugate the verb that follows "thou"
            if thou_pending:
                first = rep.split(" ")[0].lower()
                if first in ADVERB_SKIP or low in ADVERB_SKIP:
                    new_pending = True
                elif first in THOU_CONJ or first in self.verbs:
                    rep = conj_first(rep, lambda w: match_case(w, est(w.lower())))

            if rep.split(" ")[-1].lower() == "thou" and j > i + 1:
                new_pending = False  # phrase already handled agreement
            thou_pending = new_pending
            out.append([rep, True])
            last_word_idx = len(out) - 1
            i = j

        return "".join(t for t, _ in out)

    # --- clean-up passes
    @staticmethod
    def fix_articles(text):
        """thy apple -> thine apple, my eyes -> mine eyes, a orange -> an orange."""
        def vowel_sound(w):
            return bool(VOWEL_START.match(w)) and not NOT_VOWEL_SOUND.match(w)

        def fix(m):
            word, space, nxt = m.group(1), m.group(2), m.group(3)
            lw = word.lower()
            new = lw
            if lw == "thy" and vowel_sound(nxt):
                new = "thine"
            elif lw == "my" and vowel_sound(nxt):
                new = "mine"
            elif lw == "a" and vowel_sound(nxt):
                new = "an"
            elif lw == "an" and nxt[:1].isalpha() and not vowel_sound(nxt) \
                    and not nxt.lower().startswith("h"):
                new = "a"
            return (match_case(word, new) if new != lw else word) + space + nxt

        text = re.sub(r"\b(the|an?|my|thy|thine|mine|his|her|their|our|this|that|ye|some|any|every|each|no|these|those)(\s+)the\s+",
                      r"\1\2", text, flags=re.I)
        text = re.sub(r"\b(the|an?|my|thy|thine|mine|his|her|their|our|ye)(\s+)an?\s+",
                      r"\1\2", text, flags=re.I)
        return re.sub(r"\b(thy|my|an?)(\s+)([A-Za-z]+)", fix, text, flags=re.I)

    @staticmethod
    def fix_caps(text):
        text = re.sub(r"\bi\b(?!')", "I", text)
        text = re.sub(r"\bi'", "I'", text)

        def up(m):
            return m.group(1) + m.group(2).upper()

        text = re.sub(r"^(\W*?)([a-z])", up, text)
        text = re.sub(r"([.!?]\s+['\"(]*)([a-z])", up, text)
        return text

    def old_grammar(self, text):
        """Level 3+: I do not know -> I know not, thou dost not care -> thou carest not."""
        if self.level < 3:
            return text

        def plain(m):
            subj, verb = m.group(1), m.group(2)
            return f"{subj} {verb} not" if verb.lower() in self.verbs else m.group(0)

        def thou(m):
            verb = m.group(2)
            return f"{m.group(1)} {est(verb)} not" if verb.lower() in self.verbs else m.group(0)

        def third(m):
            verb = m.group(2)
            return f"{m.group(1)} {eth(verb)} not" if verb.lower() in self.verbs else m.group(0)

        text = re.sub(r"\b(I|we|they|ye|We|They|Ye) do not ([a-z]+)\b", plain, text)
        text = re.sub(r"\b([Tt]hou) dost not ([a-z]+)\b", thou, text)
        text = re.sub(r"\b([Hh]e|[Ss]he|[Ii]t) (?:doth|does) not ([a-z]+)\b", third, text)
        return text

    def olde_spelling(self, text):
        """Level 4+: sprinkle ye olde spellings (shoppe, olde, magick, call'd)."""
        chance = {4: 0.45, 5: 0.75}.get(self.level, 0)
        if not chance:
            return text

        def spell(m):
            w = m.group(0)
            if w.lower() in OLDE_SKIP or (w[0].isupper() and m.start() > 0) \
                    or self.rng.random() >= chance:
                return w
            return olde_spell(w)

        return re.sub(r"(?<!['-])\b[A-Za-z]+\b(?!['-])", spell, text)

    def flourish(self, text):
        if self.level <= 1:
            return text
        cfg = LEVELS[self.level]
        p_open, p_close, p_excl = cfg["open"], cfg["close"], cfg["excl"]
        mids = SECTIONS.get("interjections", [])
        stage = SECTIONS.get("stage", [])
        openers = SECTIONS.get("openers", [])
        q_openers = SECTIONS.get("question_openers", []) or openers
        closers = SECTIONS.get("closers", [])
        q_closers = SECTIONS.get("question_closers", []) or closers
        exclaims = SECTIONS.get("exclaims", [])

        def do_sentence(s):
            if not re.search(r"[A-Za-z]", s):
                return s
            m = re.match(r"^(.*?)([.!?]*)$", s, re.S)
            body, punct = m.group(1), m.group(2)
            if len(re.findall(r"[A-Za-z']+", body)) < 3 and self.level < 5:
                return s  # leave short bits like "Hey guys!" alone
            question = "?" in punct
            # mid-sentence "verily" after the first comma
            if mids and ", " in body and self.rng.random() < cfg["mid"]:
                k = body.index(", ")
                body = body[:k] + ", " + self.pick(mids) + "," + body[k + 1:]
            if self.rng.random() < p_close:
                if not question and self.rng.random() < cfg["insult"]:
                    body = body + ", thou " + make_insult(self.rng, bare=True)
                else:
                    pool = q_closers if question else closers
                    if pool:
                        body = body + ", " + self.pick(pool)
            if self.rng.random() < p_open:
                pool = q_openers if question else openers
                if pool:
                    op = self.pick(pool)
                    first = re.match(r"\W*(\w+)", body)
                    if op.endswith(",") and first and first.group(1) != "I" \
                            and not first.group(1).isupper():
                        k = first.start(1)
                        body = body[:k] + body[k].lower() + body[k + 1:]
                    body = op + " " + body
            out = body + punct
            if "!" in punct and exclaims and self.rng.random() < p_excl:
                out += " " + self.pick(exclaims)
            if self.level >= 5 and stage and self.rng.random() < 0.3:
                out += " " + self.pick(stage)
            return out

        lines = []
        for line in text.split("\n"):
            parts = re.split(r"(?<=[.!?])(\s+)", line)
            lines.append("".join(do_sentence(p) if not p.isspace() else p for p in parts))
        return "\n".join(lines)

    def translate(self, text):
        global SHOUTING
        letters = [c for c in text if c.isalpha()]
        SHOUTING = len(letters) > 3 and sum(c.isupper() for c in letters) > 0.7 * len(letters)
        text = self.translate_words(text)
        text = self.old_grammar(text)
        text = self.olde_spelling(text)
        text = self.flourish(text)
        text = self.fix_articles(text)
        text = self.fix_caps(text)
        return text


def make_insult(rng=random, bare=False):
    a = rng.choice(SECTIONS.get("insult_adj1", ["scurvy"]))
    b = rng.choice(SECTIONS.get("insult_adj2", ["clay-brained"]))
    c = rng.choice(SECTIONS.get("insult_nouns", ["knave"]))
    core = f"{a} {b} {c}"
    return core if bare else f"Thou {core}!"


# ---------------------------------------------------------------- CLI

GOLD, DIM, BOLD, RESET = "\033[38;5;178m", "\033[2m", "\033[1m", "\033[0m"


def use_color():
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name == "nt":
        os.system("")  # wakes up ANSI colour support in the Windows console
    return True


def copy_to_clipboard(text):
    try:
        if os.name == "nt":
            subprocess.run(["clip"], input=text.encode("utf-16"), check=True)
        elif sys.platform == "darwin":
            subprocess.run(["pbcopy"], input=text.encode(), check=True)
        else:
            subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode(), check=True)
        return True
    except Exception:
        return False


BANNER = r"""
   __   __      ___  _     _       _____
   \ \ / /___  / _ \| | __| | ___ |_   _|__  _ __   __ _ _   _  ___
    \ V // _ \| | | | |/ _` |/ _ \  | |/ _ \| '_ \ / _` | | | |/ _ \
     | ||  __/| |_| | | (_| |  __/  | | (_) | | | | (_| | |_| |  __/
     |_| \___| \___/|_|\__,_|\___|  |_|\___/|_| |_|\__, |\__,_|\___|
                                                    |___/
"""

HELP_LINES = """  Speak, and I shall make thee sound most medieval.
  :1 to :5   change level (now {lvl})       :insult   hurl an insult
  :copy      auto-copy to clipboard ({cp})   :q        quit (or Ctrl+C)"""


def interactive(level, auto_copy, color):
    g, d, b, r = (GOLD, DIM, BOLD, RESET) if color else ("", "", "", "")
    print(g + BANNER + r)
    print(d + HELP_LINES.format(lvl=level, cp="on" if auto_copy else "off") + r + "\n")
    tr = Translator(level)
    while True:
        try:
            line = input(f"{b}Thou{r} {d}>{r} ")
        except (EOFError, KeyboardInterrupt):
            print(f"\n{g}Fare thee well, good traveller!{r}")
            return
        cmd = line.strip().lower()
        if not cmd:
            continue
        if cmd in (":q", ":quit", ":exit"):
            print(f"{g}Fare thee well, good traveller!{r}")
            return
        if cmd in (":1", ":2", ":3", ":4", ":5"):
            tr.level = int(cmd[1])
            print(f"{d}  Level set to {tr.level} ({LEVEL_NAMES[tr.level]}).{r}")
            continue
        if cmd == ":copy":
            auto_copy = not auto_copy
            print(f"{d}  Auto-copy {'on' if auto_copy else 'off'}.{r}")
            continue
        if cmd in (":insult", ":i"):
            result = make_insult(tr.rng)
        elif cmd in (":help", ":h", ":?"):
            print(d + HELP_LINES.format(lvl=tr.level, cp="on" if auto_copy else "off") + r)
            continue
        else:
            result = tr.translate(line)
        print(f"{g}  {result}{r}")
        if auto_copy and copy_to_clipboard(result):
            print(f"{d}  (copied){r}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(
        prog="medieval",
        description="Turn modern text into silly medieval speech. "
                    "Run with no words for interactive mode.")
    ap.add_argument("text", nargs="*", help="words to translate")
    ap.add_argument("-l", "--level", type=int, choices=[1, 2, 3, 4, 5], default=3,
                    help="1 light, 2 normal, 3 thick (default), 4 ye olde, 5 unhinged")
    ap.add_argument("-c", "--copy", action="store_true", help="also copy the result to the clipboard")
    ap.add_argument("-n", "--times", type=int, default=1, help="give this many different versions")
    ap.add_argument("--insult", action="store_true", help="generate a random insult")
    ap.add_argument("--stats", action="store_true", help="show how big the word bank is")
    ap.add_argument("--update", action="store_true", help="download the newest version and words")
    ap.add_argument("--version", action="version", version=f"ye-olde-tongue {__version__}")
    ap.add_argument("--seed", type=int, help=argparse.SUPPRESS)
    args = ap.parse_args()

    color = use_color()
    rng = random.Random(args.seed)

    if args.update:
        if (HERE.parent / "pyproject.toml").exists() and (HERE.parent / ".git").exists():
            print("This copy runs from a git checkout, so it is already thy live code.")
            print(f"To get others' changes: git -C \"{HERE.parent}\" pull")
            return
        print("Summoning the newest scrolls from the ether...")
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "--quiet",
               "--disable-pip-version-check", DOWNLOAD_URL]
        code = subprocess.call(cmd)
        print("Huzzah! Thou hast the newest version." if code == 0
              else "Alas, the update failed. Try: " + " ".join(cmd))
        sys.exit(code)

    if args.stats:
        opts = sum(len(v) for v in WORDS.values()) + sum(len(v) for v in PHRASES.values())
        extra = sum(len(v) for v in SECTIONS.values())
        print(f"Words:            {len(WORDS)}")
        print(f"Phrases:          {len(PHRASES)}")
        print(f"Total entries:    {len(WORDS) + len(PHRASES)}")
        print(f"Medieval options: {opts}")
        print(f"Flourishes/insult bits: {extra}")
        print(f"Bank folder:      {BANK_DIR}")
        return

    results = []
    if args.insult:
        results = [make_insult(rng) for _ in range(max(1, args.times))]
    else:
        text = " ".join(args.text)
        if not text and not sys.stdin.isatty():
            text = sys.stdin.read().rstrip("\n")
        if not text:
            interactive(args.level, args.copy, color)
            return
        tr = Translator(args.level, rng)
        results = [tr.translate(text) for _ in range(max(1, args.times))]

    for r in results:
        print(f"{GOLD}{r}{RESET}" if color else r)
    if args.copy and copy_to_clipboard("\n".join(results)):
        print(f"{DIM}(copied to clipboard){RESET}" if color else "(copied to clipboard)")


if __name__ == "__main__":
    main()
