from comedy_planning_engine import generate_comedy_plan

CONCEPT = {
    "setup": "Student arrives late",
    "conflict": "Teacher asks why",
    "twist": "Student blames the school clock"
}

CONCEPT_RESPONSE = {
    "concepts": [CONCEPT] * 3,
    "selected_index": 0
}

VALID_RESPONSE = {
    "punchlines": [
        "Even the school clock needed extra sleep",
        "My alarm decided to take leave",
        "Apparently time has attendance problems too"
    ],
    "selected_index": 0
}

INVALID_RESPONSE = {
    "punchlines": ["Yes", "No", "Maybe"],
    "selected_index": 0
}


def run_test(name, responses, expected_calls, should_fail=False):
    calls = []

    def mock_model(**kwargs):
        calls.append(kwargs)
        return responses[len(calls) - 1]

    try:
        result = generate_comedy_plan(
            prompt="Funny classroom conversation",
            model="mock",
            request_model=mock_model
        )
    except ValueError as error:
        assert should_fail, str(error)
        assert "No valid punchlines" in str(error)
    else:
        assert not should_fail
        assert 3 <= len(
            result["selected_punchline"].split()
        ) <= 12

    assert len(calls) == expected_calls
    print(f"{name}: PASSED")


run_test(
    "Immediate valid punchline",
    [CONCEPT_RESPONSE, VALID_RESPONSE],
    2
)

run_test(
    "Retry after invalid punchlines",
    [CONCEPT_RESPONSE, INVALID_RESPONSE, VALID_RESPONSE],
    3
)

run_test(
    "Success on final retry",
    [
        CONCEPT_RESPONSE,
        INVALID_RESPONSE,
        INVALID_RESPONSE,
        VALID_RESPONSE
    ],
    4
)

run_test(
    "Reject all invalid punchlines",
    [CONCEPT_RESPONSE] + [INVALID_RESPONSE] * 3,
    4,
    should_fail=True
)

run_test(
    "Fallback to valid alternative",
    [
        CONCEPT_RESPONSE,
        {
            "punchlines": [
                "Yes",
                "My alarm decided to take leave",
                "No"
            ],
            "selected_index": 0
        }
    ],
    2
)

print("=" * 60)
print("TOTAL TESTS: 5")
print("PASSED: 5")
print("FAILED: 0")
print("PUNCHLINE REGRESSION SUCCESS")
