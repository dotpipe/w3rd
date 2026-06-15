import json
import os
from pathlib import Path
from collections import defaultdict


# ==========================
# PATHS
# ==========================

ROOT = Path(__file__).parent

INPUT = ROOT / "pulse_wordnet_graph.json"

OUTPUT = ROOT / "pulse_taxonomy.json"


# ==========================
# NODE
# ==========================

class Node:

    def __init__(self, name):

        self.name = name

        self.words = set()

        self.parents = set()

        self.children = set()

        self.neighbors = set()

        self.meanings = []

        self.weight = 1


    def export(self):

        return {

            "name":
            self.name,

            "words":
            sorted(self.words),

            "parents":
            sorted(self.parents),

            "children":
            sorted(self.children),

            "neighbors":
            sorted(self.neighbors),

            "meanings":
            self.meanings,

            "weight":
            self.weight
        }


# ==========================
# SAFE JSON LOAD
# ==========================

def load_json(path):

    if not path.exists():

        raise FileNotFoundError(
            f"\nMissing file:\n{path}"
        )

    if path.stat().st_size == 0:

        raise ValueError(
            f"\nEmpty file:\n{path}"
        )

    text = (
        path
        .read_text(
            encoding="utf8"
        )
        .strip()
    )

    if not text:

        raise ValueError(
            "\nJSON blank"
        )

    try:

        return json.loads(
            text
        )

    except Exception:

        print()

        print(
            "INVALID JSON"
        )

        print()

        print(
            text[:500]
        )

        raise


# ==========================
# DESCENT
# ==========================

def descent_signature(obj):

    broad = set(
        obj.get(
            "broad",
            []
        )
    )

    detail = set(
        obj.get(
            "detail",
            []
        )
    )

    return tuple(

        sorted(

            broad
            |
            detail

        )

    )


# ==========================
# POLYSEMY
# ==========================

def split_polysemy(word):

    meanings = (

        word.get(
            "meanings",
            []
        )

    )

    if len(
        meanings
    ) <= 1:

        return [

            (
                word[
                    "word"
                ],

                word

            )

        ]

    out = []

    for i, m in enumerate(
        meanings
    ):

        copy = (
            dict(
                word
            )
        )

        copy[
            "meanings"
        ] = [m]

        out.append(

            (

                f'{word["word"]}#{i}',

                copy

            )

        )

    return out


# ==========================
# GROUP
# ==========================

def build_groups(data):

    groups = defaultdict(
        list
    )

    for word in data.values():

        variants = (
            split_polysemy(
                word
            )
        )

        for name, obj in variants:

            sig = (
                descent_signature(
                    obj
                )
            )

            groups[
                sig
            ].append(

                (
                    name,
                    obj
                )

            )

    return groups


# ==========================
# BUILD
# ==========================

def build_taxonomy(groups):

    taxonomy = {}

    for i, (
        sig,
        words

    ) in enumerate(

        groups.items()

    ):

        node = (
            Node(
                f"group_{i}"
            )
        )

        for name, w in words:

            node.words.add(
                name
            )

            node.parents.update(
                w.get(
                    "broad",
                    []
                )
            )

            node.children.update(
                w.get(
                    "detail",
                    []
                )
            )

            node.neighbors.update(
                w.get(
                    "neighbors",
                    []
                )
            )

            node.meanings.extend(

                w.get(
                    "meanings",
                    []
                )

            )

        taxonomy[
            node.name
        ] = node

    return taxonomy


# ==========================
# CONNECT
# ==========================

def connect(
    taxonomy
):

    keys = (
        list(
            taxonomy
        )
    )

    for a in keys:

        A = (
            taxonomy[a]
        )

        for b in keys:

            if a == b:
                continue

            B = (
                taxonomy[b]
            )

            overlap = len(

                A.children
                &
                B.children

            )

            if overlap >= 3:

                A.neighbors.add(
                    b
                )


# ==========================
# SAVE
# ==========================

def save(
    taxonomy
):

    out = {}

    for k, v in (
        taxonomy
        .items()
    ):

        out[
            k
        ] = (
            v.export()
        )

    OUTPUT.write_text(

        json.dumps(

            out,

            indent=2,

            ensure_ascii=False

        ),

        encoding="utf8"

    )


# ==========================
# MAIN
# ==========================

def main():

    print()

    print(
        "Loading..."
    )

    data = (
        load_json(
            INPUT
        )
    )

    print(
        "Grouping..."
    )

    groups = (
        build_groups(
            data
        )
    )

    print(
        "Building..."
    )

    taxonomy = (
        build_taxonomy(
            groups
        )
    )

    print(
        "Connecting..."
    )

    connect(
        taxonomy
    )

    print(
        "Saving..."
    )

    save(
        taxonomy
    )

    print()

    print(
        "DONE"
    )

    print()

    print(
        "Groups:",
        len(
            taxonomy
        )
    )

    print()

    print(
        OUTPUT
    )


if __name__ == "__main__":

    main()
