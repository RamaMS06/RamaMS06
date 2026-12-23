# BTech-DS

A multi-tenant design system I built at BUMA that serves Vue, React and Flutter apps from one Figma-driven token pipeline.

| | |
|---|---|
| Role | Senior UI Engineer, then AI Engineer |
| When | 2024 – now |
| Company | BUMA (PT Bukit Makmur Mandiri Utama) |
| Stack | Figma, Design Tokens (DTCG), Style Dictionary, Vue 3, React, Flutter, TypeScript, Claude API, MCP, Kubernetes, Azure Pipelines |
| Code | [btech-token](https://github.com/RamaMS06/btech-token) (the public token package) |

## The problem

Several product teams at BUMA built web and mobile apps side by side. Each team rebuilt the same buttons, inputs and tables in Vue, React and Flutter. Every copy drifted a little from Figma and from the others, and every new client brand meant doing it again.

## What I did

- **One token source.** Every value starts as W3C design-token JSON (DTCG). Style Dictionary and my own generators turn it into CSS variables, TypeScript, a Flutter theme and a Python module, with light and dark themes and RTL support.
- **Brands as tenants.** A brand is a small override file for brand colors, radius and font. A CI check fails the build if a tenant touches text colors, spacing, shadows, motion or the type scale, so every brand keeps the same contrast and layout rules.
- **Components from Figma.** An agent on the Claude API slices Vue and Flutter from the same Figma frame. React is converted from the reviewed Vue, never from Figma, because a second reading of the design was where outputs drifted.
- **Copy-in delivery.** `btech add button` copies a component's source into the app, which then owns it. Running it again shows a diff instead of overwriting local changes.
- **MCP servers for agents.** Three servers let AI agents look up components, tokens and icons, and check props before they write code.

Before BTech-DS, as Senior UI Engineer, I built the tooling that turns designers' UI components into reusable Flutter and Vue code, with modular docs.

## How it works

Every generated component passes the same checks: it compiles, uses only token values, matches its meta file and matches the Figma frame in a snapshot. A failure gets 1 retry with the error as context, then a person takes over. Each component's meta file feeds both the registry the CLI installs from and the MCP servers.

```mermaid
flowchart LR
  F["Figma"] --> T["Design tokens (DTCG JSON)"]
  B["Brand override per tenant"] --> T
  T --> G["Generators: CSS, TypeScript, Dart, Python"]
  F --> S["Slicer agent (Claude API)"]
  S --> V["Vue and Flutter components"]
  G --> V
  V --> R["React, converted from Vue"]
  V --> M["Meta file per component"]
  R --> M
  M --> C["Registry and btech add"]
  M --> A["MCP servers for AI agents"]
```

## The result

- 67 components for Vue and React and 49 for Flutter, from one catalogue.
- Prompt caching keeps generation cheap: roughly $8 for 100 components.
- Agents check a component's API through the MCP servers before they write code. A typo like `varient` comes back with "Did you mean 'variant'?".
- Changes ship through Azure Pipelines: every change is validated, and each package releases by its own tag.

[← Back to profile](../../README.md)
