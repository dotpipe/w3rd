import json
from pathlib import Path
from collections import defaultdict
from nltk.corpus import wordnet as wn


ROOT = Path(__file__).parent

OUTPUT = ROOT / "pulse_mapping.json"


# ==========================
# NORMALIZATION
# ==========================

def clean(word):

    return (
        word
        .replace(
            "_",
            " "
        )
        .lower()
        .strip()
    )


# ==========================
# PLURALITY
# ==========================

def plurality(word):

    lower = word.lower()

    if lower.endswith("s"):

        return {

            "type":
            "plural",

            "encoding":
            1.5,

            "count":
            "many"

        }

    return {

        "type":
        "singular",

        "encoding":
        1.0,

        "count":
        "one"

    }


# ==========================
# ENUMERATION
# ==========================

def enumeration(
    parents,
    children
):

    total = (

        len(
            parents
        )

        +

        len(
            children
        )

    )

    breadth = (

        len(
            parents
        )

        /

        max(
            total,
            1
        )

    )

    detail = (

        len(
            children
        )

        /

        max(
            total,
            1
        )

    )

    return {

        "rank":
        total,

        "breadth":
        round(
            breadth,
            3
        ),

        "detail":
        round(
            detail,
            3
        )

    }


# ==========================
# IMPORTANCE
# ==========================

def importance(
    meanings,
    parents,
    children
):

    ambiguity = len(
        meanings
    )

    parent_count = len(
        parents
    )

    child_count = len(
        children
    )

    clarity = (

        1
        /
        max(
            ambiguity,
            1
        )

    )

    reuse = (

        child_count
        /
        max(
            parent_count,
            1
        )

    )

    core = (

        parent_count
        +
        child_count

    ) / 20

    return {

        "core":

        round(

            min(
                core,
                1
            ),

            3

        ),

        "clarity":

        round(

            clarity,

            3

        ),

        "reuse":

        round(

            min(
                reuse,
                1
            ),

            3

        )

    }


# ==========================
# POLYSEMY
# ==========================

def polysemy(meanings):

    return {

        "enabled":

        len(
            meanings
        ) > 1,

        "count":

        len(
            meanings
        )

    }


# ==========================
# BUILD
# ==========================

def build():

    graph = defaultdict(

        lambda: {

            "meanings":[],

            "parents":set(),

            "children":set(),

            "neighbors":set()

        }

    )

    total = 0

    for syn in wn.all_synsets():

        total += 1

        if total % 10000 == 0:

            print(
                total
            )

        meaning = {

            "definition":
            syn.definition(),

            "synset":
            syn.name()
        }

        words = [

            clean(
                x.name()
            )

            for x in (

                syn.lemmas()

            )

        ]

        broad = []

        detail = []

        nearby = []

        for h in (

            syn.hypernyms()

        ):

            broad.extend([

                clean(
                    x.name()
                )

                for x in (
                    h.lemmas()
                )

            ])

        for h in (

            syn.hyponyms()

        ):

            detail.extend([

                clean(
                    x.name()
                )

                for x in (
                    h.lemmas()
                )

            ])

        for h in (

            syn.similar_tos()

        ):

            nearby.extend([

                clean(
                    x.name()
                )

                for x in (
                    h.lemmas()
                )

            ])

        for word in words:

            node = (
                graph[
                    word
                ]
            )

            node[
                "meanings"
            ].append(
                meaning
            )

            node[
                "parents"
            ].update(
                broad
            )

            node[
                "children"
            ].update(
                detail
            )

            node[
                "neighbors"
            ].update(
                nearby
            )

    return graph


# ==========================
# TRANSFORM
# ==========================

def transform(
    graph
):

    out = {}

    for word, node in (

        graph.items()

    ):

        parents = sorted(

            node[
                "parents"
            ]

        )

        children = sorted(

            node[
                "children"
            ]

        )

        meanings = (

            node[
                "meanings"
            ]

        )

        out[
            word
        ] = {

            "word":
            word,

            "meanings":
            meanings,

            "parents":
            parents,

            "children":
            children,

            "neighbors":

            sorted(

                node[
                    "neighbors"
                ]

            ),

            # ascend
            "breadth":

            parents,

            # descend
            "detail":

            children,

            "plurality":

            plurality(
                word
            ),

            "enumeration":

            enumeration(

                parents,

                children

            ),

            "importance":

            importance(

                meanings,

                parents,

                children

            ),

            "polysemy":

            polysemy(
                meanings
            ),

            "contexts":{

            },

            # future spell repair
            "unknown_score":

            0.0

        }

    return out


# ==========================
# SAVE
# ==========================

def save(data):

    temp = (
        OUTPUT
        .with_suffix(
            ".tmp"
        )
    )

    temp.write_text(

        json.dumps(

            data,

            indent=2,

            ensure_ascii=False

        ),

        encoding="utf8"

    )

    temp.replace(
        OUTPUT
    )


# ==========================
# MAIN
# ==========================

def main():

    print()

    print(
        "Reading WordNet..."
    )

    graph = (
        build()
    )

    print()

    print(
        "Transforming..."
    )

    out = (
        transform(
            graph
        )
    )

    print()

    print(
        "Saving..."
    )

    save(
        out
    )

    print()

    print(
        "DONE"
    )

    print()

    print(
        "Words:",
        len(
            out
        )
    )

    print()

    print(
        OUTPUT
    )


if __name__ == "__main__":

    main()
