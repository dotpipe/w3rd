import json
import re
import random
import spacy
from nltk.corpus import wordnet as wn

try:
    nlp=spacy.load("en_core_web_sm")
except:
    print("\nRun:\npython -m spacy download en_core_web_sm\n")
    raise

STOP={
"the","and","of","to",
"in","for","with",
"be","have","do"
}

def clean(text):
    text=text.lower()
    text=text.replace("'s","")
    text=re.sub(r"\s+"," ",text)
    return text

def words(s):
    return re.findall(r"[a-z']+",s)

def repair(word,neighbors=None,max_dist=3):

    from nltk.corpus import wordnet as wn

    if neighbors is None:
        neighbors=[]

    word=word.lower()

    if wn.synsets(word):
        return [word]

    def lev(a,b):

        m=len(a)
        n=len(b)

        dp=[
            [0]*(n+1)

            for _ in range(
                m+1
            )
        ]

        for i in range(
            m+1
        ):
            dp[i][0]=i

        for j in range(
            n+1
        ):
            dp[0][j]=j

        for i in range(
            1,
            m+1
        ):

            for j in range(
                1,
                n+1
            ):

                cost=(
                    0
                    if
                    a[i-1]
                    ==
                    b[j-1]
                    else
                    1
                )

                dp[i][j]=min(

                    dp[
                        i-1
                    ][j]+1,

                    dp[
                        i
                    ][j-1]+1,

                    dp[
                        i-1
                    ][
                        j-1
                    ]+cost

                )

        return dp[m][n]

    def ordered_overlap(a,b):

        i=0
        score=0

        for c in b:

            while (

                i
                <
                len(a)

            ):

                if a[i]==c:

                    score+=1
                    i+=1
                    break

                i+=1

        return score

    candidates=[]

    first=word[:2]

    for syn in wn.all_synsets():

        for lemma in syn.lemma_names():

            lemma=(

                lemma
                .replace(
                    "_",
                    " "
                )
                .lower()

            )

            if (
                len(
                    lemma
                )
                <
                2
            ):
                continue

            # preserve opening

            if (

                lemma[:2]

                !=

                first

            ):

                continue

            d=lev(
                word,
                lemma
            )

            if d>max_dist:
                continue

            score=0

            # fewer edits

            score+=(
                20
                -
                d*5
            )

            # preserve order

            score+=(
                ordered_overlap(
                    word,
                    lemma
                )
                *
                3
            )

            # longer match

            score+=(
                min(

                    len(word),

                    len(lemma)

                )

            )

            # semantic depth

            try:

                score+=(
                    len(
                        syn.hypernym_paths()
                    )
                    *2
                )

            except:

                pass

            # context fit

            for n in neighbors:

                if (
                    n
                    in
                    syn.definition()
                ):

                    score+=10

            candidates.append(

                (

                    score,

                    lemma

                )

            )

    candidates.sort(

        reverse=True

    )

    if candidates:

        best=candidates[
            :3
        ]

        return [

            best[0][1]

        ]

    # fallback split

    for i in range(
        2,
        len(word)-1
    ):

        left=word[:i]
        right=word[i:]

        if (
            wn.synsets(left)
            and
            wn.synsets(right)
        ):

            return [

                left,

                right

            ]

    return [word]

def inquire(doc):

    roots=[]

    for t in doc:

        if (
            t.is_stop
            or
            not t.lemma_
        ):
            continue

        roots.append({

            "word":
                t.text,

            "lemma":
                t.lemma_,

            "pos":
                t.pos_

        })

    return roots


def topic(lemma,pos):

    MAP={
        "NOUN":wn.NOUN,
        "PROPN":wn.NOUN,
        "VERB":wn.VERB,
        "ADJ":wn.ADJ
    }

    syns=wn.synsets(
        lemma,
        pos=MAP.get(pos)
    )

    if not syns:
        return []

    syn=max(

        syns[:5],

        key=lambda x:
        len(
            x.hypernym_paths()
        )

    )

    out=[]

    for p in syn.hypernym_paths():

        for n in reversed(
            p
        ):

            out.extend(

                n.lemma_names()

            )

    return [

        x
        .replace(
            "_",
            " "
        )

        for x

        in out

    ]


def speak(
    roots,
    topics
):

    if not topics:

        return (
            "I couldn't find a stable topic yet."
        )

    center=[]

    for t in topics:

        for x in t:

            if x not in center:

                center.append(
                    x
                )

    center=center[:12]

    subject=center[-1]

    support=center[-5:-1]

    text=[]

    text.append(

        "If I step away from the wording and stay with the inquiry,"

    )

    text.append(

        "it starts less with the sentence and more with "

        +

        subject

        +

        "."

    )

    if support:

        text.append(

            "That opens into "

            +

            ", ".join(
                support
            )

            +

            "."

        )

    text.append(

        "So I would talk about that area rather than answer literally."

    )

    return " ".join(
        text
    )

def semantic(word,pos):

    MAP={
    "NOUN":wn.NOUN,
    "PROPN":wn.NOUN,
    "VERB":wn.VERB,
    "ADJ":wn.ADJ,
    "ADV":wn.ADV
    }

    syns=wn.synsets(
        word,
        pos=MAP.get(pos)
    )

    if not syns:
        return []

    syn=max(
        syns[:5],
        key=lambda s:
        len(
            s.hypernym_paths()
        )
    )

    out=[]

    try:

        for path in syn.hypernym_paths()[:1]:

            for node in path[-6:]:

                out.extend(
                    node
                    .lemma_names()
                )

    except:
        pass

    return [

        x
        .replace(
            "_",
            " "
        )
        .lower()

        for x

        in out

        if (
            x.lower()
            not in STOP
        )

    ]

def speak(state,meaning):

    import random

    if not meaning:
        return (
            "I followed pieces of that, but the center of it stayed out of reach."
        )

    noun=state["noun"]
    verb=state["verb"]
    prop=state["property"]
    rel=state["relation"]

    core=meaning[0]

    support=[]

    for x in meaning[1:]:

        if x!=core:

            support.append(
                x
            )

    support=support[:6]

    subject=(
        noun[0]
        if noun
        else core
    )

    action=(
        verb[0]
        if verb
        else "be"
    )

    mood=(
        prop[0]
        if prop
        else None
    )

    openers=[

        f"When I look at what you said, it doesn't seem to be only about {subject}.",

        f"The way that lands to me is less about the words and more about {core}.",

        f"There seems to be an idea underneath the sentence rather than inside it.",

        f"What stands out first is {subject}, but that doesn't seem to be the whole thing."

    ]

    middle=[]

    if support:

        middle.append(

            "It starts to collect around "

            +

            ", ".join(
                support[:3]
            )

            +

            "."

        )

    if mood:

        middle.append(

            f"It carries a feeling of {mood}, even if that isn't directly what was said."

        )

    if action!="be":

        middle.append(

            f"It feels like the sentence wants to move toward {action} rather than stay still."

        )

    endings=[

        f"So I would read it as pointing toward {core}.",

        f"That makes me think the center of it is probably {core}.",

        f"I end up reading the meaning as {core}, even if the wording changes.",

        f"The shape of the thought seems to settle near {core}."

    ]

    paragraph=[]

    paragraph.append(
        random.choice(
            openers
        )
    )

    paragraph.extend(
        middle
    )

    paragraph.append(

        random.choice(
            endings
        )

    )

    return " ".join(
        paragraph
    )

def respond(text,max_passes=3):

    import re
    import random

    text=clean(text)

    def detect(text):

        lower=text.lower()

        if lower.startswith(
            "what is "
        ):

            return (

                "define",

                lower[
                    8:
                ]

            )

        m=re.match(

            r"write a sentence about (.+)",

            lower

        )

        if m:

            return (

                "sentence",

                m.group(
                    1
                )

            )

        m=re.match(

            r"write a paragraph about (.+)",

            lower

        )

        if m:

            return (

                "paragraph",

                m.group(
                    1
                )

            )

        return (

            "inquiry",

            text

        )



    def roots(topic):

        doc=nlp(topic)

        out=[]

        for t in doc:

            if (
                t.is_stop
                or
                not t.lemma_
            ):

                continue

            out.append({

                "lemma":
                    t.lemma_,

                "pos":
                    t.pos_

            })

        return out



    def expand(word,pos):

        MAP={

            "NOUN":
                wn.NOUN,

            "PROPN":
                wn.NOUN,

            "VERB":
                wn.VERB,

            "ADJ":
                wn.ADJ,

            "ADV":
                wn.ADV

        }

        syns=wn.synsets(

            word,

            pos=MAP.get(
                pos
            )

        )

        if not syns:

            return []

        syn=max(

            syns[:8],

            key=lambda s:

                sum(

                    len(p)

                    for p

                    in

                    s.hypernym_paths()

                )

        )

        result=[]

        seen=set()

        for p in syn.hypernym_paths():

            for n in reversed(
                p
            ):

                for l in (

                    n
                    .lemma_names()

                ):

                    l=(

                        l
                        .replace(
                            "_",
                            " "
                        )

                    )

                    if l in seen:
                        continue

                    seen.add(
                        l
                    )

                    result.append(
                        l
                    )

        return result



    def gather(topic):

        field=[]

        for r in roots(
            topic
        ):

            field.extend(

                expand(

                    r[
                        "lemma"
                    ],

                    r[
                        "pos"
                    ]

                )

            )

        out=[]

        for x in field:

            if x not in out:

                out.append(
                    x
                )

        return out



    def define(topic):

        field=gather(
            topic
        )

        center=(

            field[-1]

            if field

            else topic

        )

        detail=(

            field[:6]

        )

        literal=(

            f"{topic.capitalize()} is connected to "

            +

            ", ".join(
                detail[:3]
            )

            +

            "."

        )

        meta=(

            f"If the word is allowed to move upward into its larger shape, it begins to behave less like a fixed object and more like {center}."

        )

        life=(

            f"You see it when {topic} appears in ordinary experience and starts gathering "

            +

            ", ".join(
                detail[3:6]
            )

            +

            " around itself."

        )

        return (

            literal

            +

            "\n\n"

            +

            meta

            +

            "\n\n"

            +

            life

        )



    def sentence(topic):

        field=gather(
            topic
        )

        if len(
            field
        )<4:

            return (

                f"{topic.capitalize()} reveals more than it first appears."

            )

        return (

            f"{topic.capitalize()} stood where "

            +

            field[1]

            +

            " became "

            +

            field[2]

            +

            "."

        )



    def paragraph(topic):

        field=gather(
            topic
        )

        center=(

            field[-1]

            if field

            else topic

        )

        pieces=[]

        pieces.append(

            f"{topic.capitalize()} is usually treated as itself, but it opens into {center} when examined."

        )

        if field:

            pieces.append(

                "It gathers meaning through "

                +

                ", ".join(
                    field[
                        :5
                    ]
                )

                +

                "."

            )

        pieces.append(

            "As the idea becomes more specific and then broad again, the subject starts explaining itself through neighboring concepts."

        )

        pieces.append(

            f"In practice, {topic} becomes visible when language stops naming it and starts demonstrating it."

        )

        return (

            " ".join(
                pieces
            )

        )



    mode,topic=detect(
        text
    )

    if mode=="define":

        reply=define(
            topic
        )

    elif mode=="sentence":

        reply=sentence(
            topic
        )

    elif mode=="paragraph":

        reply=paragraph(
            topic
        )

    else:

        reply=paragraph(
            topic
        )

    return {

        "mode":
            mode,

        "topic":
            topic,

        "reply":
            reply

    }

while True:

    s=input(
        "\n>>> "
    )

    if s=="quit":
        break

    print(
        json.dumps(
            respond(s),
            indent=2
        )
    )