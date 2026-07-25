# AI Editor V2 — Personal Editing Intelligence Upgrade

## Purpose

This document describes the next major architectural upgrade for the AI Editor.

The current pipeline works, but it is still heavily dependent on external LLM APIs (Groq and Gemini), and the editing intelligence is too simplistic. The goal of this upgrade is to transform the system into a true personal AI video editor that understands my editing style and makes editing decisions autonomously.

This is NOT just an API replacement.

This is an architectural redesign of the AI reasoning layer.

---

# Current Problems

## 1. External API dependency

The current system depends on:

- Groq
- Gemini

Problems:

- API limits
- Model deprecations
- Downtime
- Quotas
- Rate limits
- Internet dependency
- Different outputs depending on provider

Example:

Groq model became deprecated.

Gemini endpoint changed.

The pipeline completed using heuristic fallback.

The resulting edit was poor because the AI reasoning layer never actually executed.

The editing intelligence should never disappear simply because an API failed.

---

## 2. Heuristic fallback

Current behaviour:

Video

↓

Groq

↓

Gemini

↓

Heuristic fallback

↓

Edited video

This is incorrect.

If the AI reasoning engine is unavailable, the pipeline should NOT silently continue with poor editing.

Instead:

Video

↓

AI unavailable

↓

Pipeline should stop with a meaningful error.

---

## 3. Editing intelligence is too primitive

The current system behaves like:

"Cut at 01:40"

"Zoom at 02:13"

This is not intelligent editing.

The system should understand WHY a cut or zoom should happen.

---

# New Architecture

The editing engine must become multimodal.

Instead of only analysing transcripts, it must analyse:

- Video frames
- Scene changes
- Faces
- Objects
- Screen content
- Motion
- Camera movement
- Audio
- Silence
- Voice energy
- Transcript
- Sentence meaning
- Topic changes
- Speaking style

The LLM should reason over all of this information.

---

# Replace External APIs

Remove dependency on:

- Groq
- Gemini

Replace with:

Local LLM

Preferred model:

Qwen3 8B

Alternative:

Qwen3 4B

The model must run locally inside Google Colab.

The system must never require API keys for reasoning.

---

# Local Model Loading

At runtime:

Check if model already exists.

If yes:

Load immediately.

If not:

Download from Google Drive.

Load.

Continue pipeline.

Never redownload unnecessarily during the same runtime.

---

# AI Responsibilities

The LLM must NOT directly edit videos.

The LLM should ONLY reason.

Its responsibilities:

- analyse editing context
- understand transcript
- understand video state
- understand audio state
- understand visual state
- understand editing style
- generate editing decisions
- generate metadata
- generate Shorts candidates

The editing engine executes those decisions.

---

# Editing Engine

Continue using:

FFmpeg

MoviePy

OpenCV

PySceneDetect

Whisper

The LLM only produces structured editing decisions.

---

# Multimodal Video Representation

Instead of giving the LLM only:

Transcript

The system should build a structured representation.

Example:

Time

Visual

Audio

Speech

Scene

Objects

Emotion

Context

Importance

Every section of the video should contain:

- transcript
- timestamps
- speaking speed
- silence
- voice energy
- detected faces
- screen content
- scene duration
- motion level
- camera movement
- previous scene
- next scene

The LLM reasons using this structured representation.

---

# Personal Editing Intelligence

The system must learn MY editing style.

This is NOT traditional model training.

Instead:

The system should continuously build an editing knowledge base.

---

# Reference Learning System

I will provide:

Raw video

↓

Final edited video

The system should compare them.

Determine:

What changed?

Examples:

Cuts

Removed silence

Zooms

Captions

B-roll

Transitions

Music

Effects

Pacing

This comparison becomes training data.

---

# Editing Behaviour Database

Instead of simple rules,

Create a database of editing behaviour.

Example:

Situation:

Speaker emphasises an important concept.

Observed behaviour:

Creator zooms in.

Example:

Situation:

Long silence.

Observed behaviour:

Creator removes silence.

Example:

Situation:

Screen recording changes topic.

Observed behaviour:

Creator inserts transition.

Store hundreds of these observations.

---

# Style Profile

Replace the current simple style profile.

Create a rich style profile.

It should contain:

Average pacing

Average cut duration

Preferred zoom strength

Preferred caption style

Preferred transition style

Preferred music level

Preferred silence threshold

Preferred B-roll usage

Preferred intro style

Preferred outro style

Preferred Shorts style

This profile should evolve automatically.

---

# Reference Database

Store previous videos.

Each reference video should include:

Raw video

Final video

Transcript

Editing decisions

Scene analysis

Audio analysis

Visual analysis

Embeddings

When editing a new project,

retrieve similar reference videos.

The AI reasons using those references.

---

# AI Decision Making

The LLM should NOT output:

Cut at 01:40.

Instead,

it should reason.

Example:

Current scene:

Speaker introduces the main concept.

Voice energy increased.

Face visible.

Important explanation.

Previous similar videos used subtle zoom.

Decision:

Apply 110% zoom over 2 seconds.

Reason:

Matches creator style.

Every decision should contain reasoning.

---

# Feedback Learning

After editing,

the Review page should allow:

Accept edit

Reject edit

Modify edit

Add notes

Examples:

Too many zooms

Remove this cut

Great timing

More aggressive pacing

Save this feedback.

Use it to improve future edits.

---

# Shorts Generator

Current implementation generated:

0 Shorts

This must be redesigned.

Create a dedicated Shorts Intelligence module.

It should:

Analyse every segment.

Calculate:

Hook strength

Standalone context

Entertainment value

Educational value

Completion probability

Topic uniqueness

Score every candidate.

Generate the best Shorts.

Never randomly crop clips.

---

# Preview System

Current preview buttons do not work.

Investigate.

Fix:

Review page

Preview buttons

Download buttons

Drive links

Ensure preview videos stream correctly.

Ensure downloads work.

---

# Output Links

The frontend should generate proper Google Drive links.

Do not expose raw file IDs.

Generate usable preview URLs.

Generate download URLs.

---

# Email Improvements

Current email sends:

me → me

This is acceptable for a personal application.

However,

future support for multiple users should send:

AI Editor

↓

User

instead of

User

↓

User

The sender should eventually become:

noreply@my-domain.com

using a proper email provider.

---

# Checkpoint System

Keep the checkpoint system.

It is one of the strongest parts of the architecture.

Requirements:

Every stage saves output.

Resume after Colab disconnect.

Resume after runtime crash.

Resume after internet interruption.

Resume after browser closes.

Never repeat completed work.

---

# Pipeline Behaviour

The pipeline should become:

Validation

↓

Video Analysis

↓

Audio Analysis

↓

Speech Analysis

↓

Scene Analysis

↓

Reference Retrieval

↓

Personal AI Reasoning

↓

Editing Plan

↓

Video Editing

↓

Shorts Generation

↓

Metadata Generation

↓

Packaging

↓

Upload

↓

Email

---

# Future Fine Tuning

Do NOT implement full fine tuning now.

First implement:

Reference Learning

Behaviour Database

Style Profile

Feedback Learning

Reference Retrieval

After enough examples exist,

fine tuning may become useful.

---

# Code Quality Requirements

Refactor cleanly.

Do not break existing pipeline.

Keep modular architecture.

Each subsystem should be replaceable.

Avoid hardcoded values.

Use typed data structures.

Document all new modules.

Add logging.

Add unit-testable functions where possible.

---

# Final Goal

The final system should behave like a personal video editor.

It should understand:

how I edit

why I edit

when I cut

when I zoom

when I add captions

when I create Shorts

how I pace videos

how I build hooks

how I end videos

It should continuously improve as I edit more videos.

Eventually, the system should feel like a clone of my editing style rather than a generic AI video editor.

This is the long-term vision of AI Editor.