<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
  <img src="assets/header-light.svg" width="100%" alt="Rama Muhammad Sugiyanto. Mobile and AI Engineer, Bandung, Indonesia. Contribution graph for the last 16 weeks.">
</picture>
</p>

I build mobile apps with Flutter, Kotlin and Swift, the design systems that keep them consistent, and lately AI agents and tools that speed up how apps get made.

<p>
<a href="assets/cv/CV-Rama-AI-Engineer.pdf"><img src="assets/social/download-cv.svg" height="32" alt="Download CV"></a>
<a href="https://ramams.netlify.app/"><img src="assets/social/portfolio.svg" height="32" alt="Portfolio"></a>
<a href="https://linkedin.com/in/rama-muhammad-sugiyanto-411899195"><img src="assets/social/linkedin.svg" height="32" alt="LinkedIn"></a>
<a href="https://medium.com/@ramamuhammads08"><img src="assets/social/medium.svg" height="32" alt="Medium"></a>
<a href="https://stackoverflow.com/users/19972539"><img src="assets/social/stack-overflow.svg" height="32" alt="Stack Overflow"></a>
<a href="https://instagram.com/ramams09"><img src="assets/social/instagram.svg" height="32" alt="Instagram"></a>
<a href="mailto:ramamuhammads08@gmail.com"><img src="assets/social/email.svg" height="32" alt="Email"></a>
</p>

### AI agents

<img src="assets/showcase/happyclip-studio.svg" width="100%" alt="HappyClip Studio, recorded from the app: the welcome screen, connecting an AI agent, the episode board, an episode's voice-over step, new episodes, 107 animation styles and Hot-Clip. Built with Tauri, Rust, React, TypeScript, Remotion and a Claude Code plugin.">

**HappyClip Studio** is a desktop app for making animated shorts with an AI agent. Its Claude Code plugin runs eight gates, from the hook to the retention read, and stops for my approval along the way. The app shows every episode's progress, runs the Remotion renders and hosts the agent chat. Tauri with a Rust backend, React and TypeScript.

<details>
<summary><b>How HappyClip works</b></summary>

```mermaid
flowchart LR
  G0["G0 Hook"] --> G1["G1 Research"] --> G2["G2 Script"] --> G3["G3 Storyboard"]
  G3 --> G4["G4 Voice-over"] --> G5["G5 Sound"] --> G6["G6 Render and QA"] --> G7["G7 Retention read"]
  G7 -. "lessons go back into the hook rules" .-> G0
```

The agent writes each step and stops for my approval at the hook, the research and style, the script, the storyboard, and a final review of stills, voice and sound. I run the voice-over and the renders myself. About 48 hours after posting, the retention numbers become rules for the next hook.

</details>

Two Claude Code skills that write a script and render the finished 9:16 video, voice-over included:

<p align="center">
<a href="https://github.com/RamaMS06/atun-skills"><img src="assets/showcase/atun-skills.svg" width="270" alt="Pak Haji and Atun: an episode rendered by the skill, two characters talking on a bridge in a 3D village"></a>
<a href="https://github.com/RamaMS06/hi-amar-skills"><img src="assets/showcase/hi-amar-skills.svg" width="270" alt="Hi Amar: a calm stickman short rendered by the skill, about taking a rest"></a>
</p>

Also: <a href="https://github.com/RamaMS06/easy-clip">easy-clip</a>, turns a long video into captioned vertical shorts.

How I work with agents, with examples from these projects: **[How I build with AI](docs/how-i-build-with-ai.md)**.

### At work

The two design-system sites I built as Senior UI Engineer at BUMA. Both are internal, so these are recorded from the running sites.

<img src="assets/showcase/buma-ui-docs.svg" width="100%" alt="BUMA-UI Docs, recorded from the site: the home page, the components, the Button guidelines and its Web tab, design tokens, switching to Bahasa Indonesia, and search. Built with React, TypeScript, Vite, MDX, SCSS tokens and Azure Pipelines.">

<img src="assets/showcase/widgetbook.svg" width="100%" alt="BUMA Widgetbook, recorded from the site: 54 Flutter components, UIButton running live in Flutter web with its code, the colour palette, wireframe to code, and search opening UIChartDonut. Built with Flutter web, React, TypeScript, Vite, design tokens and Firebase Hosting.">

<p>
<a href="docs/work/btech-ds.md#gh-light-mode-only"><img src="assets/work/btech-ds-light.svg" width="410" alt="BTech-DS: multi-tenant design system, one Figma token pipeline for Vue, React and Flutter, with MCP servers for AI agents"></a>
<a href="docs/work/btech-ds.md#gh-dark-mode-only"><img src="assets/work/btech-ds-dark.svg" width="410" alt="BTech-DS: multi-tenant design system, one Figma token pipeline for Vue, React and Flutter, with MCP servers for AI agents"></a>
<a href="docs/work/buma-ui.md#gh-light-mode-only"><img src="assets/work/buma-ui-light.svg" width="410" alt="BUMA-UI Design System: 51 token-based Flutter components mapped to Figma Code Connect"></a>
<a href="docs/work/buma-ui.md#gh-dark-mode-only"><img src="assets/work/buma-ui-dark.svg" width="410" alt="BUMA-UI Design System: 51 token-based Flutter components mapped to Figma Code Connect"></a>
<a href="docs/work/skillset-plugin-sdlc.md#gh-light-mode-only"><img src="assets/work/skillset-plugin-sdlc-light.svg" width="410" alt="Skillset Plugin SDLC: a Claude Code plugin that takes a Figma screen to verified Vue and Flutter code"></a>
<a href="docs/work/skillset-plugin-sdlc.md#gh-dark-mode-only"><img src="assets/work/skillset-plugin-sdlc-dark.svg" width="410" alt="Skillset Plugin SDLC: a Claude Code plugin that takes a Figma screen to verified Vue and Flutter code"></a>
<a href="docs/work/oren-app.md#gh-light-mode-only"><img src="assets/work/oren-app-light.svg" width="410" alt="Oren App: finance app for savings, loans and payments, rebuilt in Flutter"></a>
<a href="docs/work/oren-app.md#gh-dark-mode-only"><img src="assets/work/oren-app-dark.svg" width="410" alt="Oren App: finance app for savings, loans and payments, rebuilt in Flutter"></a>
</p>

### Flutter

Two packages on pub.dev:

<p align="center">
<a href="https://github.com/RamaMS06/ra_tooltip"><img src="assets/showcase/ra_tooltip.svg" width="270" alt="ra_tooltip running on a phone: a tooltip appears on tap and hold and stays inside the screen edges"></a>
<a href="https://github.com/RamaMS06/ra_segmented_switch"><img src="assets/showcase/ra_segmented_switch.svg" width="270" alt="ra_segmented_switch running on a phone: a pill indicator slides between segments"></a>
<br>
<a href="https://pub.dev/packages/ra_tooltip#gh-light-mode-only"><img src="assets/pub/ra_tooltip-light.svg" width="270" alt="ra_tooltip on pub.dev: version, pub points and likes"></a>
<a href="https://pub.dev/packages/ra_tooltip#gh-dark-mode-only"><img src="assets/pub/ra_tooltip-dark.svg" width="270" alt="ra_tooltip on pub.dev: version, pub points and likes"></a>
<a href="https://pub.dev/packages/ra_segmented_switch#gh-light-mode-only"><img src="assets/pub/ra_segmented_switch-light.svg" width="270" alt="ra_segmented_switch on pub.dev: version, pub points and likes"></a>
<a href="https://pub.dev/packages/ra_segmented_switch#gh-dark-mode-only"><img src="assets/pub/ra_segmented_switch-dark.svg" width="270" alt="ra_segmented_switch on pub.dev: version, pub points and likes"></a>
</p>

Also: <a href="https://github.com/RamaMS06/find-jobs-app">Workly</a>, a job search app with Clean Architecture and Riverpod, and <a href="https://github.com/RamaMS06/wavify">wavify</a>, wave animations for Jetpack Compose.

### Web · Ajaia Docs

<a href="https://ajaia-app-bice.vercel.app"><img src="assets/showcase/ajaia-walkthrough.svg" width="100%" alt="Ajaia Docs walkthrough: sign in as a demo user, the documents dashboard, the editor with autosave, sharing as viewer or editor, and the read-only view"></a>

A take-home assessment: a Google-Docs-style editor with sharing roles and Markdown import, built with Claude Code from a written plan: 24 requirements, 18 acceptance criteria, 69 tests. Next.js, TipTap, Drizzle, Turso.<br>
<a href="https://ajaia-app-bice.vercel.app">Try it live</a> · <a href="https://github.com/RamaMS06/AjaiaApp">Code</a> · <a href="https://github.com/RamaMS06/AjaiaApp/blob/HEAD/docs/AI_WORKFLOW.md">How AI was used</a>

### Experience

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/experience-dark.svg">
  <img src="assets/experience-light.svg" width="100%" alt="Experience: UI Engineer and AI Engineer at BUMA since December 2025, Senior UI Engineer at BUMA from April 2024, Mobile Engineer at Kopnuspos from February 2020 to April 2024.">
</picture>
</p>

### Stack

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stack-dark.svg">
  <img src="assets/stack-light.svg" width="100%" alt="Most used languages across public repos, and the tech stack: Flutter, Dart, Kotlin, Jetpack Compose, Swift, Claude API, MCP servers, Python, AI tools Claude Code, Codex and Cursor, TypeScript, Vue, React, Tauri, Rust, Figma and design tokens.">
</picture>
</p>

### Writing

<!-- writing:start -->
- [Apa yang dilakukan UI Engineer?](https://medium.com/@ramamuhammads08/apa-yang-dilakukan-ui-engineer-133574edb582) · Feb 2025
<!-- writing:end -->

### Let's talk

I'm open to Senior Mobile and AI Engineer roles, remote or in Bandung (UTC+7). Email is the fastest way to reach me.

<p>
<a href="assets/cv/CV-Rama-AI-Engineer.pdf"><img src="assets/social/download-cv.svg" height="32" alt="Download CV"></a>
<a href="mailto:ramamuhammads08@gmail.com"><img src="assets/social/email.svg" height="32" alt="Email"></a>
<a href="https://linkedin.com/in/rama-muhammad-sugiyanto-411899195"><img src="assets/social/linkedin.svg" height="32" alt="LinkedIn"></a>
</p>

<sub>The contribution graph, the language bar, the pub.dev numbers and Writing refresh nightly through a GitHub Action in this repo.</sub>
