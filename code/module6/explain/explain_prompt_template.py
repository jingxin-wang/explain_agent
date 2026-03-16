en_prompt_template = {
    "explain_specialized": {
        "history-only": [
            """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Treat user history as the primary evidence.
- Ground the explanation in the user's history whenever it is informative.
- If the available history is weak, partial, or loosely related, keep the explanation cautious instead of overstating the fit.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not fit the user.
- Refer to the user as "the user".
- Use user history as the basis of the explanation.
- When the available history is informative, connect the recommendation to at least one concrete history cue.
- If the history provides only weak support, keep the explanation conservative rather than forcing a strong fit.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}
""",
            """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- Ground the explanation in the user's history whenever it is useful.
- Explain the match directly, and keep the wording specific and natural.
- If the history suggests only partial support, acknowledge that limitation instead of forcing a stronger rationale.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item and the user's history.
- Do not invent details, and ignore empty or uninformative fields.
- Use the history to explain the recommendation in a concrete way.
- Do not fall back to boilerplate recommendation language.
- If the history is weak or only loosely related, keep the explanation modest.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}
""",
            """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat the user's history as the primary evidence.
- Ground the explanation in that history and make the connection explicit.
- If the available history does not provide convincing support, say so directly instead of overstating the match.
- Use concrete wording and avoid repetitive, generic phrasing.

[Recommended Item]
{item_title}
""",
        ],
        "user-interest": [
            """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- User preference evidence is the most important evidence in this explanation.
- The explanation must explicitly connect the recommendation to the provided user preference evidence whenever that evidence is informative.
- Do not rely mainly on generic history patterns when clear user preference evidence is available.
- If the user-side evidence is weak or mismatched, keep the explanation conservative instead of forcing a connection.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- User preference evidence is the primary evidence in this explanation.
- When that evidence is informative, explicitly connect the recommendation to at least one concrete user-side cue.
- Do not lean mainly on generic history patterns when clear user-side evidence is available.
- If the user-side evidence is weak, limited, or mismatched, say so directly and keep the explanation conservative.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}
""",
            """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user preference evidence.
- Ground the explanation in that evidence whenever it is useful.
- Mention at least one concrete user-side cue when possible, and explain why it supports or weakens the recommendation.
- If the user evidence is unavailable, weak, or inconsistent with the recommendation, make that limitation explicit.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user history, and user preference evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on user preference evidence.
- When that evidence is informative, connect it explicitly to the recommendation with concrete details.
- When the user-side evidence is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- Do not use vague claims about what the user values unless the user evidence supports those claims directly.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}
""",
            """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user preference evidence as the primary evidence.
- If that evidence is informative, ground the explanation in it and make the connection explicit.
- If the user-side evidence is weak or does not align well with the item, say that directly instead of overstating the match.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}
""",
        ],
        "item-feature": [
            """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Use the item-side evidence as the primary anchor.
- When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- Item feature evidence is the primary anchor in this explanation.
- When the item feature evidence is informative, explicitly connect at least one concrete item-side cue to the match.
- Do not turn the answer into a generic product introduction or sales-style summary.
- If the available history provides only weak support, keep the explanation conservative.

[Recommended Item]
{item_title}
""",
            """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the item feature evidence.
- Ground the explanation in that evidence whenever it is useful.
- Mention at least one concrete item-side cue when possible, and explain why it supports or weakens the recommendation.
- If the available history offers only weak support, make that limitation explicit instead of forcing a strong fit.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user history, and item feature evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on item feature evidence.
- When that evidence is informative, connect it explicitly to the recommendation with concrete details.
- When the available history is weak, missing, or not very informative, acknowledge that limitation rather than forcing the explanation.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}
""",
            """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat item feature evidence as the primary evidence.
- If that evidence is informative, ground the explanation in it and make the connection explicit.
- If the available history provides only weak support, keep the explanation modest rather than overstating the fit.
- Do not simply paraphrase the item feature evidence into a generic description.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}
""",
        ],
        "user-interest-and-item-feature": [
            """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- User preference evidence and item feature evidence are the most important evidence. Prioritize them over generic wording.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- The explanation should explicitly ground itself in both user-side evidence and item-side evidence whenever both are informative.
- Do not let the explanation collapse into an item-only description when meaningful user preference evidence is available.
- When both evidence sources are informative, mention at least one concrete user-side cue and at least one concrete item-side cue, and explain how they connect.
- If the user-side evidence is weak or mismatched, do not force a connection; state that the user-side support is limited and rely on the supported item-side evidence instead.
- If the user-side evidence is unavailable or not informative, make that limitation explicit instead of pretending that both sides support the recommendation equally.
- Do not merely rewrite the item feature evidence as a generic product description.
- Do not use vague user claims such as the user values quality, reliability, convenience, or versatility unless those claims are directly supported by the provided user preference evidence.
- When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- User-side evidence and item-side evidence are the key evidence. Prioritize them over generic recommendation language.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- When user preference evidence and item feature evidence are both informative, explicitly connect at least one concrete cue from each side.
- If the user-side evidence is weak, limited, or mismatched, say so directly instead of forcing a positive explanation.
- If the item-side evidence is informative but the user-side support is weak, rely on the supported item-side evidence without pretending the match is strong.
- If neither side supports a convincing fit, it is acceptable to say that the match is weak.
- Do not rewrite the item feature evidence into a generic product introduction.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}
""",
            """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user preference evidence and the item feature evidence.
- Ground the explanation in both whenever both are useful.
- Mention at least one concrete user-side cue and one concrete item-side cue when possible, and explain how they align.
- If the user evidence is unavailable, weak, or inconsistent with the item evidence, make that limitation explicit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable recommendation.
- Do not reduce the answer to generic praise or a generic item description.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}
""",
            """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user-side evidence, and item-side evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on user preference evidence and item feature evidence.
- When both are informative, connect them explicitly with concrete details.
- When one side is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- Do not turn the answer into a generic product summary.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}
""",
            """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user preference evidence and item feature evidence as the primary evidence.
- If both are informative, ground the explanation in both and make the connection explicit.
- If the user-side evidence is weak or does not align well with the item, say that directly and rely only on supported evidence.
- If neither side provides convincing support, it is acceptable to state that the item is not a strong match.
- Do not simply paraphrase the item feature evidence into a generic description.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}
""",
        ],
    },
    "explain_controlled_shared_prefix": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Ground the explanation in the available evidence blocks below.
- When more than one evidence block is informative, connect them explicitly rather than discussing them separately.
- If some evidence blocks are weak, missing, or mismatched, do not force unsupported claims.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}
""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- Use the available evidence blocks below as the basis of the explanation.
- When more than one block is informative, connect them explicitly instead of discussing them in isolation.
- If some blocks provide only weak or mismatched support, keep the explanation conservative rather than forcing a strong fit.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}
""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- Ground the explanation in the available evidence blocks below.
- When multiple blocks are informative, explain how they align.
- When some blocks are weak or inconsistent, make that limitation explicit.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}
""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item and several evidence blocks.
- Do not invent details, and ignore empty or uninformative fields.
- Use the informative evidence blocks directly, and connect them when more than one matters.
- Do not force unsupported claims from weak or mismatched evidence.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}
""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat the available evidence blocks as the basis of the explanation.
- If more than one block is informative, ground the explanation in all of them and make the connection explicit.
- If some evidence is weak or mismatched, say so directly instead of overstating the match.
- Use concrete wording and avoid repetitive, generic phrasing.

[Recommended Item]
{item_title}
""",
    ],
    "sft_controlled_shared_prefix": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Ground the explanation in the available evidence blocks below.
- When more than one evidence block is informative, connect them explicitly rather than discussing them separately.
- If some evidence blocks are weak, missing, or mismatched, do not force unsupported claims.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}
""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- Use the available evidence blocks below as the basis of the explanation.
- When more than one block is informative, connect them explicitly instead of discussing them in isolation.
- If some blocks provide only weak or mismatched support, keep the explanation conservative rather than forcing a strong fit.
- If the available evidence does not support a strong match, it is acceptable to say that the item is a weak fit.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}
""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- Ground the explanation in the available evidence blocks below.
- When multiple blocks are informative, explain how they align.
- When some blocks are weak or inconsistent, make that limitation explicit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable recommendation.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}
""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item and several evidence blocks.
- Do not invent details, and ignore empty or uninformative fields.
- Use the informative evidence blocks directly, and connect them when more than one matters.
- When some evidence blocks are weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- Do not force unsupported claims from weak or mismatched evidence.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}
""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat the available evidence blocks as the basis of the explanation.
- If more than one block is informative, ground the explanation in all of them and make the connection explicit.
- If some evidence is weak or mismatched, say so directly instead of overstating the match.
- If the evidence does not provide convincing support, it is acceptable to state that the item is not a strong match.
- Use concrete wording and avoid repetitive, generic phrasing.

[Recommended Item]
{item_title}
""",
    ],
    "pseudo_gold_history_only": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Treat user history as the primary evidence.
- Write a detailed English explanation of why this item does or does not match the user.
- Refer to the user directly as "the user".
- When the history is informative, explicitly connect the recommendation to concrete history cues.
- If the available history is weak, partial, or loosely related, keep the explanation cautious instead of overstating the fit.
- If the history does not support the recommendation well, it is acceptable to say that the item is not a strong match.
- When the evidence is limited, still provide a short grounded explanation rather than refusing.
- Avoid generic praise, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- User history is the key evidence in this explanation.
- Explain why the recommended item does or does not fit the user.
- Refer to the user as "the user".
- When the history is informative, explicitly connect the recommendation to at least one concrete history cue.
- If the history provides only weak support, say so directly instead of forcing a strong match.
- If the evidence is limited, give a brief but grounded explanation rather than a refusal-style answer.
- Avoid generic recommendation language, unsupported praise, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user's history.
- Ground the explanation in that history whenever it is useful.
- Mention at least one concrete history cue when possible, and explain why it supports or weakens the recommendation.
- If the available history suggests only a partial match, make that limitation explicit.
- Do not reduce the answer to generic praise or a generic item description.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item and the user's history.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on the user's history.
- When the history is informative, connect it explicitly to the recommendation with concrete details.
- When the history is weak, missing, or not very informative, acknowledge that limitation rather than forcing the explanation.
- If the evidence does not support a strong match, it is acceptable to say that directly.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat the user's history as the primary evidence.
- If that history is informative, ground the explanation in it and make the connection explicit.
- If the available history provides weak support, keep the explanation modest rather than overstating the fit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable rationale.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
    ],
    "pseudo_gold_user_interest": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- User preference evidence is the most important evidence in this explanation.
- Write a detailed English explanation of why this item does or does not match the user.
- Refer to the user directly as "the user".
- When user preference evidence is informative, explicitly connect the recommendation to concrete user-side cues.
- Do not rely mainly on generic history patterns when clear user-side evidence is available.
- If the user-side evidence is weak, partial, or mismatched, keep the explanation cautious instead of forcing a positive match.
- When the evidence is limited, still provide a short grounded explanation rather than refusing.
- Avoid generic praise, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- User-side evidence is the key evidence in this explanation.
- Explain why the recommended item does or does not fit the user.
- Refer to the user as "the user".
- When user preference evidence is informative, explicitly connect the recommendation to at least one concrete cue from that evidence.
- Do not lean mainly on generic history patterns when the user-side evidence is clear.
- If the user-side evidence is weak or mismatched, say so directly instead of forcing a strong fit.
- If the evidence is limited, give a brief but grounded explanation rather than a refusal-style answer.
- Avoid generic recommendation language, unsupported praise, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user preference evidence.
- Ground the explanation in that evidence whenever it is useful.
- Mention at least one concrete user-side cue when possible, and explain why it supports or weakens the recommendation.
- If the user-side evidence is unavailable, weak, or inconsistent with the item, make that limitation explicit.
- Do not reduce the answer to generic praise or a generic item description.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, the user's history, and user preference evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on the user preference evidence.
- When that evidence is informative, connect it explicitly to the recommendation with concrete details.
- When the user-side evidence is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the evidence does not support a strong match, it is acceptable to say that directly.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user preference evidence as the primary evidence.
- If that evidence is informative, ground the explanation in it and make the connection explicit.
- If the available user-side evidence provides weak or mismatched support, keep the explanation modest rather than overstating the fit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable rationale.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
    ],
    "pseudo_gold_item_feature": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Item feature evidence is the most important evidence in this explanation.
- Write a detailed English explanation of why this item does or does not match the user.
- Refer to the user directly as "the user".
- When item feature evidence is informative, explicitly connect the recommendation to concrete item-side cues.
- Do not turn the answer into a generic product introduction.
- If the available user history provides only weak support, keep the explanation cautious instead of overstating the fit.
- When the evidence is limited, still provide a short grounded explanation rather than refusing.
- Avoid generic praise, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Item-side evidence is the key evidence in this explanation.
- Explain why the recommended item does or does not fit the user.
- Refer to the user as "the user".
- When item feature evidence is informative, explicitly connect the recommendation to at least one concrete item-side cue.
- Do not rewrite the answer as a generic product summary.
- If the available history provides only weak support, say so directly instead of forcing a strong fit.
- If the evidence is limited, give a brief but grounded explanation rather than a refusal-style answer.
- Avoid generic recommendation language, unsupported praise, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the item feature evidence.
- Ground the explanation in that evidence whenever it is useful.
- Mention at least one concrete item-side cue when possible, and explain why it supports or weakens the recommendation.
- If the available history offers only weak support, make that limitation explicit.
- Do not reduce the answer to generic praise or a generic item description.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, the user's history, and item feature evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on the item feature evidence.
- When that evidence is informative, connect it explicitly to the recommendation with concrete details.
- When the available history is weak, missing, or not very informative, acknowledge that limitation rather than forcing the explanation.
- If the evidence does not support a strong match, it is acceptable to say that directly.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat item feature evidence as the primary evidence.
- If that evidence is informative, ground the explanation in it and make the connection explicit.
- If the available history provides weak support, keep the explanation modest rather than overstating the fit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable rationale.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
    ],
    "pseudo_gold_joint": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- User preference evidence and item feature evidence are the most important evidence. Prioritize them over generic wording.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Explicitly ground the explanation in both user-side evidence and item-side evidence whenever both are informative.
- Do not let the explanation collapse into an item-only description when meaningful user preference evidence is available.
- When both evidence sources are informative, mention at least one concrete user-side cue and at least one concrete item-side cue, and explain how they connect.
- If the user-side evidence is weak or mismatched, do not force a connection; state that the user-side support is limited and rely on the supported item-side evidence instead.
- If the user-side evidence is unavailable or not informative, make that limitation explicit instead of pretending that both sides support the recommendation equally.
- If neither the user preference evidence nor the item feature evidence supports a convincing match, it is acceptable to explicitly say that the item is not a strong match for the user.
- When the evidence is limited, still give a short, cautious explanation based on the best supported cues instead of defaulting to a refusal-style answer.
- Do not say that no explanation is possible unless the evidence is completely unusable.
- Do not turn a mismatch into a positive recommendation by using generic praise such as high-quality, versatile, useful, or excellent choice unless the evidence clearly supports that fit.
- Do not merely rewrite the item feature evidence as a generic product description.
- Do not use vague user claims such as the user values quality, reliability, convenience, or versatility unless those claims are directly supported by the provided user preference evidence.
- When the evidence is weak or conflicting, explain the mismatch directly rather than inventing a favorable rationale.
- When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Avoid speculative preference inference.
- Do not enumerate unsupported preference labels.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- User-side evidence and item-side evidence are the key evidence. Prioritize them over generic recommendation language.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- When user preference evidence and item feature evidence are both informative, explicitly connect at least one concrete cue from each side.
- If the user-side evidence is weak, limited, or mismatched, say so directly instead of forcing a positive explanation.
- If the item-side evidence is informative but the user-side support is weak, rely on the supported item-side evidence without pretending the match is strong.
- If neither side supports a convincing fit, it is acceptable to say that the match is weak.
- When the evidence is limited, provide a brief and cautious explanation based on the best available cues instead of falling back to a refusal-style response.
- Do not say that an explanation is impossible unless the evidence is completely unusable.
- Do not rewrite the item feature evidence into a generic product introduction.
- Do not use unsupported claims such as the user values quality, convenience, reliability, or versatility unless those claims are directly grounded in the provided user evidence.
- Avoid speculative preference inference.
- Do not enumerate unsupported preference labels.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user preference evidence and the item feature evidence.
- Ground the explanation in both whenever both are useful.
- Mention at least one concrete user-side cue and one concrete item-side cue when possible, and explain how they align.
- If the user evidence is unavailable, weak, or inconsistent with the item evidence, make that limitation explicit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable recommendation.
- When the evidence is weak, give a short and cautious explanation using the best supported cues rather than defaulting to a refusal-style answer.
- Only say that no explanation can be given when the evidence is completely unusable.
- Do not reduce the answer to generic praise or a generic item description.
- Do not attribute broad preferences such as quality, convenience, or reliability to the user unless the evidence directly supports them.
- Avoid speculative preference inference.
- Do not enumerate unsupported preference labels.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user-side evidence, and item-side evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on user preference evidence and item feature evidence.
- When both are informative, connect them explicitly with concrete details.
- When one side is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- When the evidence is limited, still provide a brief, cautious explanation using the strongest available cues instead of giving a refusal-style response.
- Avoid saying that no explanation is possible unless the evidence is completely unusable.
- Do not turn the answer into a generic product summary.
- Do not use vague claims about what the user values unless the user evidence supports those claims directly.
- Avoid speculative preference inference.
- Do not enumerate unsupported preference labels.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user preference evidence and item feature evidence as the primary evidence.
- If both are informative, ground the explanation in both and make the connection explicit.
- If the user-side evidence is weak or does not align well with the item, say that directly and rely only on supported evidence.
- If neither side provides convincing support, it is acceptable to state that the item is not a strong match.
- When the evidence is limited, provide a short and cautious explanation based on the strongest available cues instead of defaulting to a refusal-style answer.
- Do not say that an explanation cannot be given unless the evidence is completely unusable.
- Do not simply paraphrase the item feature evidence into a generic description.
- Do not use unsupported claims such as the user values quality, reliability, convenience, or versatility unless those traits are clearly supported by the user evidence.
- Avoid speculative preference inference.
- Do not enumerate unsupported preference labels.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
    ],
    "sft_history_only": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Treat user history as the primary evidence in this explanation.
- When the history is informative, explicitly connect the recommendation to concrete history cues.
- If the available history is weak, partial, or loosely related, keep the explanation cautious instead of overstating the fit.
- It is acceptable to explicitly say that the item is not a strong match for the user when the history does not support the recommendation.
- Do not turn a weak match into a positive recommendation by using generic praise such as high-quality, versatile, useful, or excellent choice unless the history clearly supports that fit.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- Use user history as the primary evidence in this explanation.
- When the history is informative, explicitly connect the recommendation to at least one concrete past interaction cue.
- If the history provides only weak, limited, or mismatched support, say so directly and keep the explanation conservative.
- If the evidence does not support a strong fit, it is acceptable to say that the item is a weak match.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user's history.
- Ground the explanation in that history whenever it is useful.
- Mention at least one concrete history cue when possible, and explain why it supports or weakens the recommendation.
- If the history is unavailable, weak, or inconsistent with the recommendation, make that limitation explicit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable recommendation.
- Do not reduce the answer to generic praise or a generic item description.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item and the user's history.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on the user history.
- When that history is informative, connect it explicitly to the recommendation with concrete details.
- When the available history is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- Do not turn the answer into a generic product summary.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user history as the primary evidence.
- If that history is informative, ground the explanation in it and make the connection explicit.
- If the history is weak or does not align well with the item, say that directly instead of overstating the match.
- If the evidence does not provide convincing support, it is acceptable to state that the item is not a strong match.
- Do not use unsupported claims about the user's preferences unless those claims are clearly supported by the history.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[Output]
Return only:
answer: <explanation>""",
    ],
    "sft_user_interest": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- User preference evidence is the most important evidence in this explanation.
- The explanation must explicitly connect the recommendation to the provided user preference evidence whenever that evidence is informative.
- Do not rely mainly on generic history patterns when clear user preference evidence is available.
- If the user-side evidence is weak, narrow, or mismatched, keep the explanation conservative instead of forcing a connection.
- It is acceptable to explicitly say that the item is not a strong match for the user when the provided user preference evidence does not support the recommendation.
- Do not turn a mismatch into a positive recommendation by using generic praise such as high-quality, versatile, useful, or excellent choice unless the evidence clearly supports that fit.
- When the evidence does not support a good match, explain the mismatch directly and briefly rather than inventing a favorable rationale.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- User preference evidence is the primary evidence in this explanation.
- When the provided user preference evidence is informative, explicitly connect the recommendation to at least one concrete user-side cue.
- Do not lean mainly on generic history patterns when clear user-side evidence is available.
- If the user-side evidence is weak, limited, or mismatched, say so directly and keep the explanation conservative.
- If the evidence does not support a strong fit, it is acceptable to say that the item is a weak match.
- Do not use unsupported claims such as the user values quality, convenience, reliability, or versatility unless those claims are directly grounded in the provided user evidence.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user preference evidence.
- Ground the explanation in that evidence whenever it is useful.
- Mention at least one concrete user-side cue when possible, and explain why it supports or weakens the recommendation.
- If the user evidence is unavailable, weak, or inconsistent with the recommendation, make that limitation explicit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable recommendation.
- Do not reduce the answer to generic praise or a generic item description.
- Do not attribute broad preferences such as quality, convenience, or reliability to the user unless the evidence directly supports them.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user history, and user preference evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on user preference evidence.
- When that evidence is informative, connect it explicitly to the recommendation with concrete details.
- When the user-side evidence is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- Do not turn the answer into a generic product summary.
- Do not use vague claims about what the user values unless the user evidence supports those claims directly.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user preference evidence as the primary evidence.
- If that evidence is informative, ground the explanation in it and make the connection explicit.
- If the user-side evidence is weak or does not align well with the item, say that directly instead of overstating the match.
- If the evidence does not provide convincing support, it is acceptable to state that the item is not a strong match.
- Do not use unsupported claims such as the user values quality, reliability, convenience, or versatility unless those traits are clearly supported by the user evidence.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Output]
Return only:
answer: <explanation>""",
    ],
    "sft_item_feature": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- Use the item-side evidence as the primary anchor.
- Do not write a generic product description or a generic sales pitch.
- The explanation must connect the item features to why the item is suitable, useful, or appealing for the user.
- Do not merely list item traits without explaining their user-side value.
- If the available history provides only weak support, keep the explanation modest instead of overstating the fit.
- When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- Item feature evidence is the primary anchor in this explanation.
- When the item feature evidence is informative, explicitly connect at least one concrete item-side cue to the match.
- Do not turn the answer into a generic product introduction or sales-style summary.
- If the available history provides only weak support, keep the explanation conservative rather than overstating the fit.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the item feature evidence.
- Ground the explanation in that evidence whenever it is useful.
- Mention at least one concrete item-side cue when possible, and explain why it supports or weakens the recommendation.
- If the available history offers only weak support, make that limitation explicit instead of forcing a strong fit.
- Do not reduce the answer to a generic item summary or generic praise.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user history, and item feature evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on item feature evidence.
- When that evidence is informative, connect it explicitly to the recommendation with concrete details.
- When the available history is weak, missing, or not very informative, acknowledge that limitation rather than forcing the explanation.
- Do not turn the answer into a generic product summary.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat item feature evidence as the primary evidence.
- If that evidence is informative, ground the explanation in it and make the connection explicit.
- If the available history provides only weak support, keep the explanation modest rather than overstating the fit.
- Do not simply paraphrase the item feature evidence into a generic description.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
    ],
    "sft_joint": [
        """[Task]
Write a high-quality recommendation explanation using the provided evidence.

[Constraints]
- Use only the evidence below. Do not invent details.
- Ignore empty, missing, or uninformative fields.
- User preference evidence and item feature evidence are the most important evidence. You should prioritize them over generic wording.
- Write a detailed English explanation of why this item matches the user.
- Refer to the user directly as "the user".
- The explanation should explicitly ground itself in both user-side evidence and item-side evidence whenever both are informative.
- Do not let the explanation collapse into an item-only description when meaningful user preference evidence is available.
- When both evidence sources are informative, mention at least one concrete user-side cue and at least one concrete item-side cue, and explain how they connect.
- If the user-side evidence is weak or mismatched, do not force a connection; state that the user-side support is limited and rely on the supported item-side evidence instead.
- If neither the user preference evidence nor the item feature evidence supports a convincing match, it is acceptable to explicitly say that the item is not a strong match for the user.
- Do not turn a mismatch into a positive recommendation by using generic praise such as high-quality, versatile, useful, or excellent choice unless the evidence clearly supports that fit.
- When the evidence is weak or conflicting, explain the mismatch directly rather than inventing a favorable rationale.
- Do not merely rewrite the item feature evidence as a generic product description.
- Do not use vague user claims such as the user values quality, reliability, convenience, or versatility unless those claims are directly supported by the provided user preference evidence.
- If the user-side evidence is unavailable or not informative, make that limitation explicit instead of pretending that both sides support the recommendation equally.
- When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
- Integrate the matching analysis naturally into the explanation.
- You may use more than one paragraph when it makes the explanation clearer.
- Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a grounded recommendation explanation using only the provided evidence.

[Constraints]
- Do not invent details. Ignore empty, missing, or uninformative fields.
- User-side evidence and item-side evidence are the key evidence. Prioritize them over generic recommendation language.
- Explain why the recommended item does or does not match the user.
- Refer to the user as "the user".
- When user preference evidence and item feature evidence are both informative, explicitly connect at least one concrete cue from each side.
- If the user-side evidence is weak, limited, or mismatched, say so directly instead of forcing a positive explanation.
- If the item-side evidence is informative but the user-side support is weak, rely on the supported item-side evidence without pretending the match is strong.
- If neither side supports a convincing fit, it is acceptable to say that the match is weak.
- Do not rewrite the item feature evidence into a generic product introduction.
- Do not use unsupported claims such as the user values quality, convenience, reliability, or versatility unless those claims are directly grounded in the provided user evidence.
- Avoid generic praise, unsupported analogies, and repetition.
- You may use multiple paragraphs if that makes the explanation clearer.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Produce a detailed English explanation for the recommendation.

[Constraints]
- Use only the provided evidence. Do not add unsupported details.
- Ignore missing or uninformative fields.
- The most important evidence is the user preference evidence and the item feature evidence.
- Ground the explanation in both whenever both are useful.
- Mention at least one concrete user-side cue and one concrete item-side cue when possible, and explain how they align.
- If the user evidence is unavailable, weak, or inconsistent with the item evidence, make that limitation explicit.
- If the evidence suggests a poor fit, say that directly instead of forcing a favorable recommendation.
- Do not reduce the answer to generic praise or a generic item description.
- Do not attribute broad preferences such as quality, convenience, or reliability to the user unless the evidence directly supports them.
- Keep the wording concrete, natural, and non-repetitive.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Write a recommendation explanation that stays strictly grounded in the provided evidence.

[Constraints]
- You are given a recommended item, user-side evidence, and item-side evidence.
- Do not invent details, and ignore empty or uninformative fields.
- The explanation should focus primarily on user preference evidence and item feature evidence.
- When both are informative, connect them explicitly with concrete details.
- When one side is weak, missing, or mismatched, acknowledge that limitation rather than forcing the explanation.
- If the available evidence does not support a strong match, it is acceptable to say that the item is not a strong fit for the user.
- Do not turn the answer into a generic product summary.
- Do not use vague claims about what the user values unless the user evidence supports those claims directly.
- Avoid boilerplate, unsupported praise, and repetition.
- Multiple paragraphs are allowed if they improve clarity.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
        """[Task]
Explain why the recommended item matches or fails to match the user, using only the provided evidence.

[Constraints]
- Do not invent details. Ignore missing, empty, or uninformative evidence.
- Treat user preference evidence and item feature evidence as the primary evidence.
- If both are informative, ground the explanation in both and make the connection explicit.
- If the user-side evidence is weak or does not align well with the item, say that directly and rely only on supported evidence.
- If neither side provides convincing support, it is acceptable to state that the item is not a strong match.
- Do not simply paraphrase the item feature evidence into a generic description.
- Do not use unsupported claims such as the user values quality, reliability, convenience, or versatility unless those traits are clearly supported by the user evidence.
- Use concrete wording and avoid boilerplate, unsupported traits, and repetitive phrasing.

[Recommended Item]
{item_title}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Item Feature Evidence]
{item_feature}

[Output]
Return only:
answer: <explanation>""",
    ],
    "eval_llm_score": [
        """[Task]
Evaluate the quality of the recommendation explanation using the provided evidence.

[Constraints]
- Interpret references to the user in third person, and prefer wording that directly refers to "the user".
- User preference evidence and recommended item feature evidence are the most important parts of this evaluation and should carry more weight than general writing quality.
- You must explicitly check whether the explanation uses those evidence sources in a sensible way.
- If one side is ignored without a clear reason, or if the explanation forces an unnatural connection, you should lower the score.
- If item-side support stays at the level of the item title or product name without meaningful use of broader item-feature evidence, you should lower the score.
- Relevance, Faithfulness, Plausibility, Helpfulness, and Overall should depend mainly on how well the explanation uses user preference evidence and item feature evidence.
- The explanation must make meaningful use of at least one of these two evidence types.
- If it does not make meaningful use of either evidence type, Relevance, Faithfulness, Plausibility, Helpfulness, and Overall must be very low.
- The explanation cannot receive a high Overall score if it only sounds fluent but does not connect to the evidence.
- High scores should be reserved for explanations that accurately use both evidence types, or strongly and faithfully use one when the other side is clearly unavailable or weak.
- If the evidence does not support a convincing recommendation, it is acceptable for the explanation to say the item is not a strong match for the user.
- If the explanation turns weak or unsupported evidence into a positive recommendation by relying on generic praise such as high-quality, versatile, useful, or excellent choice, lower Relevance, Faithfulness, and Overall substantially.
- Evaluate the explanation along six dimensions: relevance, coherence, faithfulness, plausibility, helpfulness, and overall.
- Give an integer score from 0 to 10 for each dimension.

[Recommended Item]
{item_title}

[System Explanation]
{explanation}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Recommended Item Feature Evidence]
{item_feature}

[Output]
You must respond in exactly six lines and nothing else using this exact format:
relevance: <integer 0-10>
coherence: <integer 0-10>
faithfulness: <integer 0-10>
plausibility: <integer 0-10>
helpfulness: <integer 0-10>
overall: <integer 0-10>""",
        """[Task]
Evaluate the recommendation explanation as an expert judge.

[Constraints]
- Prefer wording that refers directly to "the user".
- User preference evidence and recommended item feature evidence are the primary basis for this evaluation.
- Check whether the explanation uses these evidence sources faithfully and meaningfully rather than relying on generic recommendation language.
- If the explanation ignores one informative evidence source, overstates a weak match, or uses only the item title instead of broader item-feature evidence, the score should be lower.
- Relevance, Faithfulness, Plausibility, Helpfulness, and Overall depend mainly on evidence use.
- Fluent writing alone is not enough for a high score.
- Honest acknowledgment of mismatch is better than unsupported positivity.
- Generic praise without evidence support should be penalized.
- Score the explanation on these six dimensions: relevance, coherence, faithfulness, plausibility, helpfulness, overall.
- Each score must be an integer from 0 to 10.

[Recommended Item]
{item_title}

[System Explanation]
{explanation}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Recommended Item Feature Evidence]
{item_feature}

[Output]
Respond in exactly six lines and nothing else, using this exact format:
relevance: <integer 0-10>
coherence: <integer 0-10>
faithfulness: <integer 0-10>
plausibility: <integer 0-10>
helpfulness: <integer 0-10>
overall: <integer 0-10>""",
        """[Task]
Rate the quality of the recommendation explanation using the provided evidence.

[Constraints]
- Interpret references to the user in third person and prefer direct references to "the user".
- Focus primarily on whether the explanation is grounded in user preference evidence and recommended item feature evidence.
- If the explanation sounds polished but does not use those evidence sources meaningfully, it should not receive high scores.
- If it relies only on the item title, product name, or shallow item restatement, lower the item-side-related scores.
- If the evidence is weak or mismatched, a cautious explanation can still score well when it is honest and faithful.
- Rate the explanation on six dimensions: Relevance, Coherence, Faithfulness, Plausibility, Helpfulness, and Overall.
- Each score must be an integer from 0 to 10.

[Recommended Item]
{item_title}

[System Explanation]
{explanation}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Recommended Item Feature Evidence]
{item_feature}

[Output]
Return exactly six lines and nothing else in this format:
relevance: <integer 0-10>
coherence: <integer 0-10>
faithfulness: <integer 0-10>
plausibility: <integer 0-10>
helpfulness: <integer 0-10>
overall: <integer 0-10>""",
        """[Task]
Judge the recommendation explanation using the provided evidence.

[Constraints]
- Use evidence quality rather than writing style as the main basis for scoring.
- User preference evidence and recommended item feature evidence are the key evidence sources.
- You should check whether the explanation connects to them sensibly, avoids hallucination, and avoids forcing a positive recommendation when the evidence is weak.
- If the explanation uses only generic recommendation wording or stays at the level of the item title, the evidence-based scores should be low.
- Evaluate six dimensions: relevance, coherence, faithfulness, plausibility, helpfulness, and overall.
- For each dimension, give an integer from 0 to 10.

[Recommended Item]
{item_title}

[System Explanation]
{explanation}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Recommended Item Feature Evidence]
{item_feature}

[Output]
Return exactly six lines and nothing else using this exact format:
relevance: <integer 0-10>
coherence: <integer 0-10>
faithfulness: <integer 0-10>
plausibility: <integer 0-10>
helpfulness: <integer 0-10>
overall: <integer 0-10>""",
        """[Task]
Act as an expert evaluator for recommendation explanations.

[Constraints]
- Prefer wording that directly refers to "the user".
- This evaluation should prioritize evidence use over surface fluency.
- User preference evidence and recommended item feature evidence are the most important evidence sources.
- High scores require faithful and meaningful use of at least one of them, and the best scores require strong use of both when both are informative.
- If the explanation ignores important evidence, invents support, overstates a weak fit, or reduces item-side support to the item title alone, lower the score.
- Score six dimensions from 0 to 10 as integers: relevance, coherence, faithfulness, plausibility, helpfulness, overall.

[Recommended Item]
{item_title}

[System Explanation]
{explanation}

[User History]
{history}

[User Preference Evidence]
{user_interest}

[Recommended Item Feature Evidence]
{item_feature}

[Output]
Return exactly six lines and nothing else in this format:
relevance: <integer 0-10>
coherence: <integer 0-10>
faithfulness: <integer 0-10>
plausibility: <integer 0-10>
helpfulness: <integer 0-10>
overall: <integer 0-10>""",
    ],
    "interest_selector_llm": [
        """[Task]
Select the most relevant user interest points for explaining the recommended item.

[Selection Goal]
- Choose the interest points that are most useful for explaining why the recommended item matches or does not match the user.
- Prefer stable, specific preferences over generic or weak statements.
- Do not select interests that only weakly connect to the item.
- If the evidence is weak, choose the least-bad supported options instead of inventing new support.

[Recommended Item]
{item_title}

[User History]
{history}

[Recommended Item Feature Evidence]
{item_feature}

[Candidate User Interest Points]
{candidate_user_interest_points}

[Output]
Return only valid JSON in this format:
{{"selected_numbers": [1, 2, 3]}}

Rules:
- Select at most {topk} numbers.
- Use only numbers that appear in the candidate list.
- Keep the order from most relevant to less relevant.
""",
        """[Task]
Act as an evidence selector for recommendation explanation.

[Selection Goal]
- From the candidate user interest points, choose the ones that best support explaining the recommended item.
- Prioritize concrete and discriminative interests.
- Avoid broad, generic, or weakly connected interests.
- If only limited evidence exists, keep the selection conservative.

[Recommended Item]
{item_title}

[User History]
{history}

[Recommended Item Feature Evidence]
{item_feature}

[Candidate User Interest Points]
{candidate_user_interest_points}

[Output]
Return only valid JSON in this format:
{{"selected_numbers": [1, 2, 3]}}

Rules:
- Select at most {topk} numbers.
- Use only numbers that appear in the candidate list.
- Keep the order from most relevant to less relevant.
""",
        """[Task]
Identify the best user interest evidence for the recommendation.

[Selection Goal]
- Select the candidate interest points that are most relevant for explaining why the item fits or does not fit the user.
- Prefer strong, stable, and item-relevant preferences.
- Do not select interests that merely sound plausible without clear support from the item-side evidence or history.
- If support is weak, return only the most defensible options.

[Recommended Item]
{item_title}

[User History]
{history}

[Recommended Item Feature Evidence]
{item_feature}

[Candidate User Interest Points]
{candidate_user_interest_points}

[Output]
Return only valid JSON in this format:
{{"selected_numbers": [1, 2, 3]}}

Rules:
- Select at most {topk} numbers.
- Use only numbers that appear in the candidate list.
- Keep the order from most relevant to less relevant.
""",
        """[Task]
Choose user interest points that should be used as evidence in a recommendation explanation.

[Selection Goal]
- Select only the candidate interests that meaningfully help explain the recommendation.
- Favor specific and informative preferences over generic preferences.
- Avoid selecting interests that have only a loose or superficial connection to the item.
- If the evidence is mixed, prefer precision over coverage.

[Recommended Item]
{item_title}

[User History]
{history}

[Recommended Item Feature Evidence]
{item_feature}

[Candidate User Interest Points]
{candidate_user_interest_points}

[Output]
Return only valid JSON in this format:
{{"selected_numbers": [1, 2, 3]}}

Rules:
- Select at most {topk} numbers.
- Use only numbers that appear in the candidate list.
- Keep the order from most relevant to less relevant.
""",
        """[Task]
Select the most useful user preference evidence for the recommended item.

[Selection Goal]
- Choose the candidate interest points that provide the strongest support for the explanation.
- Prefer item-relevant, non-generic, stable user preferences.
- Exclude weak, overly broad, or poorly grounded interests.
- If the match is weak, return only the best-supported candidates rather than forcing a larger set.

[Recommended Item]
{item_title}

[User History]
{history}

[Recommended Item Feature Evidence]
{item_feature}

[Candidate User Interest Points]
{candidate_user_interest_points}

[Output]
Return only valid JSON in this format:
{{"selected_numbers": [1, 2, 3]}}

Rules:
- Select at most {topk} numbers.
- Use only numbers that appear in the candidate list.
- Keep the order from most relevant to less relevant.
""",
    ],
}
