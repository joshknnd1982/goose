# goose, accessibility first: the fork of Josh Kennedy

This is a fork of [goose](https://github.com/aaif-goose/goose) by the Agentic AI Foundation. It is not an official goose release.

## What is different

Goose tells its model that every program, page, app, script and document it makes has to work with a screen reader and with the keyboard alone, also when nobody asks for it. That holds for Windows (UI Automation, MSAA), Linux (AT-SPI, the Orca screen reader, Speech Dispatcher), Apple systems (VoiceOver), Android (TalkBack) and the web. A program that talks by itself is to have labeled settings for engine, voice, variant, rate, pitch and volume. The texts are in `crates/goose/src/prompts`.

Since the second build, goose is also told:

- to ask before it installs, downloads or updates anything, and to say what it is, where it comes from, about how large it is and how it is removed;
- to leave a file you give it as it is, and to work on a copy;
- to use the accessibility interfaces and guidelines of the system it writes for, and to ask for a library it needs for that.

The source here, and every build made after `accessible-1.64.0-2`, also tell goose to test every program and every change before you get it: to start it, to try wrong input and worked-out examples, to run the project's own tests, to correct what fails, and to say what it tried and what it could not try.

Four skills come with it, which goose loads when a task fits: `test-what-you-write`, `get-what-a-task-needs`, `screen-reader-scripts` (add-ons for NVDA, scripts for JAWS for Windows by Freedom Scientific, and scripts for the SandFly and SReader screen readers on Android) and `audiogames` (games played by ear).

Only the instructions for the model and the skills are changed. goose's own window is the official one. A model can still make mistakes, so try what it made.

## How to install it on Windows

All files are on the page of [the latest release](https://github.com/joshknnd1982/goose/releases/latest). Choose one of these ways.

### With the installer

1. Download `Goose-Accessible-Setup.exe` and open it.
2. The file is not signed, so Windows may say that it protected your PC. Choose More info, then Run anyway.
3. The installer asks "Install Goose Accessible?". Answer Yes. It speaks through Windows' own message boxes, which every screen reader reads.
4. Windows asks for permission, because the program goes into `C:\Program Files\Goose Accessible`, for everyone who uses the computer. Where you have no permission, the installer offers to install it for you only.
5. Answer Yes to "Start it now?", or find Goose Accessible in the Start menu later.

To remove it, open Windows Settings, then Apps, then Installed apps, find Goose Accessible, and choose Uninstall.

### Without installing: the zip file

1. Download `Goose-win32-x64-accessible.zip`.
2. In File Explorer, open its context menu with Shift+F10 and choose Extract All.
3. Open the folder Goose in what was extracted, then `Goose.exe`.

To remove it, delete the folder.

### With VisionClaw

[VisionClaw](https://github.com/joshknnd1982/visionclaw) is an add-on for the NVDA screen reader that drives goose for you. From version 1.32.0, say "update Goose" in its Ask window, or press the button Look for a newer Goose now in its settings, and choose the fork. VisionClaw asks before it downloads anything. VisionClaw does not need the fork: it gives the official goose the same rules with every task.

### The command line alone

`goose-cli-x86_64-pc-windows-msvc-accessible.zip` holds `goose.exe` alone, for people who work in a terminal.

## Good to know

- `goose.exe` inside was built from this fork and is not signed.
- goose cannot run a model by itself in this build (the built-in "local inference"), so its first screen lacks that choice. Models from VisionClaw, Ollama or a service work as before.
- It uses the same settings as a goose that is installed already.
- If goose offers an update in its window, that update is the official goose, without these changes.
- This build is for Windows on x64 processors. For another system, build it from this source as goose's own guide says.

What follows is the README of goose as its makers wrote it.

---

<div align="center">

# Open Intelligence Kit (oi-kit) and goose

_Build agents that run anywhere with oi-kit._

<p align="center">
  <a href="https://opensource.org/licenses/Apache-2.0"
    ><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg"></a>
  <a href="https://discord.gg/n8R5VaWDAn"
    ><img src="https://img.shields.io/discord/1287729918100246654?logo=discord&logoColor=white&label=Join+Us&color=blueviolet" alt="Discord"></a>
  <a href="https://github.com/aaif-goose/goose/actions/workflows/ci.yml"
     ><img src="https://img.shields.io/github/actions/workflow/status/aaif-goose/goose/ci.yml?branch=main" alt="CI"></a>
  <a href="https://insights.linuxfoundation.org/project/goose"><img src="https://insights.linuxfoundation.org/api/badge/health-score?project=goose"></a>
  <a href="https://repology.org/project/goose-cli/versions"><img src="https://repology.org/badge/tiny-repos/goose-cli.svg" alt="Packaging status"></a>
</p>

<a href="https://trendshift.io/repositories/25298?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-25298" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/25298" alt="aaif-goose%2Fgoose | Trendshift" width="250" height="55"/></a>

</div>


[oi-kit](https://goose-docs.ai/docs/oi-kit/) provides the reusable Rust components for building agents. [goose](https://goose-docs.ai/docs/quickstart) is a complete agent built with oi-kit: use its desktop app or CLI, or make it the agent backend for your own application over ACP.

Both live in this repository. goose is part of the [Agentic AI Foundation (AAIF)](https://aaif.io/) at the Linux Foundation.

## Build with oi-kit

Compose an agent from a state machine, operations, tools, model providers, and context management. Your application owns the interface, policies, and storage.

- **Control how the agent works.** Compose operations for tool execution, approvals, compaction, and your application's own behavior.
- **Resume from saved state.** Supply your own storage and let the state machine determine what to do next from the persisted conversation.
- **Run in different environments.** Use the core runtime in native applications, on servers, or in WebAssembly hosts.
- **Run models in-process.** Load supported local models directly, without Ollama or a separate inference server, with control over model loading and inference.

Rust exposes the full agent runtime. Python and Kotlin bindings currently cover model providers, streaming, and conversation compaction. oi-kit is in alpha; use the documentation version that matches your dependencies.

- [Getting Started](https://goose-docs.ai/docs/oi-kit/hello-world) — build a small Rust agent with tools, streaming, and a saved conversation.
- [Demos](https://goose-docs.ai/docs/oi-kit/demos) — explore working applications and their source code.
- [Concepts](https://goose-docs.ai/docs/oi-kit/concepts) — understand the state machine, operations, providers, and authentication.
- [Reference](https://goose-docs.ai/docs/oi-kit/reference) — choose crates and find generated Rust, Python, and Kotlin API documentation.

## Use goose

goose is a general-purpose agent for coding, research, writing, automation, and data analysis. Use the native desktop app on macOS, Linux, or Windows, or work from the terminal with the CLI. Connect tools and data through the [Model Context Protocol (MCP)](https://modelcontextprotocol.io/).

Load local models directly inside goose, without a separate model server, or connect to [over 85 providers](https://goose-docs.ai/docs/getting-started/providers), including Anthropic, OpenAI, Gemini, OpenRouter, and Amazon Bedrock.

**[Download the desktop app](https://goose-docs.ai/docs/getting-started/installation)** for macOS, Linux, and Windows.

Or install the CLI:

```bash
curl -fsSL https://github.com/aaif-goose/goose/releases/download/stable/download_cli.sh | bash
```

Then follow the [goose Quickstart](https://goose-docs.ai/docs/quickstart) to configure a model and start a session.

## Build an app over ACP

Use the pre-built goose binary as the agent behind your own application through the [Agent Client Protocol (ACP)](https://agentclientprotocol.com/). Start it as a subprocess:

```bash
goose acp
```

Your app sends prompts and receives streamed responses, tool activity, and permission requests. goose supplies the agent, model connections, tools, and saved conversations; your app owns the interface and workflow. This is also how goose Desktop talks to its backend.

Follow [Build an app over ACP](https://goose-docs.ai/docs/oi-kit/acp/) for a working client example, then consult the [ACP extensions reference](https://goose-docs.ai/docs/oi-kit/acp/reference) for goose-specific capabilities.

## Quick links

- [Quickstart](https://goose-docs.ai/docs/quickstart)
- [Installation](https://goose-docs.ai/docs/getting-started/installation)
- [Tutorials](https://goose-docs.ai/docs/category/tutorials)
- [Documentation](https://goose-docs.ai/docs/category/getting-started)
- [Contributing](CONTRIBUTING.md)
- [Governance](https://github.com/aaif-goose/goose/blob/main/GOVERNANCE.md)
- [Custom Distributions](https://github.com/aaif-goose/goose/blob/main/CUSTOM_DISTROS.md) — build your own goose distro with preconfigured providers, extensions, and branding

## Need help?

- [Diagnostics & Reporting](https://goose-docs.ai/docs/troubleshooting/diagnostics-and-reporting)
- [Known Issues](https://goose-docs.ai/docs/troubleshooting/known-issues)

## Community

- [Discord](https://discord.gg/n8R5VaWDAn)
- [YouTube](https://www.youtube.com/@goose-oss)
- [LinkedIn](https://www.linkedin.com/company/goose-oss)
- [Twitter/X](https://x.com/goose_oss)
