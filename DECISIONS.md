# Design Decisions

## Why a CLI instead of a dashboard

I looked at building a web dashboard first. Charts, filters, incident timelines. The problem is that a web UI does not integrate well into a Developers workflow and can often disrupt it — a developer responding to an incident is already in a terminal and switching to a browser breaks their context.

When an ECS task fails, the developer is already in a terminal. They are running `aws` commands, reading logs, probably SSH'd somewhere. A CLI fits right into that without asking them to open a browser or log into anything. It is also easy to drop into a runbook or share with a teammate in one line.

The gap is visibility. A team lead who wants to see across all services does not get much from a CLI. That is a real limitation, but it is the right thing to skip for now.

## Why AI for log analysis

ECS task logs are noisy. Useful signal is often buried under startup output, dependency warnings, and health check spam. The "what even happened here" step can eat 20 to 30 minutes before a developer can start actually fixing anything.

Bedrock reads the raw logs and returns a short plain-English explanation of what failed and why. That speeds up the initial read, especially for developers who have not seen a particular failure mode before.

What it does not do is tell you how to fix it. That part still belongs to the developer. The summary is a starting point, not a diagnosis. And if Bedrock gets it wrong, the raw logs are always stored in the incident record so nothing is hidden.

The other option was just showing trimmed logs directly in the CLI. Simpler, no API cost, but it puts all the interpretation work back on the developer every single time. For a tool that is supposed to cut down on that, skipping AI did not make sense.

## Why DynamoDB for incident storage

Every incident record written to DynamoDB captures the full picture of a failure: when it happened, what the raw logs said, the AI summary, who resolved it, what the failure reason was, and any notes left by the engineer. That is not just storage — it is a structured audit trail.

Over time that trail becomes a postmortem record. A team lead can look back across incidents and see patterns: which services fail most, what the common failure reasons are, which engineers resolved what. That kind of history is hard to reconstruct from logs alone after the fact.

It also covers the resolution side. Marking an incident resolved requires a failure reason and a name. That small friction is intentional — it produces a record of what actually went wrong and who owned the fix, which is exactly what you need when writing a postmortem or explaining an outage to stakeholders.

## Why functional over object-oriented

The architecture is event-driven. An ECS task failure comes in, gets processed, and the result is written out. Each step — fetching logs, analyzing them, writing the incident, sending the notification is a discrete operation with a clear input and output. There is no shared state being passed around between steps and no object that needs to hold onto anything between requests.

A class-based design would have added structure without adding value here. You would end up with classes that have one method, or service objects that exist just to wrap a function call.

Functional also fits the stateless nature of the app. Each request is independent. The app does not keep anything in memory between calls state lives in DynamoDB, not in the process. That makes horizontal scaling straightforward: when load increases you add more instances rather than scaling up a single large one, because there is nothing in the running process that the next request depends on. Any instance can handle any request.

That model maps cleanly onto ECS. Tasks are interchangeable. You can run two, five, or ten of them and the behavior is identical across all of them because none of them carry state.