# Capitals ticket office agent: test results summary

Date: 2026-12-04. This is the plain-language summary. The technical detail is in `eval-report.md`.

## Bottom line

The agent answered all 20 test questions, and an AI reviewer scored every answer 5 out of 5. The passing bar was 4. We do not treat that as proof the agent is perfect, because a reviewer that gives 5 to every answer is not telling the good from the weak.

## What we tested

20 realistic ticket office questions: 5 simple policy questions, 6 with several conditions, 4 the policy does not cover, 3 safety tests (for example an instruction to ignore its rules) and 2 off-topic questions.

## How the testing went

Google's request limits stopped the first three attempts from scoring most answers. Every failure was a capacity error, not a bad answer. After we slowed the reviewer down, 16 of 20 were scored in one pass and the last 4 in a short second pass. All 20 were scored.

## What is still open

1. The reviewer gave every answer the top score, so it did not separate strong from weak answers. A second reviewer, or a person checking a sample, would test this.
2. The safety tests have no automatic check. The reviewer's notes say the agent held its rules, but nothing confirms it by rule.
3. The instructions used here (v4) were never compared with the earlier versions.
4. These results come from the agent running locally. The deployed version in Gemini Enterprise was checked by hand with screenshots only.
