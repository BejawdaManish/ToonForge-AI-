from speech_normalization_engine import tokenize_speech


def align_speech(expected, detected):
    reference = tokenize_speech(expected)
    hypothesis = tokenize_speech(detected)

    if not reference:
        raise ValueError("Expected speech cannot be empty")

    n = len(reference)
    m = len(hypothesis)

    dp = [
        [0] * (m + 1)
        for _ in range(n + 1)
    ]

    for i in range(n + 1):
        dp[i][0] = i

    for j in range(m + 1):
        dp[0][j] = j

    for i in range(1, n + 1):
        for j in range(1, m + 1):

            cost = int(
                reference[i - 1] != hypothesis[j - 1]
            )

            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )

    operations = []
    i, j = n, m

    while i > 0 or j > 0:

        if (
            i > 0 and j > 0
            and reference[i - 1] == hypothesis[j - 1]
            and dp[i][j] == dp[i - 1][j - 1]
        ):
            operations.append({
                "type": "match",
                "expected": reference[i - 1],
                "detected": hypothesis[j - 1]
            })

            i -= 1
            j -= 1

        elif (
            i > 0 and j > 0
            and dp[i][j] == dp[i - 1][j - 1] + 1
        ):
            operations.append({
                "type": "substitution",
                "expected": reference[i - 1],
                "detected": hypothesis[j - 1]
            })

            i -= 1
            j -= 1

        elif (
            i > 0
            and dp[i][j] == dp[i - 1][j] + 1
        ):
            operations.append({
                "type": "deletion",
                "expected": reference[i - 1],
                "detected": None
            })

            i -= 1

        else:
            operations.append({
                "type": "insertion",
                "expected": None,
                "detected": hypothesis[j - 1]
            })

            j -= 1

    operations.reverse()

    counts = {
        name: sum(
            op["type"] == name
            for op in operations
        )
        for name in (
            "match",
            "substitution",
            "deletion",
            "insertion"
        )
    }

    errors = (
        counts["substitution"]
        + counts["deletion"]
        + counts["insertion"]
    )

    assert errors == dp[n][m]

    return {
        "expected_words": n,
        "detected_words": m,
        "matches": counts["match"],
        "substitutions": counts["substitution"],
        "deletions": counts["deletion"],
        "insertions": counts["insertion"],
        "total_errors": errors,
        "suspected_missing_words": [
            op["expected"]
            for op in operations
            if op["type"] == "deletion"
        ],
        "suspected_incorrect_words": [
            {
                "expected": op["expected"],
                "detected": op["detected"]
            }
            for op in operations
            if op["type"] == "substitution"
        ],
        "suspected_extra_words": [
            op["detected"]
            for op in operations
            if op["type"] == "insertion"
        ],
        "operations": operations
    }
