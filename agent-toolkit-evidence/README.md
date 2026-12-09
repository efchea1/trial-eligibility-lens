# Agent Toolkit evidence

Screenshots taken while setting up the AWS Agent Toolkit and using its
`aws-amplify` skill to create, deploy and check the LeftOut app on AWS Amplify
Gen 3 Hosting. Dates are when each screenshot was saved (PST). The full
timeline is in [`docs/agent-toolkit-usage.md`](../docs/agent-toolkit-usage.md).

| Screenshot | What it shows | Date |
|---|---|---|
| `01-aws-account-created.png` | The AWS welcome page after creating the account, offering the Agent Toolkit for AWS setup prompt for a coding agent | Dec 8, 2026, 5:59 PM |
| `06-agent-toolkit-setup.png` | End of the Agent Toolkit setup: automatic skill updates turned on and an update hook installed for Claude Code | Dec 8, 2026, 7:13 PM |
| `07-amplify-skill-installed.png` | The Agent Toolkit installing its 28 default AWS skills for Claude Code, including `aws-amplify` | Dec 8, 2026, 7:07 PM |
| `08-claude-code-sees-amplify-skill.png` | Claude Code confirming that `aws-amplify` is among its available AWS skills | Dec 8, 2026, 7:17 PM |
| `09d-github-connected.png` | Claude Code, with the skill loaded, checking the AWS sign-in, registering the `leftout` Amplify app, connecting the repo (which needed a one-time GitHub authorization) and scanning the app commit for secrets | Dec 8, 2026, 7:45 PM |
| `09e-github-app-limited.png` | Installing the AWS Amplify Gen 3 GitHub app with access to this one repository only | Dec 8, 2026, 7:53 PM |
| `09h-amplify-sees-one-repo.png` | The Amplify console's repository picker showing only `trial-eligibility-lens` | Dec 8, 2026, 7:57 PM |
| `10-live-url.png` | The first deployment live at https://leftout.amplify.app/ | Dec 8, 2026, 8:07 PM |
| `11-amplify-skill-loaded-dec9.png` | Claude Code loading the `aws-amplify` skill to check the deployment of commit `049d399` | Dec 9, 2026, 12:33 PM |
| `12-amplify-skill-deploy-confirmed-dec9.png` | The result: the deployment of commit `049d399` succeeded and is active in production | Dec 9, 2026, 12:25 PM |

**Note on `10-live-url.png`:** it shows the first deployment on December 8
with the original v1 figures (for example lung cancer kidney 67.4%, liver
67.2%, brain metastases 53.7%, "not yet validated"). Those figures were later
superseded; see section 7 of the [main README](../README.md#7-note-on-outputs).
The live app now shows the current figures.
