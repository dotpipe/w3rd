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
# CLEAN TOKENS
# =====================

def clean_tokens(

    tokens,

    stable=None

):

    if stable is None:

        stable=[]

    memory = (

        recall(
            tokens
        )

    )

    out=[]

    i=0

    while i < len(tokens):

        t=tokens[i]

        # -----------------
        # relations survive
        # -----------------

        if (

            t in QUERY

            or

            t in CONNECT

            or

            t in REFERENCE

        ):

            out.append(
                t
            )

            i+=1
            continue

        # -----------------
        # containment
        # -----------------

        fixed = (

            containment(

                t,

                memory,

                stable

            )

        )

        # -----------------
        # rescind fragments
        # -----------------

        if len(fixed) <= 2:

            merged = fixed

            j = i + 1

            while (

                j < len(tokens)

                and

                len(

                    tokens[j]

                ) <= 3

            ):

                candidate = (

                    merged

                    +

                    tokens[j]

                )

                candidate = (

                    containment(

                        candidate,

                        memory,

                        stable

                    )

                )

                if (

                    candidate

                    in VOCAB

                ):

                    merged = candidate

                    break

                merged += tokens[j]

                j += 1

            if (

                len(merged)

                <= 2

            ):

                i += 1
                continue

            fixed = merged

            i = j

        # -----------------
        # remove garbage
        # -----------------

        if (

            fixed

            not in VOCAB

            and

            len(fixed)

            <= 2

        ):

            i += 1
            continue

        out.append(
            fixed
        )

        i += 1

    # -----------------
    # second pass
    # -----------------

    final=[]

    for w in out:

        final.append(

            containment(

                w,

                memory,

                out

            )

        )

    final = [

        x

        for x in final

        if (

            len(x)>=3

            or

            x in QUERY

            or

            x in CONNECT

        )

    ]

    return list(

        dict.fromkeys(

            final

        )

    )

# =====================
# SENTIMENT
# =====================

POSITIVE = {

"good",
"better",
"best",
"improve",
"improved",
"improving",
"growth",
"success",
"win",
"winning",
"help",
"healthy",
"progress",
"gain",
"strong",
"excellent",
"great",
"positive"

}

NEGATIVE = {

"bad",
"worse",
"worst",
"fail",
"failure",
"loss",
"hurt",
"harmed",
"pain",
"decline",
"broken",
"weak",
"negative",
"poor",
"sick",
"damage",
"problem",
"struggle"

}


def sentiment(words):

    if not words:

        return 0

    score = 0

    count = 0

    for w in words:

        x = w.lower()

        if x in POSITIVE:

            score += 1
            count += 1

        elif x in NEGATIVE:

            score -= 1
            count += 1

        else:

            if x in MAP:

                parents = (

                    MAP[x]

                    .get(

                        "parents",

                        []

                    )

                )

                for p in parents:

                    if p in POSITIVE:

                        score += .5
                        count += 1

                    elif p in NEGATIVE:

                        score -= .5
                        count += 1

    if count == 0:

        return 0

    value = score / count

    if value > .15:

        return 1

    if value < -.15:

        return -1

    return 0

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
# CLARIFY LOOP
# =====================

def clarify_loop(

    stable,

    unknown,

    rounds=3

):

    current = list(

        dict.fromkeys(

            stable

        )

    )

    if not current:

        current = []

    unresolved=[]

    previous=None

    step=0

    while step < rounds:

        mem = (

            recall(
                current
            )

        )

        repaired=[]

        pool = list(

            dict.fromkeys(

                current

                +

                unknown

            )

        )

        # -----------------
        # repair pass
        # -----------------

        for word in pool:

            candidate = word

            try:

                candidate = (

                    repair(

                        word,

                        current,

                        mem

                    )

                )

            except:

                candidate = word

            try:

                candidate = (

                    containment(

                        candidate,

                        mem,

                        current

                    )

                )

            except:

                pass

            if (

                candidate

                and

                len(candidate)

            ):

                repaired.append(

                    candidate

                )

        # -----------------
        # create merged
        # -----------------

        merged = list(

            dict.fromkeys(

                repaired

            )

        )

        # -----------------
        # containment pass
        # -----------------

        safe=[]

        for x in merged:

            try:

                safe.append(

                    containment(

                        x,

                        mem,

                        current

                    )

                )

            except:

                safe.append(
                    x
                )

        merged = safe

        # -----------------
        # cleanup
        # -----------------

        merged = (

            clean_tokens(

                merged,

                stable

            )

        )

        merged = (

            agree(

                merged

            )

        )

        merged = (

            rescore(

                merged,

                current,

                sentiment(
                    merged
                )

            )

        )

        merged = (

            relegate(

                merged,

                mem,

                current

            )

        )

        merged = [

            x

            for x in merged

            if (

                len(x)>=3

                or

                x in QUERY

                or

                x in CONNECT

            )

        ]

        merged = list(

            dict.fromkeys(

                merged

            )

        )

        if merged == previous:

            break

        previous = merged

        current = merged

        step += 1

    current = (

        clean_tokens(

            current,

            stable

        )

    )

    current = (

        cohesion(

            current

        )

    )

    return (

        current,

        list(

            dict.fromkeys(

                unresolved

            )

        )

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
# RESCORE
# =====================

def rescore(

    words,

    context=None,

    sentiment=0

):

    keep = []

    memory = (

        MEMORY.get(

            "semantic",

            {}

        )

    )

    for w in words:

        score = 0

        # ----------------
        # lexical
        # ----------------

        if len(w) >= 4:

            score += 1

        else:

            score -= 2

        # ----------------
        # memory
        # ----------------

        if w in memory:

            score += (

                memory[w]

                .get(

                    "strength",

                    0

                )

                / 10

            )

        else:

            score -= .5

        # ----------------
        # taxonomy
        # ----------------

        if w in MAP:

            score += (

                importance(
                    w
                )

            )

        # ----------------
        # context
        # ----------------

        if context:

            overlap = 0

            for c in context:

                if (

                    c in MAP

                    and

                    w in MAP

                ):

                    overlap += len(

                        set(

                            MAP[c]

                            .get(

                                "parents",

                                []

                            )

                        )

                        &

                        set(

                            MAP[w]

                            .get(

                                "parents",

                                []

                            )

                        )

                    )

            score += overlap

        # ----------------
        # sentiment
        # ----------------

        if sentiment > 0:

            if w in (

                "better",

                "good",

                "improve",

                "growth",

                "best"

            ):

                score += 4

        elif sentiment < 0:

            if w in (

                "bad",

                "worse",

                "decline",

                "hurt"

            ):

                score += 4

        # ----------------
        # fragment penalty
        # ----------------

        if (

            len(w)

            <= 2

        ):

            score -= 8

        if score > 0:

            keep.append(

                (

                    score,

                    w

                )

            )

    keep.sort(

        reverse=True

    )

    return [

        x

        for _,x in keep

    ]

# =====================
# DEPLURAL
# =====================

def deplural(word):

    if (

        not word

        or

        len(word) < 4

    ):

        return word

    w = word.lower()

    forms=[]

    if w.endswith("ies"):

        forms.append(

            w[:-3] + "y"

        )

    if w.endswith("'s"):

        forms.append(

            w[:-2]

        )

    if w.endswith("s'"):

        forms.append(

            w[:-1]

        )

    if (

        w.endswith("s")

        and

        not w.endswith("ss")

    ):

        forms.append(

            w[:-1]

        )

    for x in forms:

        if (

            x in VOCAB

            or

            x in MAP

        ):

            return x

    return word

# =====================
# REPAIR
# =====================

def repair(

    word,

    context,

    memory=None,

    threshold=.55

):

    family=[]

    # -----------------
    # find lexical family
    # -----------------

    for v in VOCAB:

        sim = (

            SequenceMatcher(

                None,

                word,

                v

            )

            .ratio()

        )

        if sim < threshold:

            continue

        family.append(

            (

                v,

                sim

            )

        )

        # -----------------
        # trim tree
        # -----------------

        if not family:

            queue=[

                (

                    word,

                    0

                )

            ]

            seen=set()

            while queue:

                text,depth=(

                    queue.pop(0)

                )

                if (

                    text in seen

                ):

                    continue

                seen.add(
                    text
                )

                # -----------------
                # FIRST:
                # does trimmed fit?
                # -----------------

                if (

                    text in VOCAB

                ):

                    local=0

                    if text in memory:

                        local += 20

                    if text in MAP:

                        tp=set(

                            MAP[text]

                            .get(

                                "parents",

                                []

                            )

                        )

                        for m in memory:

                            if m not in MAP:

                                continue

                            local += (

                                len(

                                    tp

                                    &

                                    set(

                                        MAP[m]

                                        .get(

                                            "parents",

                                            []

                                        )

                                    )

                                )

                                * 8

                            )

                        for c in context:

                            if c not in MAP:

                                continue

                            local += (

                                len(

                                    tp

                                    &

                                    set(

                                        MAP[c]

                                        .get(

                                            "parents",

                                            []

                                        )

                                    )

                                )

                                * 4

                            )

                    if local > 0:

                        family.append(

                            (

                                text,

                                local

                            )

                        )

                        # STOP trimming
                        continue

                if (

                    depth

                    >=

                    max_depth

                ):

                    continue

                # -----------------
                # THEN search
                # -----------------

                for v in VOCAB:

                    sim=(

                        SequenceMatcher(

                            None,

                            text,

                            v

                        )

                        .ratio()

                    )

                    if sim > .7:

                        family.append(

                            (

                                v,

                                sim*10

                            )

                        )

                if len(text) > 3:

                    queue.append(

                        (

                            text[:-1],

                            depth+1

                        )

                    )

                    queue.append(

                        (

                            text[1:],

                            depth+1

                        )

                    )

    mem = (

        recall(
            memory
        )

        if memory

        else []

    )

    scored=[]

    for candidate,lev in family:

        score = lev * 10

        if (

            candidate

            in MAP

        ):

            cparents = set(

                MAP[
                    candidate
                ]

                .get(

                    "parents",

                    []

                )

            )

            cchildren = set(

                MAP[
                    candidate
                ]

                .get(

                    "children",

                    []

                )

            )

        else:

            cparents=set()

            cchildren=set()

        # -----------------
        # compare
        # to memory
        # -----------------

        for m in mem:

            if m not in MAP:

                continue

            mparents = set(

                MAP[m]

                .get(

                    "parents",

                    []

                )

            )

            mchildren = set(

                MAP[m]

                .get(

                    "children",

                    []

                )

            )

            # sibling

            score += (

                len(

                    cparents

                    &

                    mparents

                )

                * 6

            )

            # parent

            if (

                candidate

                in

                mparents

            ):

                score += 10

            # child

            if (

                candidate

                in

                mchildren

            ):

                score += 10

            # same detail

            depth = abs(

                len(
                    cparents
                )

                -

                len(
                    mparents
                )

            )

            score += max(

                0,

                5-depth

            )

        # -----------------
        # context
        # -----------------

        for c in context:

            if (

                c in MAP

            ):

                cp = set(

                    MAP[c]

                    .get(

                        "parents",

                        []

                    )

                )

                score += (

                    len(

                        cp

                        &

                        cparents

                    )

                )

        scored.append(

            (

                score,

                candidate

            )

        )

    scored.sort(

        reverse=True

    )

    return scored[0][1]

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

# =====================
# RELEGATE
# =====================

def relegate(

    words,

    memory,

    context

):

    out = []

    for w in words:

        keep = True

        if (

            memory

            and

            w not in memory

        ):

            if w in MAP:

                overlap = 0

                p1 = set(

                    MAP[w]

                    .get(
                        "parents",
                        []
                    )

                )

                for c in context:

                    if c not in MAP:

                        continue

                    p2 = set(

                        MAP[c]

                        .get(
                            "parents",
                            []
                        )

                    )

                    overlap += len(

                        p1 & p2

                    )

                if overlap == 0:

                    keep = False

        if keep:

            out.append(
                w
            )

    return out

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

        memory = (

            recall(
                []
            )

        )

        fixed = (

            repair(

                word,

                candidates,

                memory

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

    if not original:

        return []

    memory = (

        recall(

            intent

        )

    )

    out=[]

    i=0

    while i < len(original):

        token = original[i]

        # -----------------
        # relations survive
        # -----------------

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

            i+=1
            continue

        # -----------------
        # build candidates
        # -----------------

        candidates=[]

        for width in range(4):

            if (

                i+width

                >=

                len(original)

            ):

                break

            merged = "".join(

                original[
                    i:
                    i+width+1
                ]

            )

            fixed=(

                containment(

                    merged,

                    memory,

                    intent

                )

            )

            fixed=(

                repair(

                    fixed,

                    intent,

                    memory

                )

            )

            if (

                fixed

                in VOCAB

            ):

                score=(

                    SequenceMatcher(

                        None,

                        merged,

                        fixed

                    )

                    .ratio()

                )

                # reward memory fit

                if (

                    fixed

                    in memory

                ):

                    score += 2

                # reward detail overlap

                if (

                    fixed

                    in MAP

                ):

                    detail=set(

                        MAP[fixed]

                        .get(

                            "detail",

                            []

                        )

                    )

                    for m in memory:

                        if (

                            m

                            in MAP

                        ):

                            score += (

                                len(

                                    detail

                                    &

                                    set(

                                        MAP[m]

                                        .get(

                                            "detail",

                                            []

                                        )

                                    )

                                )

                                * .5

                            )

                candidates.append(

                    (

                        score,

                        fixed,

                        width

                    )

                )

        # -----------------
        # choose
        # -----------------

        if candidates:

            candidates.sort(

                reverse=True

            )

            _,best,width=(

                candidates[0]

            )

            if (

                len(best)

                >= 3

            ):

                out.append(
                    best
                )

                i += (

                    width+1

                )

                continue

        # -----------------
        # rescind fragments
        # -----------------

        if (

            len(token)

            <=2

        ):

            i+=1
            continue

        out.append(
            token
        )

        i+=1

    out = (

        clean_tokens(

            out,

            intent

        )

    )

    return list(

        dict.fromkeys(

            out

        )

    )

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

"association":{},

"words":{}

}

def contradict(a,b):

    return (

        "not" in a

        and

        "not" not in b

    )

# =====================
# REMEMBER
# =====================

def remember(result):

    intent = result.get(
        "intent",
        []
    )

    if not intent:
        return

    conf = (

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

    MEMORY.setdefault(
        "semantic",
        {}
    )

    for word in intent:

        MEMORY[
            "semantic"

        ].setdefault(

            word,

            {

                "strength":0,

                "count":0,

                "last":0

            }

        )

        m = (

            MEMORY[
                "semantic"
            ][word]

        )

        # reinforce

        m[
            "strength"

        ] = min(

            100,

            (

                m[
                    "strength"
                ]

                *

                .97

            )

            +

            (

                conf

                *

                10

            )

        )

        m[
            "count"

        ] += 1

        m[
            "last"

        ] = (

            m[
                "count"
            ]

        )

    MEMORY.setdefault(
        "episodic",
        []
    )

    MEMORY[
        "episodic"

    ].append(

        list(
            intent
        )

    )

    MEMORY[
        "episodic"

    ] = (

        MEMORY[
            "episodic"
        ][-500:]

    )

# =====================
# CONTAINMENT
# =====================

# =====================
# CONTAINMENT
# =====================

def containment(

    word,

    memory,

    context,

    max_depth=2

):

    if not word:
        return word

    word = deplural(word)

    if len(word) < 3:
        return word

    if not word.isalpha():
        return word

    if (

        word in QUERY

        or

        word in CONNECT

        or

        word in REFERENCE

    ):

        return word

    # -----------------
    # already fits topic
    # -----------------

    if word in MAP:

        wd = set(

            MAP[word]

            .get(

                "detail",

                []

            )

        )

        overlap = 0

        for c in context:

            if c not in MAP:

                continue

            overlap += len(

                wd

                &

                set(

                    MAP[c]

                    .get(

                        "detail",

                        []

                    )

                )

            )

        if overlap > 0:

            return word

    family=[]

    prefix = word[:3]

    for v in VOCAB:

        if len(v) < 3:

            continue

        if (

            prefix in v

            or

            v.startswith(
                prefix
            )

        ):

            sim=(

                SequenceMatcher(

                    None,

                    word,

                    v

                )

                .ratio()

            )

            if sim > .55:

                family.append(

                    (

                        v,

                        sim*10

                    )

                )

    if not family:

        queue=[

            (

                word,

                0

            )

        ]

        seen=set()

        while queue:

            text,depth=(

                queue.pop(0)

            )

            if text in seen:

                continue

            seen.add(
                text
            )

            text = deplural(text)

            if text in VOCAB:

                family.append(

                    (

                        text,

                        20-depth

                    )

                )

                continue

            if depth >= max_depth:

                continue

            if len(text) > 3:

                queue.append(

                    (

                        text[:-1],

                        depth+1

                    )

                )

                queue.append(

                    (

                        text[1:],

                        depth+1

                    )

                )

    if not family:

        return word

    scored=[]

    for candidate,base in family:

        score = base

        if candidate in memory:

            score += 20

        if candidate in MAP:

            detail = set(

                MAP[candidate]

                .get(

                    "detail",

                    []

                )

            )

            parent = set(

                MAP[candidate]

                .get(

                    "parents",

                    []

                )

            )

            child = set(

                MAP[candidate]

                .get(

                    "children",

                    []

                )

            )

            for m in memory:

                if m not in MAP:

                    continue

                md = set(

                    MAP[m]

                    .get(

                        "detail",

                        []

                    )

                )

                mp = set(

                    MAP[m]

                    .get(

                        "parents",

                        []

                    )

                )

                mc = set(

                    MAP[m]

                    .get(

                        "children",

                        []

                    )

                )

                # detail strongest

                score += (

                    len(

                        detail

                        &

                        md

                    )

                    * 18

                )

                # sibling

                score += (

                    len(

                        parent

                        &

                        mp

                    )

                    * 6

                )

                # child

                score += (

                    len(

                        child

                        &

                        mc

                    )

                    * 2

                )

                # parent

                if candidate in mp:

                    score += 3

            # context pressure

            for c in context:

                if c not in MAP:

                    continue

                score += (

                    len(

                        detail

                        &

                        set(

                            MAP[c]

                            .get(

                                "detail",

                                []

                            )

                        )

                    )

                    * 10

                )

        scored.append(

            (

                score,

                candidate

            )

        )

    scored.sort(

        reverse=True

    )

    return scored[0][1]

# =====================
# SHOULD EXPAND
# =====================

def should_expand(

    word,

    context

):

    # -----------------
    # rule 1
    # -----------------

    if not word:

        return False

    # -----------------
    # rule 2
    # -----------------

    if len(word) < 3:

        return False

    # -----------------
    # rule 3
    # -----------------

    if not word.isalpha():

        return False

    # connectors
    if (

        word in QUERY

        or

        word in CONNECT

        or

        word in REFERENCE

    ):

        return False

    # -----------------
    # topical fit
    # -----------------

    if (

        word in MAP

    ):

        wp = set()

        wp.update(

            MAP[word]

            .get(

                "parents",

                []

            )

        )

        wp.update(

            MAP[word]

            .get(

                "children",

                []

            )

        )

        score = 0

        for c in context:

            if (

                c not in MAP

            ):

                continue

            cp = set()

            cp.update(

                MAP[c]

                .get(

                    "parents",

                    []

                )

            )

            cp.update(

                MAP[c]

                .get(

                    "children",

                    []

                )

            )

            if wp & cp:

                score += 1

        # close enough
        if score >= 1:

            return False

        # climb 3 roots max

        roots = 0
        frontier = set([word])
        visited = set()

        while (

            frontier

            and

            roots < 3

        ):

            nxt = set()

            for x in frontier:

                if x in visited:

                    continue

                visited.add(
                    x
                )

                if x in MAP:

                    nxt.update(

                        MAP[x]

                        .get(

                            "parents",

                            []

                        )

                    )

            roots += 1
            frontier = nxt

            for x in frontier:

                if x in context:

                    return False

    return True

# =====================
# RECALL
# =====================

def recall(intent):

    if not intent:

        return []

    score = {}

    semantic = (

        MEMORY.get(

            "semantic",

            {}

        )

    )

    expanded = []

    # -----------------
    # expand memory
    # -----------------

    for word in semantic:

        expanded.append(
            word
        )

        if word in MAP:

            expanded.extend(

                MAP[word]

                .get(

                    "detail",

                    []

                )[:10]

            )

            expanded.extend(

                MAP[word]

                .get(

                    "parents",

                    []

                )

            )

    expanded = list(

        dict.fromkeys(

            expanded

        )

    )

    # -----------------
    # compare
    # -----------------

    for candidate in expanded:

        value = 0

        if candidate in semantic:

            value += (

                semantic[
                    candidate
                ]

                .get(

                    "strength",

                    0

                )

            )

        for q in intent:

            lev = (

                SequenceMatcher(

                    None,

                    q,

                    candidate

                )

                .ratio()

            )

            value += lev * 4

            if (

                q in MAP

                and

                candidate

                in MAP

            ):

                qp = set(

                    MAP[q]

                    .get(

                        "parents",

                        []

                    )

                )

                cp = set(

                    MAP[candidate]

                    .get(

                        "parents",

                        []

                    )

                )

                value += (

                    len(

                        qp

                        &

                        cp

                    )

                    * 4

                )

        score[
            candidate
        ] = value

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

    return ordered[:25]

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

    result["memory"] = (

        recall(

            result[
                "intent"
            ]

        )[:10]

    )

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
