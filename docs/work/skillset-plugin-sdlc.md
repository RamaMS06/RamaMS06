# Skillset Plugin SDLC

A Claude Code plugin I designed at BUMA that takes a feature from the first stakeholder conversation to a verified Vue or Flutter screen.

| | |
|---|---|
| Role | UI Engineer, AI Engineer |
| When | 2025 – now |
| Company | BUMA (PT Bukit Makmur Mandiri Utama) |
| Stack | Claude Code, Vue 3, Flutter, Figma, Python, Skills, Hooks |

## The problem

Agents could write a Flutter screen in minutes. Whether it matched Figma was another question, and the answer usually came from the agent itself. Design-system work needed a repeatable path from approved product intent to code, visual checks and sign-off, across Vue and Flutter.

## What I did

- **10 skills and a file-based router.** Every phase writes a file, and that file is the state. The router runs a 1-line check per gate, and the first gate that fails is the next phase.
- **Specs stay with people.** The agent drafts the company's Word specification documents once. After that they belong to the analyst, designer and engineers. The agent only suggests changes as Word comments and never writes an approval date.
- **Design from references.** Before it draws in Figma, the agent looks for an approved screen, then the team's reference catalog, then the BUMA design system. Only then does it make a new pattern, which needs its own sign-off.
- **A fidelity loop for slicing.** The agent renders the screen and a script scores it against Figma, geometry first, then pixels. A Stop hook blocks the agent from ending its turn while the score fails.

## How it works

Because the state lives in files, a PM can start a feature in a browser on Monday and a developer can pick it up in another tool on Thursday. Every gate is a grep or a script exit code, so "the agent said it's done" never counts. Four gates need a person. A screen passes at 98% or higher, with every element at 90% or higher.

```mermaid
flowchart TD
  D["Discover"] --> B["Brainstorm the intent"]
  B --> DA["Map every field to a data source"]
  DA --> SP["Spec documents: a person signs off"]
  SP --> FG["Figma design: the designer reviews"]
  FG --> API["API contract: a person approves"]
  API --> SL["Slice to Vue or Flutter"]
  SL --> SC{"Score against Figma"}
  SC -- "below the bar" --> SL
  SC -- "passes" --> RV["Run and check on a device"]
  RV --> CL["Close"]
```

## The result

Frontend work runs as a controlled lifecycle (brainstorm, design, slice, run-verify, close) instead of an agent guessing its way through a screen. In a test run on a 4-screen auth flow, login, register and biometric passed the 98% screen bar by round 2. They still did not pass, because 1 text link scored 85–88% against the 90% element gate. After 4 renders without progress, the loop stopped and reported instead of spinning. Home went from 79% to 89% over 7 rounds, then stopped when the verifier said it needed more context.

[← Back to profile](../../README.md)
