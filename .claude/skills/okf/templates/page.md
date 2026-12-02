---
type: concept
title: <distinctive short name>
description: <ONE sentence, distinguishing terms front-loaded — the words a query would use that separate this page from its siblings>
tags: [<reuse-existing>]
source: <canonical URL or local path, or omit this line>
timestamp: <YYYY-MM-DD>
status: draft
---

# <Title>

<Lead paragraph that answers this page's one question directly in the first two
sentences, front-loading the distinguishing terms.>

## <Section as needed>

<Prose. Link related pages with relative paths: [sibling concept](../topic/sibling.md).
Cite claims inline with [S1] markers. Mark uncertain claims UNVERIFIED. Write exact counts,
ranges and versions with the commit/date they were true at or the command that reproduces them.>

## Related
- [<Sibling page>](./sibling.md) — why it's related

## Sources
[S1] <Title> — <URL> (accessed <YYYY-MM-DD>)
[S2] Local: <repo-relative path>

<!-- Frontmatter rules (do NOT leave inline comments inside the YAML block above):
     type: free-text routing key; suggested vocab: reference | concept | decision |
       method | case-study | asset | idea | hypothesis | evidence | index
     description: REQUIRED, single line, no folded scalars (> or |)
     status: draft | stable | deprecated (OKF v0.3) — flip from draft to stable when sourced
     Quote any value that contains ': ' — the OKF v0.3 validator parses frontmatter as YAML 1.2
     OKF v0.2/v0.3 forms are equally accepted: generated: { by: <actor>, at: <ISO datetime+offset> },
       superseded_by: <path> (with status: deprecated), verified: [{ by, at }], stale_after: <datetime>,
       sources: [{ id, resource, title }] with [^id] footnotes instead of [S1] + ## Sources
     Replace every <placeholder>. Lint errors on placeholders left in type/title/description;
     elsewhere (tags, source, body, Sources) nothing catches them, so check before finishing. -->
