# AWS Agent Toolkit: use of the aws-amplify skill

How the AWS Agent Toolkit's `aws-amplify` skill was used to set up, deploy and
check the LeftOut app on AWS Amplify Gen 3 Hosting. Taken from the Claude Code
session logs on the author's machine. Times are Pacific Standard Time (PST).
Command outputs are not included.

The skill was installed with the Agent Toolkit on December 8, 2026 (about
7:07 PM) and confirmed visible to Claude Code at 7:16 PM. It was loaded twice
that evening (no other skill was loaded), and once more on December 9 to check
a deployment (section 3). Screenshots: [`agent-toolkit-evidence/`](../agent-toolkit-evidence/README.md).

## 1. Create and deploy the app: December 8, 2026, from 7:31 PM

The author asked Claude Code to "Use the aws-amplify skill from the AWS Agent
Toolkit for this task" to create the first version of the LeftOut web app.

| Time (PST) | Step |
|---|---|
| 7:31 PM | Skill loaded; its getting-started, git and app-setup guides read |
| 7:31 PM | `aws amplifygen3 help` |
| 7:40 PM | AWS sign-in checked; `aws amplifygen3 app list --region us-east-2` |
| 7:41 PM | `aws amplifygen3 create --name leftout --region us-east-2` |
| 7:42 PM | `aws amplifygen3 app edit --app leftout --root-dir app --git https://github.com/efchea1/trial-eligibility-lens --git-branch main --region us-east-2` |
| 7:46 PM | Web app v1 committed (React + Vite + TypeScript, `app/amplify.jsonc`) |
| 8:02 PM | `aws amplifygen3 app edit` run again with the same settings |
| 8:04 PM | Skill's deployment guide read; `aws amplifygen3 deployment list --app leftout --env production --region us-east-2` |
| 8:04 PM | `aws amplifygen3 app get --app leftout --region us-east-2` |
| 8:05 PM | Live site checked: https://leftout.amplify.app/ |
| 8:22 PM, 8:43 PM | `aws amplifygen3 deployment list …` after later pushes; the five data files checked on the live site |

## 2. Check a deployment and design the refresh: December 8, 11:59 PM, to December 9, 12:28 AM

The skill was loaded with the task "Gen 3: check deployment status of app
'leftout' in us-east-2 after a git push to main".

| Time (PST) | Step |
|---|---|
| 11:59 PM | Skill loaded; its deployment guide read; `aws amplifygen3 app list --region us-east-2` |
| 12:00 AM | `aws amplifygen3 deployment list --env production --region us-east-2`; `aws amplifygen3 deployment get …` for the latest deployment |
| 12:00 AM | Live lung cancer data file checked |
| 12:09 AM | `app/amplify.jsonc` and the skill's guides on backend features, AWS integrations, CI/CD and git deploys read, to find out whether Amplify Gen 3 can run scheduled jobs |
| 12:10 AM | AWS documentation searched through the AWS MCP server |
| 12:17–12:18 AM | `aws amplifygen3 logs get --log-type build …` for that deployment |
| 12:28 AM | `.github/workflows/refresh.yml` written: Amplify Gen 3 has no scheduled functions, so the weekly refresh runs on GitHub Actions and publishes by pushing to `main`, which Amplify's git deploy picks up |

## 3. Check the deployment of commit 049d399: December 9, 2026, 12:11 PM

After commit `049d399` was pushed to `main`, the author asked Claude Code to
use the skill to check its deployment, read-only, without changing any
Amplify settings. Screenshots 11 and 12 in `agent-toolkit-evidence/`.

| Time (PST) | Step |
|---|---|
| 12:11 PM | Skill loaded; its deployment-status guide read; `aws amplifygen3 app list --region us-east-2` |
| 12:11 PM | `aws amplifygen3 deployment list --app leftout --env production --region us-east-2` |
| 12:12 PM | `aws amplifygen3 deployment get …` for the newest production deployment |

Result: the deployment of commit `049d399` succeeded at 12:09 PM and is the
active production deployment.

## What the skill did not do

The skill was not used to write the application code. The data pipeline and
classifier were written with Claude (Anthropic), and the React front end with
Claude Code, after the skill was loaded in the same session. The app changes
of December 9 were made without the skill; it was used that day only to check
the deployment.
