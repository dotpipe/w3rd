from nltk.metrics.distance import edit_distance


def repair_word(
    word,
    vocabulary,
    context
):

    choices = []

    for v in vocabulary:

        dist = (
            edit_distance(
                word,
                v
            )
        )

        if dist <= 3:

            score = (

                1
                /
                (
                    dist
                    +
                    1
                )

            )

            overlap = len(

                set(
                    context
                )

                &

                set(
                    v.split()
                )

            )

            score += (

                overlap
                *
                0.5
            )

            choices.append(

                (
                    score,
                    v
                )

            )

    if not choices:

        return word

    choices.sort(
        reverse=True
    )

    return choices[0][1]

def resolve(
    tokens,
    vocab
):

    known = []

    unknown = []

    for t in tokens:

        if t in vocab:

            known.append(
                t
            )

        else:

            unknown.append(
                t
            )

    broad = ascend(
        known
    )

    repaired = [

        repair_word(
            x,
            vocab,
            broad
        )

        for x
        in unknown

    ]

    return (

        known
        +
        repaired

    )
