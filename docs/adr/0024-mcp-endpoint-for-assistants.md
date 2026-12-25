# 0024. AI assistants read a library over MCP, through the API's own rules

- **Status:** Accepted
- **Date:** 2026-12-25
- **Issue:** #54; builds on [0013](0013-standard-api-and-worker-tokens.md)

## Context

An assistant such as Claude can call tools over the Model Context Protocol
(MCP). With tools for a library it can answer "that ramen place in Osaka I
saved last year" from the saves themselves. The library already had everything
such tools need: search, filters, and per-user tokens with a `read:library`
scope. The risk is a second way in, whose rules drift from the first.

The protocol changed in its 2026-07-28 version: no handshake and no sessions,
each request standing alone. Clients in use speak both that and the older
versions.

## Decision

**One endpoint, `/mcp`, on the server.** MCP's streamable HTTP, answered with
the official Python SDK (`mcp`), which speaks both kinds of version. It keeps
nothing between requests.

**Six tools, all read-only:** `search_saves`, `get_save`, `list_recipes`,
`list_places`, `list_tags` and `list_collections`. Each calls the same
function as the API route for it, with the same user, so what an assistant can
see is what the API would show that person. None writes, imports or retries.

**No new kind of token.** The app's sign-in decides who is asking before the
SDK sees the request: an API token with `read:library`, or with accounts off,
the owner. Every MCP call is a `POST`, so this route asks for the read scope by
name. Refusals are the API's: 401 `invalid_token`, 403 `insufficient_scope`.

**Tokens still last 30 days at most.** The user renews the assistant's as they
would a script's.

**`hikidashi mcp` is a bridge, not a second server.** Clients that only start
a program get one that passes each message from stdin to `/mcp` and prints the
answer. It uses only the standard library, opens no database, and takes its
token from `HIKIDASHI_API_TOKEN`, never from a flag.

**Short answers by default.** Lists give a summary and the text that matched.
`get_save` gives the lengths of the caption, transcript and on-screen text, and
the texts themselves only when asked: they fill an assistant's context and are
what the user may least expect to send.

## Alternatives

- **A stdio server that opens the database.** It would need its own idea of
  who is asking, and the web dependencies wherever the client runs.
- **Generating tools from the OpenAPI schema.** Around a hundred routes, many
  of which write, described for programmers rather than for a model.
- **Writing the protocol by hand.** Two generations of it to keep up with, for
  the sake of one dependency.
- **Tokens that live longer for assistants.** Easier, but a token in a
  client's configuration file is a likely one to leak.
- **OAuth**, which hosted clients use to connect. Hikidashi would have to
  become an authorization server. It can be added later without changing the
  tools.

## Consequences

- What a tool returns goes to whichever AI provider the client uses. Hikidashi
  sends it only to the client, and can't see or limit what happens next. The
  README says so beside the configuration.
- Captions and transcripts are strangers' text, and could hold instructions
  aimed at an assistant. The server tells the client to treat them as
  quotations. That is advice to a model, not a guarantee; the tools being
  read-only limits what a bad caption can do here, not in the client's other
  tools.
- The SDK costs about 36 MB of memory, so it is imported on the first request
  to `/mcp`.
- On Python 3.14 the SDK needs a newer Starlette than our FastAPI allows, so it
  isn't installed there and `/mcp` answers 501. The images use 3.12.
- Hosted clients that connect only through OAuth can't use the endpoint.
