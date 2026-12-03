# Repository Guidelines

For all tasks in this repository, use **Google ADK** (Agent Development Kit) and **`google-agents-cli`** (`agents-cli`).

## Required Workflow
- Follow the `google-agents-cli-workflow` skill lifecycle (`Phase 0` clarify/spec -> `Phase 1` study recipes -> `Phase 2` scaffold -> `Phase 3` build -> `Phase 4` evaluate -> `Phase 5` deploy -> `Phase 6` publish -> `Phase 7` observe).
- Use `agents-cli scaffold create` (or `agents-cli scaffold enhance`) to set up agent projects with Google ADK rather than hand-rolling project boilerplate.
- Follow the companion `google-agents-cli-*` skills (`google-agents-cli-scaffold`, `google-agents-cli-adk-code`, `google-agents-cli-eval`, `google-agents-cli-deploy`, `google-agents-cli-observability`, `google-agents-cli-publish`) before each respective phase.
- Use `uv` to run Python commands and `agents-cli eval` to validate agent behavior.
