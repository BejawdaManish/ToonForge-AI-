import streamlit as st


QUALITY_LABELS = {
    "natural_english": "Natural Dialogue",
    "opening_hook": "Opening Hook",
    "comedy": "Comedy Quality",
    "originality": "Originality",
    "dialogue_progression": "Dialogue Progression",
    "punchline": "Punchline Effectiveness",
    "character_consistency": "Character Consistency",
    "emotional_suitability": "Emotional Suitability",
    "performance_suitability": "Action and Camera Suitability"
}


def render_story_quality_report(report):

    if not report:
        return

    review = report.get("review", {})

    scores = review.get("scores", {})

    quality_score = review.get(
        "quality_score",
        report.get("quality_score", 0)
    )

    approved = review.get("approved", False)

    with st.expander(
        "AI Story Quality Report",
        expanded=True
    ):

        col1, col2 = st.columns(2)

        col1.metric(
            "AI Quality Score",
            f"{quality_score:.1f}/100"
        )

        col2.metric(
            "Generation Attempts",
            report.get("attempts", 0)
        )

        if approved:
            st.success("AI Quality Validation Passed")
        else:
            st.warning("Story Requires Improvement")

        for key, label in QUALITY_LABELS.items():

            if key not in scores:
                continue

            score = scores[key]

            st.progress(
                score / 10,
                text=f"{label}: {score}/10"
            )

        issues = review.get("issues", [])

        if issues:
            st.markdown("**Reviewer observations**")

            for issue in issues:
                st.write(f"- {issue}")

        reasons = review.get("rejection_reasons", [])

        if reasons:
            st.markdown("**Rejection reasons**")

            for reason in reasons:
                st.write(f"- {reason}")

        st.caption(
            "Scores apply to the original AI-generated story. "
            "Manual edits are not automatically re-evaluated."
        )
