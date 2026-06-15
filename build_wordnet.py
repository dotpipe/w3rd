import json
from pathlib import Path
from nltk.corpus import wordnet as wn


ROOT = Path(__file__).parent

OUTPUT = (
    ROOT /
    "pulse_wordnet_graph.json"
)


def clean(text):

    return (
        text
        .replace(
            "_",
            " "
        )
        .lower()
        .strip()
    )


def collect():

    graph = {}

    total = 0

    for syn in wn.all_synsets():

        total += 1

        if total % 5000 == 0:

            print(
                f"{total}"
            )

        words = {

            clean(
                l.name()
            )

            for l in syn.lemmas()

        }

        broad = set()

        detail = set()

        nearby = set()

        for h in syn.hypernyms():

            for l in h.lemmas():

                broad.add(
                    clean(
                        l.name()
                    )
                )

        for h in syn.hyponyms():

            for l in h.lemmas():

                detail.add(
                    clean(
                        l.name()
                    )
                )

        for h in syn.similar_tos():

            for l in h.lemmas():

                nearby.add(
                    clean(
                        l.name()
                    )
                )

        meaning = {

            "definition":
            syn.definition(),

            "synset":
            syn.name()
        }

        for word in words:

            if word not in graph:

                graph[word] = {

                    "word":
                    word,

                    "meanings": [],

                    "broad": set(),

                    "detail": set(),

                    "neighbors": set()

                }

            graph[
                word
            ][
                "meanings"
            ].append(
                meaning
            )

            graph[
                word
            ][
                "broad"
            ].update(
                broad
            )

            graph[
                word
            ][
                "detail"
            ].update(
                detail
            )

            graph[
                word
            ][
                "neighbors"
            ].update(
                nearby
            )

    return graph


def serialize(graph):

    final = {}

    for k, v in graph.items():

        final[k] = {

            "word":
            v["word"],

            "meanings":
            v["meanings"],

            "broad":
            sorted(
                v["broad"]
            ),

            "detail":
            sorted(
                v["detail"]
            ),

            "neighbors":
            sorted(
                v[
                    "neighbors"
                ]
            )

        }

    return final


def save(data):

    temp = (
        OUTPUT
        .with_suffix(
            ".tmp"
        )
    )

    text = json.dumps(

        data,

        indent=2,

        ensure_ascii=False

    )

    temp.write_text(

        text,

        encoding="utf8"

    )

    temp.replace(
        OUTPUT
    )


def main():

    print()

    print(
        "Reading WordNet..."
    )

    graph = (
        collect()
    )

    print()

    print(
        "Serializing..."
    )

    final = (
        serialize(
            graph
        )
    )

    print()

    print(
        "Saving..."
    )

    save(
        final
    )

    print()

    print(
        "DONE"
    )

    print()

    print(
        OUTPUT
    )

    print()

    print(
        "Words:",
        len(
            final
        )
    )


if __name__ == "__main__":

    main()
