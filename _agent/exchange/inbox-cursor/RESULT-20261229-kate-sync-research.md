# How Kate can stay in step with Ray's decisions

Research only. Nothing on the droplet was changed.

## The problem

Kate's notes live on the droplet. Ray makes most decisions in the Grok Bot chat. A Grok Bot routine copies decisions into `ray-decisions.jsonl` three times a day. It does not update `CURRENT-REALITY.md` or `EXPERIMENTS.md`.

I read those live files and changed nothing. `CURRENT-REALITY.md` still says daily owner replies run on Reddit. `EXPERIMENTS.md` still marks the Reddit reply experiment as active. The latest lines in `ray-decisions.jsonl` are about Call Coach, not a Reddit pause. So today's pause never reached Kate's notes.

Grok Bot has no public way for an outside helper to read its chats or routine list. It can call an outside MCP server or API, and a webhook can start a routine. Some copying out of Grok Bot cannot be avoided.

## Options

### 1. Shared store on the droplet

How it would work here: one place on the droplet holds the latest decision and the current on/pause state. Kate reads that. Grok Bot writes to it when Ray decides something.

Cost: no new subscription. The droplet already exists. Each write or read is a small call.

Weak spot: a store only helps if Grok Bot actually writes to it. A file that is updated three times a day still goes stale, which is today's failure.

### 2. Event log

How it would work here: every decision is added as a dated line, and never silently rewritten. The current picture is rebuilt from those lines. `ray-decisions.jsonl` is already this kind of log. Martin Fowler describes the same idea: the log is the record, and the current state is worked out from it. [Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html)

Cost: no new subscription. The file already exists.

Weak spot: a log that is only copied three times a day is still late. And a log alone does not fix `CURRENT-REALITY.md` if nobody rebuilds that note from the log.

### 3. MCP server on the droplet

How it would work here: a small server on the droplet offers "read current status" and "record this decision." Grok Bot can call a custom MCP server. [MCP support](https://docs.grok.com/grok-bot/mcp) and [Connect an app](https://docs.grok.com/grok-bot/computer-and-apps). Kate can call the same server. MCP itself does not keep the shared facts. The facts still have to live in the droplet store. The protocol expects shared state to be named and passed explicitly. [MCP specification](https://modelcontextprotocol.io/specification/2026-07-28)

Cost: no new subscription. Building and hosting it on the existing droplet is the work. Each Grok Bot call uses Grok Bot usage.

Weak spot: Grok Bot has to choose to call it. If Coordinator forgets, Kate still sees the old note. MCP does not let Kate read the Grok Bot chat.

### 4. Kate checks the live source

How it would work here: when Ray asks what is running, Kate looks at the real place, not only her notes. Buffer can list scheduled and sent posts. [Buffer posts](https://developers.buffer.com/guides/posts-and-scheduling.html). The live site can be opened and read.

Cost: no new subscription if the Buffer account and site are already in use. Each check uses a little Kate usage.

Weak spot: Buffer can show whether posts are scheduled. It cannot show a decision that lives only in the Grok Bot chat, such as "Reddit replies are paused," unless that pause also changed something Kate can see.

### 5. Webhook that starts a Grok Bot routine

How it would work here: the droplet, or Coordinator, sends a webhook when a decision is saved. The routine then writes the droplet notes. A webhook starts a run. It does not let the droplet read the chat. [Routine triggers](https://docs.grok.com/grok-bot/routine-triggers)

Cost: no new subscription. Each webhook uses one routine run, within Grok Bot's hourly limits.

Weak spot: a webhook starts work. It does not copy the decision by itself. The routine still has to write the droplet.

## Recommendation

Use one droplet record, written at the moment Ray decides, and let Kate read that record herself.

Keep `ray-decisions.jsonl` as the dated log. From that log, keep one short current-status note that says what is running and what is paused. When Ray decides something in the Grok Bot chat, Coordinator should write that decision to the droplet then, not wait for the three-times-a-day copy. An MCP server on the droplet is a good door for that write and for Kate's lookup, but the door is optional. The write itself is not optional.

When the question is "is this actually posting right now?", Kate should also check the live source, such as Buffer. That check confirms the work. It does not replace the decision record.

This still needs Grok Bot to send the decision out. Nothing outside Grok Bot can read that chat. What can stop is Coordinator hand-editing Kate's notes, and Ray having to repeat the decision to her.

## Sources

- [MCP specification, 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
- [Grok Bot MCP support](https://docs.grok.com/grok-bot/mcp)
- [Grok Bot computer and apps](https://docs.grok.com/grok-bot/computer-and-apps)
- [Grok Bot routine triggers and webhooks](https://docs.grok.com/grok-bot/routine-triggers)
- [Martin Fowler, Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html)
- [Buffer posts and scheduling](https://developers.buffer.com/guides/posts-and-scheduling.html)
