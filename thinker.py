# thinker.py

import json
import random
import spacy
from nltk.corpus import wordnet as wn


nlp = spacy.load("en_core_web_sm")


IGNORE = {
    "entity",
    "physical entity",
    "object",
    "physical object",
    "abstraction",
    "whole",
    "unit"
}


def choose_synset(
    lemma,
    pos=None
):

    syns = wn.synsets(
        lemma
    )

    if not syns:
        return None

    best = None
    depth = -1

    for s in syns:

        try:

            d = max(

                len(p)

                for p

                in s.hypernym_paths()

            )

        except:

            d = 0


        if d > depth:

            best = s
            depth = d

    return best



def semantic_path(
    lemma
):

    s = choose_synset(
        lemma
    )

    if not s:

        return [lemma]


    try:

        p = max(

            s.hypernym_paths(),

            key=len

        )

    except:

        return [lemma]


    out = []

    for n in p:

        for l in n.lemma_names():

            l = (

                l

                .replace(
                    "_",
                    " "
                )

                .lower()

            )

            if l not in out:

                out.append(
                    l
                )

    return out



def center(
    paths
):

    merged = []

    for p in paths:

        merged.extend(
            p
        )


    merged = list(

        dict.fromkeys(
            merged
        )

    )


    for x in reversed(
        merged
    ):

        if x not in IGNORE:

            return x


    if merged:

        return merged[-1]

    return None



def think(
    text
):

    doc = nlp(
        text
    )


    state = {

        "noun":[],

        "verb":[],

        "property":[],

        "relation":[]

    }


    frames = []


    for t in doc:

        if (

            t.is_stop

            or

            t.is_punct

        ):

            continue


        lemma = (

            t.lemma_

            .lower()

        )


        path = semantic_path(
            lemma
        )


        frames.append(

            {

                "word":

                    t.text,

                "lemma":

                    lemma,

                "path":

                    path,

                "center":

                    path[-1]

            }

        )


        if t.pos_ in {

            "NOUN",

            "PROPN"

        }:

            state[
                "noun"
            ].append(
                lemma
            )


        elif t.pos_ == "VERB":

            state[
                "verb"
            ].append(
                lemma
            )


        elif t.pos_ in {

            "ADJ",

            "ADV"

        }:

            state[
                "property"
            ].append(
                lemma
            )


        else:

            state[
                "relation"
            ].append(
                lemma
            )


    c = center(

        [

            x["path"]

            for x

            in frames

        ]

    )


    openings = [

        "If I move away from the wording and stay with the subject",

        "If I stop repeating the sentence and keep the shape of it",

        "If I loosen the wording but keep the object in sight",

        "If I follow what the sentence points toward"

    ]


    middles = [

        "the center begins around",

        "the subject gathers around",

        "the thought seems to collect around",

        "the meaning starts to orbit"

    ]


    closings = [

        "I would speak near that instead of defining it.",

        "That feels closer to the thing than saying it directly.",

        "I would rather stay near that than repeat the words.",

        "That seems to explain itself if left there."

    ]


    reply = (

        random.choice(
            openings
        )

        +

        " "

        +

        random.choice(
            middles
        )

        +

        " "

        +

        str(
            c
        )

        +

        ". "

        +

        random.choice(
            closings
        )

    )


    if c:

        reply += (

            " The nearest definition still lands at "

            +

            c

            +

            "."

        )


    return {

        "mode":

            "inquiry",

        "topic":

            text,

        "thinking_state":

            state,

        "frames":

            frames[:8],

        "reply":

            reply

    }



def main():

    while True:

        s = input(
            "\n>>> "
        )


        if (

            s

            .lower()

            ==

            "quit"

        ):

            break


        print(

            json.dumps(

                think(
                    s
                ),

                indent=2

            )

        )



if __name__=="__main__":

    main()
