# Design Decisions

## Why a CLI instead of a dashboard

I looked at building a web dashboard first. Charts, filters, incident timelines. The problem is that is a lot of extra work for an MVP: a frontend, auth, a separate deploy, and two things to keep running instead of one.

When an ECS task fails, the developer is already in a terminal. They are running `aws` commands, reading logs, probably SSH'd somewhere. A CLI fits right into that without asking them to open a browser or log into anything. It is also easy to drop into a runbook or share with a teammate in one line.

The gap is visibility. A team lead who wants to see across all services does not get much from a CLI. That is a real limitation, but it is the right thing to skip for now.

## Why AI for log analysis

ECS task logs are noisy. Useful signal is often buried under startup output, dependency warnings, and health check spam. The "what even happened here" step can eat 20 to 30 minutes before a developer can start actually fixing anything.

Bedrock reads the raw logs and returns a short plain-English explanation of what failed and why. That speeds up the initial read, especially for developers who have not seen a particular failure mode before.

What it does not do is tell you how to fix it. That part still belongs to the developer. The summary is a starting point, not a diagnosis. And if Bedrock gets it wrong, the raw logs are always stored in the incident record so nothing is hidden.

The other option was just showing trimmed logs directly in the CLI. Simpler, no API cost, but it puts all the interpretation work back on the developer every single time. For a tool that is supposed to cut down on that, skipping AI did not make sense.