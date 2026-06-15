import json
import re
from pathlib import Path
from difflib import SequenceMatcher


ROOT = Path(__file__).parent

MAP = json.loads(
    (
        ROOT /
        "pulse_mapping.json"
    ).read_text(
        encoding="utf8"
    )
)

VOCAB = set(MAP)

# =====================
# CONTRACTION
# =====================

CONTRACTION = {

"im":[
"i",
"am"
],

"ive":[
"i",
"have"
],

"ill":[
"i",
"will"
],

"id":[
"i",
"would"
],

"youre":[
"you",
"are"
],

"theyre":[
"they",
"are"
],

"cant":[
"can",
"not"
],

"wont":[
"will",
"not"
],

"dont":[
"do",
"not"
]

}

# =====================
# SPEECH
# =====================

def speech(tokens):

    if "thank" in tokens:

        return {

            "type":
            "gratitude"

        }

    if (

        "not"

        in tokens

        and

        "tired"

        in tokens

    ):

        return {

            "type":

            "positive"

        }

    if (

        len(tokens)

        >= 2

        and

        tokens[0]

        in {

            "i",

            "you"

        }

        and

        tokens[1]

        in {

            "am",

            "are",

            "is"

        }

    ):

        return {

            "type":

            "assertion"

        }

    for t in tokens:

        if t in QUERY:

            return {

                "type":

                "question"

            }

    return {

        "type":

        "statement"

    }

# =====================
# INTENT ROLE
# =====================

ACTION = {

"define":
"define",

"create":
"create",

"make":
"create",

"build":
"create",

"code":
"code",

"program":
"code",

"help":
"help",

"use":
"use",

"fix":
"fix",

"explain":
"explain",

"show":
"show",

"generate":
"generate"

}


def role_extract(

    tokens,

    intent,

    relation

):

    role = {

        "question":False,

        "action":None,

        "target":[],

        "condition":[]

    }

    for r in relation:

        if (

            r["type"]

            ==

            "query"

        ):

            role[
                "question"
            ] = True

    for t in tokens:

        if t in ACTION:

            role[
                "action"
            ] = ACTION[t]

    for t in intent:

        if (

            t

            !=

            role[
                "action"
            ]

        ):

            role[
                "target"

            ].append(
                t
            )

    for i,t in enumerate(tokens):

        if t == "if":

            role[
                "condition"

            ] = tokens[
                i+1:
            ]

    return role

# =====================
# SIGNAL
# =====================

def signal(intent):

    if not intent:

        return []

    score = {}

    for word in intent:

        score[word] = 0

        # semantic importance
        if word in MAP:

            score[word] += (

                MAP[word]

                ["importance"]

                ["core"]

                * 10

            )

        # penalize relation words

        if (

            word in QUERY

            or

            word in CONNECT

            or

            word in REFERENCE

        ):

            score[word] -= 100

        # penalize helper verbs

        if word in {

            "is",
            "be",

            "are",

            "was",

            "put",

            "putting",

            "get",

            "make",

            "do"

        }:

            score[word] -= 5

        # reward nouns

        if word in MAP:

            if (

                MAP[word]

                ["children"]

            ):

                score[word] += 3

        # reward agreement

        if word in MAP:

            score[word] += (

                len(

                    MAP[word]

                    ["parents"]

                )

                * .5

            )

    ordered = [

        x

        for x,_ in

        sorted(

            score.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ]

    keep = []

    for w in ordered:

        if score[w] > 0:

            keep.append(
                w
            )

    return keep

# =====================
# SINGLETON ATTACH
# =====================

def attach_single(tokens):

    out = []

    i = 0

    while i < len(tokens):

        current = tokens[i]

        if (

            len(current)

            == 1

        ):

            attached = False

            # attach left

            if out:

                test = (

                    out[-1]

                    +

                    current

                )

                if (

                    test in VOCAB

                    or

                    test in QUERY

                    or

                    test in CONNECT

                ):

                    out[-1] = test

                    attached = True

            # attach right

            if (

                not attached

                and

                i + 1 < len(tokens)

            ):

                test = (

                    current

                    +

                    tokens[
                        i+1
                    ]

                )

                if (

                    test in VOCAB

                    or

                    test in QUERY

                    or

                    test in CONNECT

                ):

                    out.append(
                        test
                    )

                    i += 1

                    attached = True

            if not attached:

                out.append(
                    current
                )

        else:

            out.append(
                current
            )

        i += 1

    return out

# =====================
# QUERY
# =====================

QUERY = {

"what",
"who",
"where",
"when",
"why",
"how",

"which",

"do",
"does",
"did",

"can",
"could",

"will",
"would"

}

# =====================
# REFERENCE
# =====================

REFERENCE = {

"my",
"mine",

"your",
"yours",

"our",
"ours",

"their",
"theirs",

"his",
"hers",

"its",

"this",

"that",

"these",

"those"

}

# =====================
# CONNECT
# =====================

CONNECT = {

"a",
"an",
"the",

"is",
"are",
"was",
"were",

"i",
"you",
"we",
"they",

"my",
"your",
"their",

"its",

"this",
"that",

"be",

"to",

"with",

"for",

"of",

"and",

"or",

"get",

"some"

}

# =====================
# PROGRAMMING
# =====================

LANGUAGE = {

"c":
[
"programming_language",
"C"
],

"cpp":
[
"programming_language",
"C++"
],

"c++":
[
"programming_language",
"C++"
],

"cs":
[
"programming_language",
"C#"
],

"csharp":
[
"programming_language",
"C#"
],

"c#":
[
"programming_language",
"C#"
],

"js":
[
"programming_language",
"JavaScript"
],

"javascript":
[
"programming_language",
"JavaScript"
],

"ts":
[
"programming_language",
"TypeScript"
],

"typescript":
[
"programming_language",
"TypeScript"
],

"py":
[
"programming_language",
"Python"
],

"python":
[
"programming_language",
"Python"
],

"java":
[
"programming_language",
"Java"
],

"kotlin":
[
"programming_language",
"Kotlin"
],

"swift":
[
"programming_language",
"Swift"
],

"go":
[
"programming_language",
"Go"
],

"golang":
[
"programming_language",
"Go"
],

"rust":
[
"programming_language",
"Rust"
],

"ruby":
[
"programming_language",
"Ruby"
],

"php":
[
"programming_language",
"PHP"
],

"perl":
[
"programming_language",
"Perl"
],

"lua":
[
"programming_language",
"Lua"
],

"r":
[
"programming_language",
"R"
],

"matlab":
[
"programming_language",
"MATLAB"
],

"sql":
[
"programming_language",
"SQL"
],

"html":
[
"markup_language",
"HTML"
],

"css":
[
"stylesheet_language",
"CSS"
]

}

# =====================
# NORMALIZE
# =====================

NORMALIZE = {

"testing":
"test",

"referencing":
"reference",

"coding":
"code",

"using":
"use"

}


def normalize(word):

    return (

        NORMALIZE
        .get(
            word,
            word
        )

    )

# =====================
# SEGMENT
# =====================

EXPAND = {

"whats":[
"what",
"is"
],

"wheres":[
"where",
"is"
],

"whos":[
"who",
"is"
],

"heres":[
"here",
"is"
],

"theres":[
"there",
"is"
],

"isthe":[
"is",
"the"
],

"cani":[
"can",
"i"
]

}


KNOWN = (

    VOCAB

    |

    QUERY

    |

    CONNECT

)


def segment(word):

    if word in EXPAND:

        return EXPAND[word]

    if word in KNOWN:

        return [word]

    if word == "are":

        return [

	    "are"

	]

    best = []

    best_score = -999

    for i in range(

        2,

        len(word)-1

    ):

        left = word[:i]

        right = word[i:]

        score = 0

        if left in KNOWN:

            score += 10

        if right in KNOWN:

            score += 10

        if score > best_score:

            best_score = score

            best = [

                left,

                right

            ]

    if best_score >= 20:

        return best

    return [

        word

    ]

# =====================
# SEGMENT
# =====================

KNOWN = (

    VOCAB

    |

    QUERY

    |

    CONNECT

)


def segment_score(parts):

    score = 0

    for p in parts:

        if p in QUERY:

            score += 5

        elif p in CONNECT:

            score += 4

        elif p in MAP:

            score += (

                MAP[p]

                ["importance"]

                ["clarity"]

                * 10

            )

        else:

            score -= 3

    return score


def segment(word):

    if word in KNOWN:

        return [word]

    results = []

    # two pieces

    for i in range(

        2,

        len(word)-1

    ):

        left = word[:i]

        right = word[i:]

        if (

            left in KNOWN

            and

            right in KNOWN

        ):

            parts = [

                left,

                right

            ]

            results.append(

                (

                    segment_score(
                        parts
                    ),

                    parts

                )

            )

    # three pieces

    for i in range(

        2,

        len(word)-2

    ):

        for j in range(

            i+1,

            len(word)-1

        ):

            a = word[:i]

            b = word[i:j]

            c = word[j:]

            if (

                a in KNOWN

                and

                b in KNOWN

                and

                c in KNOWN

            ):

                parts = [

                    a,

                    b,

                    c

                ]

                results.append(

                    (

                        segment_score(
                            parts
                        ),

                        parts

                    )

                )

    if results:

        return max(

            results,

            key=lambda x:

            x[0]

        )[1]

    return [
        word
    ]

# =====================
# TOKENIZE
# =====================

def tokenize(text):

    text = text.lower()

    text = re.sub(

        r"[^\w\s]",

        " ",

        text

    )

    raw = [

        normalize(x)

        for x in (

            text.split()

        )

    ]

    rebuilt = []

    for word in raw:

        rebuilt.extend(

            segment(
                word
            )

        )

    rebuilt = (

        attach_single(
            rebuilt
        )

    )

    return rebuilt

# =====================
# CLARIFY
# =====================

def clarify_loop(

    stable,
    unknown,

    rounds=3

):

    current = list(
        stable
    )

    remain = list(
        unknown
    )

    for _ in range(

        rounds

    ):

        if not remain:

            break

        improved = []

        unresolved = []

        for word in remain:

            # skip references

            if (

                word

                in

                REFERENCE

            ):

                unresolved.append(
                    word
                )

                continue

            # try repair

            result = (

                pulse_word(
                    word
                )

            )

            if result:

                improved.extend(
                    result
                )

            else:

                unresolved.append(
                    word
                )

        # convergence

        if not improved:

            break

        merged = list(

            dict.fromkeys(

                current

                +

                improved

            )

        )

        current = (

            agree(
                merged
            )

        )

        remain = unresolved

    return (

        current,

        remain

    )

# =====================
# IMPORTANCE
# =====================

def importance(word):

    if word not in MAP:

        return .25

    return (

        MAP[word]

        ["importance"]

        ["core"]

    )


# =====================
# SPELL
# =====================

def repair(
    word,
    context
):

    best = word

    score = 0

    for v in VOCAB:

        sim = (

            SequenceMatcher(

                None,

                word,

                v

            )

            .ratio()

        )

        if sim < .78:

            continue

        s = sim

        if v in context:

            s += .4

        s += (

            importance(
                v
            )

            * .4

        )

        if s > score:

            best = v

            score = s

    return best


# =====================
# MORPHOLOGY
# =====================

PREFIX = [

"re",

"un",

"pre",

"anti",

"de"

]

SUFFIX = [

"ing",

"ed",

"s",

"es",

"ly"

]


def morphology(word):

    forms = {

        word

    }

    for p in PREFIX:

        if (

            word.startswith(p)

            and

            len(word)

            > len(p)+3

        ):

            forms.add(

                word[
                    len(p):
                ]

            )

    for s in SUFFIX:

        if (

            word.endswith(s)

            and

            len(word)

            > len(s)+3

        ):

            forms.add(

                word[
                    :-
                    len(s)
                ]

            )

    return list(
        forms
    )


# =====================
# ASCEND
# =====================

def ascend(words):

    score = {}

    for w in words:

        if w not in MAP:

            continue

        parents = (

            MAP[w]

            ["parents"]

        )[:1]

        for p in parents:

            score[p] = (

                score.get(
                    p,
                    0
                )

                +

                importance(
                    w
                )

            )

    return [

        x

        for x,_ in

        sorted(

            score.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ]


# =====================
# DESCEND
# =====================

def descend(words):

    score = {}

    for w in words:

        if w not in MAP:

            continue

        children = (

            MAP[w]

            ["children"]

        )[:5]

        for c in children:

            score[c] = (

                score.get(
                    c,
                    0
                )

                +

                importance(
                    w
                )

            )

    return [

        x

        for x,_ in

        sorted(

            score.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ]


# =====================
# DOUBLE PASS
# =====================

IGNORE = {

"my",

"its",

"this",

"that",

"be"

}


# =====================
# PULSE WORD
# =====================

PREFIX = {

"un",
"re",
"pre",
"post",

"anti",

"de",

"dis",

"mis",

"non"

}


SUFFIX = {

"ing",
"ed",

"er",

"ly",

"s",

"es",

"ion",

"tion",

"ment",

"ness",

"nest",

"able",

"ive",

"ism",

"ist"

}


def split_affix(word):

    results = []

    # prefix split

    for p in PREFIX:

        if (

            word.startswith(p)

            and

            len(word)

            > len(p)+2

        ):

            stem = word[len(p):]

            if stem in VOCAB:

                results.append(

                    (

                        stem,

                        p,

                        ""

                    )

                )

    # suffix split

    for s in SUFFIX:

        if (

            word.endswith(s)

            and

            len(word)

            > len(s)+2

        ):

            stem = word[:-len(s)]

            if stem in VOCAB:

                results.append(

                    (

                        stem,

                        "",

                        s

                    )

                )

    # internal split

    for i in range(

        2,

        len(word)-2

    ):

        left = word[:i]

        right = word[i:]

        if (

            left in VOCAB

        ):

            if (

                right in PREFIX

                or

                right in SUFFIX

            ):

                results.append(

                    (

                        left,

                        "",

                        right

                    )

                )

    return results


def pulse_word(word):

    if word in LANGUAGE:

        return [

            LANGUAGE[
                word
            ][1]

        ]

    candidates = {}

    # -----------------
    # direct
    # -----------------

    if word in MAP:

        candidates[
            word
        ] = 100

    # -----------------
    # affix
    # -----------------

    parts = (

        split_affix(
            word
        )

    )

    for stem, pre, suf in parts:

        score = 5

        if stem in MAP:

            score += (

                importance(
                    stem
                )

                * 10

            )

        if pre:

            score += 2

        if suf:

            score += 2

        rebuilt = (

            pre
            +
            stem
            +
            suf

        )

        candidates[
            rebuilt
        ] = max(

            score,

            candidates.get(
                rebuilt,
                0
            )

        )

        candidates[
            stem
        ] = max(

            score
            +
            1,

            candidates.get(
                stem,
                0
            )

        )

    # -----------------
    # repair fallback
    # -----------------

    if not candidates:

        fixed = (

            repair(
                word,
                []
            )

        )

        if fixed in MAP:

            candidates[
                fixed
            ] = (

                SequenceMatcher(

                    None,

                    word,

                    fixed

                )

                .ratio()

                * 10

            )

    return [

        x

        for x,_ in

        sorted(

            candidates.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ]

# =====================
# AGREEMENT
# =====================

def agree(words):

    if not words:

        return []

    if len(words) == 1:

        return words

    score = {}

    universe = set()

    # -----------------
    # build universe
    # -----------------

    for w in words:

        if w not in MAP:

            continue

        universe.add(w)

        universe.update(

            MAP[w]

            .get(
                "parents",
                []
            )[:3]

        )

        universe.update(

            MAP[w]

            .get(
                "children",
                []
            )[:3]

        )

        universe.update(

            MAP[w]

            .get(
                "neighbors",
                []
            )[:3]

        )

    # fallback

    if not universe:

        return words

    # -----------------
    # score
    # -----------------

    for word in words:

        score[word] = 0

        if word not in MAP:

            continue

        local = set()

        local.add(
            word
        )

        local.update(

            MAP[word]

            .get(
                "parents",
                []
            )

        )

        local.update(

            MAP[word]

            .get(
                "children",
                []
            )

        )

        local.update(

            MAP[word]

            .get(
                "neighbors",
                []
            )

        )

        overlap = len(

            local
            &
            universe

        )

        importance = (

            MAP[word]

            .get(
                "importance",
                {}
            )

            .get(
                "core",
                .5
            )

        )

        score[word] = (

            overlap

            +

            importance
            * 10

        )

    if not score:

        return words

    return [

        x

        for x,_ in

        sorted(

            score.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ]

# =====================
# ASSERTIONS
# =====================

def assertion_table(

    stable,
    repaired,
    breadth,
    detail

):

    all_words = list(

        dict.fromkeys(

            stable
            +

            repaired

        )

    )

    # -----------------
    # stable ratio
    # -----------------

    stable_score = (

        len(
            stable
        )

        /

        max(
            len(
                all_words
            ),
            1
        )

    )

    # -----------------
    # repair only
    # -----------------

    repair_only = [

        x

        for x in repaired

        if x not in stable

    ]

    if repair_only:

        repair_score = (

            sum(

                MAP[w]

                ["importance"]

                ["clarity"]

                for w in repair_only

                if w in MAP

            )

            /

            len(
                repair_only
            )

        )

    else:

        repair_score = 1.0

    # -----------------
    # agreement
    # -----------------

    if len(all_words) <= 1:

        agreement = 1.0

    else:

        links = 0
        total = 0

        for a in all_words:

            if a not in MAP:

                continue

            total += 1

            p1 = set(

                MAP[a]

                ["parents"]

            )

            for b in all_words:

                if a == b:

                    continue

                if b not in MAP:

                    continue

                p2 = set(

                    MAP[b]

                    ["parents"]

                )

                if p1 & p2:

                    links += 1

        agreement = (

            links

            /

            max(
                total,
                1
            )

        )

        agreement = min(
            agreement,
            1
        )

    # -----------------
    # ambiguity
    # -----------------

    ambiguity = []

    for w in all_words:

        if w in MAP:

            ambiguity.append(

                MAP[w]

                ["polysemy"]

                ["count"]

            )

    if ambiguity:

        ambiguity = (

            1

            /

            (

                sum(
                    ambiguity
                )

                /

                len(
                    ambiguity
                )

            )

        )

    else:

        ambiguity = .5

    # -----------------
    # total
    # -----------------

    confidence = (

        stable_score
        * .35

        +

        repair_score
        * .25

        +

        agreement
        * .30

        +

        ambiguity
        * .10

    )

    if confidence > .80:

        action = "assert"

    elif confidence > .50:

        action = "suggest"

    else:

        action = "clarify"

    return {

        "stable":

        round(
            stable_score,
            3
        ),

        "repair":

        round(
            repair_score,
            3
        ),

        "agreement":

        round(
            agreement,
            3
        ),

        "ambiguity":

        round(
            ambiguity,
            3
        ),

        "confidence":

        round(
            confidence,
            3
        ),

        "action":
        action

    }

# =====================
# COHESION
# =====================

def cohesion(words):

    if not words:

        return []

    if len(words) == 1:

        return words

    score = {}

    for word in words:

        score[word] = 0

        if word not in MAP:

            continue

        parent = set(

            MAP[word]

            ["parents"]

        )

        child = set(

            MAP[word]

            ["children"]

        )

        neighbor = set(

            MAP[word]

            ["neighbors"]

        )

        for other in words:

            if (

                other
                == word

            ):

                continue

            if other not in MAP:

                continue

            p2 = set(

                MAP[other]

                ["parents"]

            )

            c2 = set(

                MAP[other]

                ["children"]

            )

            n2 = set(

                MAP[other]

                ["neighbors"]

            )

            overlap = (

                len(
                    parent
                    &
                    p2
                )

                *

                2

                +

                len(
                    child
                    &
                    c2
                )

                *

                1.5

                +

                len(
                    neighbor
                    &
                    n2
                )

            )

            score[word] += overlap

    ordered = [

        x

        for x,_ in

        sorted(

            score.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ]

    # preserve single concepts

    if (

        max(

            score.values(),

            default=0

        )

        == 0

    ):

        return words

    # remove isolated words

    keep = []

    top = max(
        score.values()
    )

    cutoff = (

        top
        *
        .25

    )

    for word in ordered:

        if (

            score[
                word
            ]

            >=

            cutoff

        ):

            keep.append(
                word
            )

    return keep

# =====================
# INTENT PASS
# =====================

def intent_pass(

    original,
    intent

):

    if not intent:

        return original

    out = []

    for token in original:

        if (

            token in QUERY

            or

            token in CONNECT

            or

            token in REFERENCE

        ):

            out.append(
                token
            )

            continue

        if token in MAP:

            out.append(
                token
            )

            continue

        choices = (

            pulse_word(
                token
            )

        )

        if not choices:

            out.append(
                token
            )

            continue

        score = {}

        for c in choices:

            if c not in MAP:

                continue

            score[c] = (

                importance(
                    c
                )

            )

            p1 = set(

                MAP[c]

                ["parents"]

            )

            for i in intent:

                if i not in MAP:

                    continue

                p2 = set(

                    MAP[i]

                    ["parents"]

                )

                score[c] += (

                    len(
                        p1
                        &
                        p2
                    )

                    * 2

                )

        best = max(

            score,

            key=score.get

        )

        out.append(
            best
        )

    return out

# =====================
# RESPOND
# =====================

def respond(result):

    speech = (

        result

        .get(

            "speech",

            {

                "type":

                "statement"

            }

        )

        ["type"]

    )

    response = (

        result

        .get(

            "response",

            []

        )

    )

    roles = (

        result

        .get(

            "roles",

            {}

        )

    )

    context = (

        result

        .get(

            "context",

            {}

        )

    )

    intent = (

        result

        .get(

            "intent",

            []

        )

    )

    # -----------------
    # flatten response
    # -----------------

    def flatten(v):

        out = []

        for x in v:

            if isinstance(

                x,

                list

            ):

                out.extend(

                    flatten(
                        x
                    )

                )

            else:

                out.append(

                    str(
                        x
                    )

                )

        return out

    response = flatten(
        response
    )

    # -----------------
    # gratitude
    # -----------------

    if speech == "gratitude":

        return (

            "You're welcome."

        )

    # -----------------
    # positive
    # -----------------

    if speech == "positive":

        return (

            "I take that as positive."

        )

    # -----------------
    # assertion
    # -----------------

    if speech == "assertion":

        if intent:

            return (

                "I understand that as "

                +

                " ".join(

                    intent

                )

            )

        return (

            "Understood."

        )

    # -----------------
    # questions
    # -----------------

    if speech == "question":

        action = (

            roles

            .get(

                "action"

            )

        )

        condition = (

            roles

            .get(

                "condition",

                []

            )

        )

        target = (

            roles

            .get(

                "target",

                []

            )

        )

        if action == "code":

            if condition:

                return (

                    "Yes. If you describe the approach, I can help turn it into code."

                )

            return (

                "Yes, I can help with programming."

            )

        if action == "define":

            if target:

                return (

                    "You are asking for the meaning of "

                    +

                    " ".join(

                        map(
                            str,
                            target
                        )

                    )

                )

            return (

                "You are asking for a definition."

            )

    # -----------------
    # clarify
    # -----------------

    if response:

        if response[0] == "clarify":

            unknown = response[1:]

            if unknown:

                return (

                    "I need clarification on "

                    +

                    ", ".join(

                        flatten(
                            unknown
                        )

                    )

                )

            return (

                "Could you clarify?"

            )

    # -----------------
    # context
    # -----------------

    sentiment = (

        context

        .get(

            "sentiment",

            []

        )

    )

    state = (

        context

        .get(

            "state",

            []

        )

    )

    timing = (

        context

        .get(

            "time",

            []

        )

    )

    if response:

        if (

            "positive"

            in sentiment

        ):

            return (

                "That sounds positive and relates to "

                +

                ", ".join(
                    response
                )

            )

        if (

            "negative"

            in state

        ):

            return (

                "I understand concern around "

                +

                ", ".join(
                    response
                )

            )

        if timing:

            return (

                "This seems connected to continuation and "

                +

                ", ".join(
                    response
                )

            )

        return (

            "I think this relates to "

            +

            ", ".join(
                response
            )

        )

    # -----------------
    # fallback
    # -----------------

    if intent:

        return (

            "I interpreted this as "

            +

            ", ".join(

                map(
                    str,
                    intent
                )

            )

        )

    return (

        "I understood the input but did not form a response."

    )

# =====================
# MEMORY
# =====================

MEMORY = {

"episodic":[],

"semantic":{},

"intent":{},

"association":{}

}

def remember(result):

    global MEMORY

    intent = result.get(
        "intent",
        []
    )

    if not intent:
        return

    roles = result.get(
        "roles",
        {}
    )

    context = result.get(
        "context",
        {}
    )

    confidence = (

        result

        .get(
            "assertion",
            {}
        )

        .get(
            "confidence",
            .5
        )

    )

    event = {

        "subject":[],

        "action":[],

        "object":[],

        "modifier":[],

        "state":[]

    }

    event["subject"] = list(

        context.get(
            "subject",
            []
        )

    )

    event["state"] = list(

        context.get(
            "state",
            []
        )

    )

    action = roles.get(
        "action"
    )

    if action:

        if isinstance(
            action,
            list
        ):

            event[
                "action"
            ] += action

        else:

            event[
                "action"
            ].append(
                action
            )

    for w in intent:

        if (

            w in event[
                "subject"
            ]

            or

            w in event[
                "action"
            ]

            or

            w in event[
                "state"
            ]

        ):

            continue

        if (

            w in QUERY

            or

            w in CONNECT

        ):

            continue

        event[
            "object"
        ].append(
            w
        )

    MEMORY.setdefault(
        "episodic",
        []
    )

    MEMORY[
        "episodic"
    ].append({

        "structure":
        event,

        "intent":
        list(
            intent
        ),

        "confidence":
        confidence

    })

    MEMORY[
        "episodic"

    ] = (

        MEMORY[
            "episodic"
        ][-100:]

    )

    for w in intent:

        MEMORY.setdefault(
            "intent",
            {}
        )

        MEMORY[
            "intent"
        ][w] = (

            MEMORY[
                "intent"
            ]

            .get(
                w,
                0
            )

            + 1

        )

# =====================
# RECALL
# =====================

def recall(intent):

    global MEMORY

    if not intent:

        return []

    out = {}

    memory = (

        MEMORY

        .get(
            "episodic",
            []
        )

    )

    for item in reversed(
        memory
    ):

        structure = (

            item.get(
                "structure",
                {}
            )

        )

        words = []

        for k in (

            "subject",

            "action",

            "object",

            "modifier",

            "state"

        ):

            words += (

                structure

                .get(
                    k,
                    []
                )

            )

        if not words:

            words = (

                item

                .get(
                    "intent",
                    []
                )

            )

        overlap = len(

            set(
                words
            )

            &

            set(
                intent
            )

        )

        if overlap <= 0:

            continue

        score = (

            overlap

            *

            item.get(
                "confidence",
                .5
            )

        )

        ordered = (

            structure.get(
                "subject",
                []
            )

            +

            structure.get(
                "action",
                []
            )

            +

            structure.get(
                "object",
                []
            )

            +

            structure.get(
                "modifier",
                []
            )

        )

        for w in ordered:

            out[w] = (

                out.get(
                    w,
                    0
                )

                +

                score

            )

    return [

        k

        for k,_ in

        sorted(

            out.items(),

            key=lambda x:

            x[1],

            reverse=True

        )

    ][:10]

# =====================
# CONTEXT
# =====================

def build_context(

    tokens,
    intent,
    roles

):

    context = {

        "subject":[],

        "action":[],

        "sentiment":[],

        "time":[],

        "state":[]

    }

    for t in tokens:

        if t in {

            "i",
            "you",
            "we",

            "they"

        }:

            context[

                "subject"

            ].append(
                t
            )

        if t in {

            "again",

            "still",

            "yet",

            "continue"

        }:

            context[

                "time"

            ].append(
                t
            )

        if t in {

            "not",

            "never"

        }:

            context[

                "state"

            ].append(
                "negative"

            )

        if t in {

            "thank",

            "love",

            "enjoy",

            "good"

        }:

            context[

                "sentiment"

            ].append(
                "positive"
            )

    if (

        roles

        .get(

            "action"

        )

    ):

        context[

            "action"

        ].append(

            roles[
                "action"
            ]

        )

    for i in intent:

        if i not in (

            context[
                "subject"
            ]

        ):

            context[

                "subject"

            ].append(
                i
            )

    return context

# =====================
# RESOLVE
# =====================

def resolve(text):

    # -----------------
    # tokenize
    # -----------------

    tokens = tokenize(
        text
    )

    tokens = attach_single(
        tokens
    )

    relation = []

    stable = []

    unknown = []

    # -----------------
    # classify
    # -----------------

    for t in tokens:

        if (

            t in QUERY

            or

            t.rstrip(
                "s"
            )

            in QUERY

        ):

            relation.append({

                "type":
                "query",

                "value":
                t

            })

            continue


        if t in REFERENCE:

            relation.append({

                "type":
                "reference",

                "value":
                t

            })

            continue


        if t in CONNECT:

            relation.append({

                "type":
                "connector",

                "value":
                t

            })

            continue


        if t in LANGUAGE:

            lang = (

                LANGUAGE[
                    t
                ][1]

            )

            relation.append({

                "type":

                LANGUAGE[
                    t
                ][0],

                "value":
                lang

            })

            if (

                lang

                not in stable

            ):

                stable.append(
                    lang
                )

            continue


        if t in VOCAB:

            if (

                t

                not in stable

            ):

                stable.append(
                    t
                )

        else:

            unknown.append(
                t
            )

    # -----------------
    # first ascent
    # -----------------

    breadth = (

        ascend(
            stable
        )

    )

    # -----------------
    # clarify
    # -----------------

    repaired, unresolved = (

        clarify_loop(

            stable,

            unknown

        )

    )

    # -----------------
    # merge
    # -----------------

    final = list(

        dict.fromkeys(

            repaired

        )

    )

    # -----------------
    # cohesion
    # -----------------

    final = (

        cohesion(
            final
        )

    )

    # -----------------
    # rerun intent
    # -----------------

    retoken = (

        intent_pass(

            tokens,

            final

        )

    )

    final = (

        cohesion(
            retoken
        )

    )

    # -----------------
    # remove
    # relations
    # -----------------

    final = [

        x

        for x in final

        if (

            x

            not in QUERY

            and

            x

            not in CONNECT

            and

            x

            not in REFERENCE

        )

    ]

    # -----------------
    # memory recall
    # -----------------

    memory = (

        recall(
            final
        )

    )

    # -----------------
    # descend
    # -----------------

    detail = (

        descend(
            final
        )

    )

    # -----------------
    # assertions
    # -----------------

    assertion = (

        assertion_table(

            stable,

            repaired,

            breadth,

            detail

        )

    )

    # -----------------
    # roles
    # -----------------

    roles = (

        role_extract(

            tokens,

            final,

            relation

        )

    )

    # -----------------
    # speech
    # -----------------

    speech_type = (

        speech(
            tokens
        )

    )

    # -----------------
    # context
    # -----------------

    context = (

        build_context(

            tokens,

            final,

            roles

        )

    )

    context["memory"] = memory

    # -----------------
    # response
    # -----------------

    action = (

        assertion

        .get(

            "action",

            "suggest"

        )

    )

    if action == "assert":

        response = (

            signal(
                final
            )[:3]

        )

    elif action == "suggest":

        response = (

            signal(
                final
            )[:2]

        )

    else:

        response = [

            "clarify",

            unresolved

        ]

    # -----------------
    # build result
    # -----------------

    result = {

        "tokens":
        tokens,

        "relation":
        relation,

        "stable":
        stable,

        "unknown":
        unknown,

        "unresolved":
        unresolved,

        "repaired":
        repaired,

        "retoken":
        retoken,

        "breadth":
        breadth[:5],

        "memory":
        memory,

        "roles":
        roles,

        "speech":
        speech_type,

        "context":
        context,

        "detail":
        detail[:5],

        "intent":
        final[:5],

        "assertion":
        assertion,

        "response":
        response

    }

    # -----------------
    # remember
    # -----------------

    remember(
        result
    )

    result["memory"] = recall(result["intent"])[:10]

    return result

while True:

    print()

    q = input("> ")

    if q == "exit":

        break

    r = resolve(q)

    for k,v in r.items():

        print()
        print(k)
        print(v)

    print()

    print(
        "reply"
    )

    print(

        respond(
            r
        )

    )
