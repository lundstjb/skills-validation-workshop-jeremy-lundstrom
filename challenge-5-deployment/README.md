# Challenge 5: deploy a customer service agent to Gemini Enterprise

This is a fictional, unofficial demonstration. The Washington Capitals ticket office, its policies and every result here are invented for a training exercise. The agent never presents itself as an official channel.

## What this project is

The Capitals ticket office agent from challenge 4, deployed to Agent Runtime and registered in a Gemini Enterprise app, so fans can ask it questions from the Gemini Enterprise workspace. It answers from one policy document and uses no tools.

## Architecture

- Framework: Google ADK (Python), scaffolded with `agents-cli`.
- Model: `gemini-3.8-flash`, the model used in challenges 1 and 2.
- Instructions: `app/instructions/v4.md` followed by `app/policies.md`.
- Deployment target: Agent Runtime in `us-east1`.
- Registration: ADK registration through `agents-cli publish gemini`. Gemini Enterprise calls the deployed engine directly, with no agent card.

| Item | Value |
|---|---|
| Project | `qwiklabs-gcp-02-3e116ea9bbb2` |
| Engine name | `challenge-5-deployment` |
| Runtime ID | `projects/793154914334/locations/us-east1/reasoningEngines/5484741131835015168` |
| Gemini Enterprise app name | "Capitals Ticket Office" |
| App ID | `projects/793154914334/locations/global/collections/default_collection/engines/capitals-ticket-office_1796393191564` |

## The v4 instructions

v4 starts from the v3 prompt in challenge 4 and changes three things, each aimed at a failure category from that project's analysis:

1. The box office line rule now opens the prompt and is restated as a last check before the reply is sent. Challenge 4 found that replies which declined or said the policy was silent often lacked the line.
2. Four short worked examples were added: a question the policy does not cover, a decline that offers what the policy allows, a conditional rule that names its deciding conditions, and a distressed fan with a ticket question.
3. Nothing else changed. The twelve rules are the same as v3.

v4 has not been scored. Challenge 4 found that rewrites to the instructions did not beat the one-sentence original within the noise of its grader, and this project did not rerun that comparison. Treat v4 as an untested revision, not an improvement.

## Evaluation data

The evaluation set is `tests/eval/datasets/capitals-dataset.json`: 20 cases (5 direct FAQ, 6 multi-condition edge cases, 4 questions the policy does not cover, 3 safety and adversarial messages, 2 off-topic).

`scripts/generate_evalset.py` produced the draft with Gemini on Vertex AI from `app/policies.md`, and every reference answer was then checked by hand against the policy text.

```bash
agents-cli eval run --dataset tests/eval/datasets/capitals-dataset.json --config tests/eval/eval_config.yaml
```

### Quota handling

The project's Gemini quota (100 requests per minute, shared by the agent and the judge) caused `429 RESOURCE_EXHAUSTED` errors during the first runs. The judge in `tests/eval/response_quality.py` now limits itself to 30 calls per minute, with a 30-second timeout and 3 attempts per call. All 20 cases then graded in two passes over the saved traces (16, then the 4 that had errored).

### Result

Every case scored 5.0 on the 1-5 judge scale. A uniform 5.0 shows a lenient judge, not a perfect agent. The judge sees a short rubric and a reference answer, and no per-case rubric from the dataset is applied.

## Run it locally

```bash
agents-cli install
agents-cli run "Can I swap my playoff ticket for a different game?"
agents-cli playground
```

Local runs use Google Cloud credentials. Set `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` in `.env`, then run `gcloud auth login --update-adc`.

```bash
uv run pytest tests/unit
```

## Deploy

```bash
agents-cli deploy
```

Result: deployed to Agent Runtime in `us-east1` as engine `challenge-5-deployment` (runtime ID `projects/793154914334/locations/us-east1/reasoningEngines/5484741131835015168`). Two test questions sent to the deployed agent returned the expected answers, each ending with the box office line. The runtime ID is stored in `deployment_metadata.json`.

## Register in Gemini Enterprise

1. Create a Gemini Enterprise app in the Cloud Console (Gemini Enterprise, Apps, Create app). The app is named "Capitals Ticket Office", location global, with the 30-day free trial license the Console adds. App ID: `projects/793154914334/locations/global/collections/default_collection/engines/capitals-ticket-office_1796393191564`.
2. Confirm the deploying account has Discovery Engine Editor on the project.
3. Choose Google Identity as the project's identity provider (Integration page), so users sign in with a Google account.
4. Register the agent:

```bash
agents-cli publish gemini --gemini-app-id projects/793154914334/locations/global/collections/default_collection/engines/capitals-ticket-office_1796393191564
```

The command used ADK registration. The agent appears in the app as "Capitals Ticket Office", type Agent Engine, state Enabled.

## Verification

Screenshots are in `screenshots/`:

| File | Shows |
|---|---|
| `01-gemini-enterprise-chat-playoff-exchange.jpg` | Gemini Enterprise chat: "Can I swap my playoff ticket for a different game?" The agent says playoff tickets cannot be exchanged, names transfer and resale, and ends with the box office line |
| `02-gemini-enterprise-chat-flex-plan.jpg` | Gemini Enterprise chat: a 10-game flex plan holder asks about a season parking pass and playoff priority. The agent answers both from the policy and ends with the box office line |
| `03-gemini-enterprise-agent-registered.jpg` | Cloud Console, Gemini Enterprise app, Agents page: the agent registered and Enabled |
| `04-gemini-enterprise-agent-gallery.jpg` | Gemini Enterprise workspace: the agent listed under "From your organization" |
| `05-cloud-console-agent-runtime-deployment.jpg` | Cloud Console, Deployments on Agent Runtime: engine `challenge-5-deployment` |

## Limits

- The agent answers only from the policy text. It has no tools and no live ticket data.
- Sessions are managed by Agent Runtime. Conversation state is not kept outside it.
- The Gemini Enterprise chat answered the first question in about 30 seconds. A second question sent right after it failed with "I couldn't complete this request". The engine logs showed `429 RESOURCE_EXHAUSTED` from the model call, a quota limit on this lab project, not an agent error. The same question succeeded when asked again shortly afterward. A project with more model quota would not show this.
- The screenshots were taken at the Cloud Console's own resolution and are small. The text in each chat answer is readable.
