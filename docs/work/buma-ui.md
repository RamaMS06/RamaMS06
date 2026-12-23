# BUMA-UI Design System

A Flutter component library I built at BUMA: 51 token-based components that developers and AI agents both use to build screens.

| | |
|---|---|
| Role | Senior UI Engineer, then AI Engineer |
| When | 2025 – now |
| Company | BUMA (PT Bukit Makmur Mandiri Utama) |
| Stack | Flutter, Dart, Figma, Widgetbook, Code Connect, Figma MCP, Claude Code, Node.js |

## The problem

BUMA's Flutter apps kept rebuilding the same buttons, inputs and cards, each a little off from Figma. AI agents made it worse. Asked for a screen, they guessed widgets and wrote raw colors and paddings that looked close enough.

## What I did

- **One package, 4 layers.** 51 components in atomic layers: 15 atoms, 11 molecules, 17 organisms and 8 patterns.
- **Tokens only.** Every color, spacing, radius, shadow and text style comes from a token taken from the Figma Foundations file. A raw value counts as a failure.
- **A meta file per component.** It says what the component is for, what to use instead, every prop, and hints for an agent reading a Figma frame. One example: filter suggestions outside the widget, because the dropdown opens after 3 characters.
- **Figma Code Connect.** A developer inspecting a component in Dev Mode sees the real Flutter call instead of generated CSS.
- **A Widgetbook app.** Each component has a live page with knobs and code, so designers and developers can check the result.

## How it works

Claude Code works in the repo through 2 skills, one for component work and one for Code Connect, plus agents that build, guard tokens, validate and write docs. A change is not done until the widget, meta file, test and changelog are in sync. Nothing is committed, tagged or published to Figma until a person approves the report.

```mermaid
flowchart LR
  P["Plan: files, layer, tokens"] --> W["Widget (tokens only)"]
  W --> M["Meta file"]
  M --> T["Tests"]
  T --> S["Widgetbook showcase"]
  S --> C["Code Connect mapping"]
  C --> L["Changelog"]
  L --> H["A person approves the report"]
  H --> R["Commit, tag, publish to Figma"]
```

## The result

- 76 Code Connect mappings in Figma Dev Mode and 54 meta files across the package.
- Public APIs are frozen: no renamed or removed props and no new required ones. Old names stay with a deprecation pointer, so apps upgrade without breaking.
- The [Skillset Plugin SDLC](skillset-plugin-sdlc.md) reads the same meta files to pick widgets and props when it slices a screen from Figma.

[← Back to profile](../../README.md)
