# How I build with AI

I write the plan and the definition of done before an agent writes any code. The agent does the building and the checking it can do on its own, then stops at gates where I approve, reject or change course. Anything that renders, spends money or touches production stays my decision.

## The method

1. **Write the plan first.** Requirements, acceptance criteria and decisions live in versioned Markdown that the agent reads every session. For Easy Clip I read the public pages of 8 open-source tools and 6 paid services before I built anything.
2. **Define done before the work starts.** Each task names the files it may touch, when it counts as done, and the evidence that proves it. A box is ticked only when that evidence exists and the checks are green.
3. **The agent stops at gates, and I decide.** It proposes; I approve, reject or cut scope. I keep a record of what I changed or turned down.
4. **I run what renders or costs money.** Renders, voice-over and anything that uses GPU time, credits or production data run on my machine, from a command the agent hands me.
5. **Check in the real thing, not only in tests.** I click through the running app, look at contact sheets of frames, and make sure a test can actually fail.
6. **Turn a repeated process into a skill.** When a process repeats, the steps, rules and lessons go into a Claude Code skill or plugin, so the next run follows the same path.

```mermaid
flowchart LR
    A[Written plan] --> B[Criteria and tests]
    B --> C[Agent builds]
    C --> D[Checks and evidence]
    D --> E{My approval}
    E -- changes --> C
    E -- approved --> F[Ship]
```

## Where it shows

### Ajaia Docs

[Live app](https://ajaia-app-bice.vercel.app) · [Code](https://github.com/RamaMS06/AjaiaApp) · [AI workflow note](https://github.com/RamaMS06/AjaiaApp/blob/HEAD/docs/AI_WORKFLOW.md)

A Google-Docs-style editor built for a take-home assignment with a 4 to 6 hour timebox. The plan had 24 requirements and 18 acceptance criteria, and the work ran through gates G0 to G7. Claude Code wrote most of the code and 69 tests; I checked that tests fail when I break the code on purpose, clicked through every flow in the browser as three different users, and smoke-tested the live deployment. I rejected heavier process frameworks, caught a bug the tests missed, and left out real authentication, live collaboration and `.docx` import on purpose.

### HappyClip Studio

A Claude Code plugin and a desktop app (Tauri, React, Rust) for my vertical-video pipeline. The plugin runs an episode through 8 gates, G0 (hook) to G7 (retention read), with 5 approval stops: hook, research package and style, script, storyboard, and a combined review of stills, voice and sound. My own hook is kept as written. The agent researches the claims, writes the brief, script, storyboard and scene code, and audits them; I run voice-over and renders myself. About 48 hours after posting, the retention numbers go back into the hook rules, because my first videos lost viewers in the first 2 seconds.

### Claude Code skills: Pak Haji & Atun, Hi Amar

[atun-skills](https://github.com/RamaMS06/atun-skills) · [hi-amar-skills](https://github.com/RamaMS06/hi-amar-skills)

Pak Haji & Atun is one skill and Hi Amar is two (calm-stickman and health-stickman). Each writes the script and renders a 9:16 video from code. The look, the tone and, for Atun, the topics the series never jokes about live in the skill, so episodes stay consistent. Nothing renders until I approve the script, and I check a contact sheet of test frames for covered faces or cut-off characters before the final video.

### At work: Skillset Plugin SDLC, BUMA-UI and BTech-DS

[Skillset Plugin SDLC](work/skillset-plugin-sdlc.md) · [BUMA-UI](work/buma-ui.md) · [BTech-DS](work/btech-ds.md)

Skillset Plugin SDLC is a Claude Code plugin with 10 skills that takes frontend work through brainstorm, design, slice, run-verify and close, with a Stop hook that blocks completion while evidence is still failing. In BUMA-UI, every one of the 51 Flutter components has a meta file that tells agents when to use it, and Claude Code skills create components, guard against raw values and write the changelog, with a human gate before release. In BTech-DS, 3 MCP servers let agents look up and validate components before they write code.

## Tools

Day to day I use Claude Code, Codex and Cursor. Most of the work above runs in Claude Code: Opus for planning, Sonnet for implementation, plus skills, plugins and slash commands, hooks, MCP servers (including Figma MCP), Claude Code's built-in browser, and `/code-review` and `/simplify`. Playwright with ffmpeg renders the videos.

[← Back to profile](../README.md)
