from spoken_dialogue_validator import is_valid_spoken_dialogue

cases = [
    ("Why are you late today?", True),
    ("My alarm decided to take leave.", True),
    ("Sorry, Ms. Adams.", True),
    ("No sir, I think it is the law!", True),
    ("Ms. Adams: Looks saved to me.", False),
    ("(pointing out the window) Looks saved to me.", False),
    ("Ms. Adams: (pointing out the window) Looks saved to me.", False),
    ("[laughing] That was very funny.", False),
    ("*laughs* You are very funny.", False),
    ("Teacher: Why are you late?", False),
    ("Yes", False),
    ("", False),
    ("Hello there.\nHow are you?", False),
    ("This sentence contains far too many words to be accepted by our strict dialogue validator.", False)
]

passed = 0

for text, expected in cases:

    actual = is_valid_spoken_dialogue(text)

    assert actual == expected, repr(text)

    passed += 1
    print(f"TEST {passed}: PASSED")

print("=" * 60)
print("TOTAL TESTS:", len(cases))
print("PASSED:", passed)
print("FAILED:", len(cases) - passed)
print("SPOKEN DIALOGUE VALIDATION SUCCESS")
