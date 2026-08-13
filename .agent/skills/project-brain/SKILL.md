---
name: project-brain
description: Persistent project intelligence layer and long-term memory for AI-powered software development.
---
# Project Brain

Project Brain is a persistent intelligence layer for AI-powered software development. Instead of forcing AI agents to repeatedly analyze the same codebase, Project Brain continuously builds, maintains, and evolves a compressed understanding of the project. The system acts as the project’s long-term memory, allowing AI agents to make informed decisions, follow established patterns, avoid previous mistakes, and maintain architectural consistency.

Project Brain transforms AI from a temporary coding assistant into a persistent engineering teammate.

---

## Problem Statement

Modern AI coding workflows suffer from four major problems:

### 1. Context Amnesia
Every new session requires the AI to rediscover:
* Architecture
* Folder structure
* APIs
* Services
* Business logic
* Previous decisions

### 2. Token Waste
Large codebases require:
* Repeated repository scans
* Repeated architecture analysis
* Repeated pattern discovery

Resulting in excessive token consumption.

### 3. Architectural Drift
Different prompts generate:
* Different patterns
* Different coding styles
* Duplicate implementations

Leading to inconsistent systems.

### 4. Lack of Institutional Knowledge
* When a bug is fixed, the solution is forgotten.
* When an architectural decision is made, the reasoning disappears.
* The same mistakes are repeated.

---

## Solution

Project Brain creates a persistent project intelligence layer. Instead of reading the entire repository repeatedly, AI agents read a curated knowledge system that summarizes the project. This knowledge system evolves after every successful task.

---

## Core Objectives

* **Objective 1: Reduce Context Consumption** - Target: Reduce repository analysis by 70–95%.
* **Objective 2: Preserve Engineering Knowledge** - Store architecture, decisions, patterns, lessons learned, and known issues.
* **Objective 3: Increase Development Speed** - Enable AI agents to understand projects faster, navigate repositories faster, and implement features faster.
* **Objective 4: Create Consistency** - Ensure every future implementation follows existing architecture, patterns, and decisions.

---

## System Architecture

### High-Level Flow
```
User Request
    ↓
Project Brain
    ↓
Architect Agent
    ↓
Developer Agent
    ↓
Reviewer Agent
    ↓
QA Agent
    ↓
Memory Agent
    ↓
Project Brain Updated
```

### Directory Structure
```
project/
├── AGENTS.md
├── brain/
│   ├── master-memory.md
│   ├── memory.md
│   ├── architecture.md
│   ├── patterns.md
│   ├── decisions.md
│   ├── mistakes.md
│   ├── roadmap.md
│   ├── glossary.md
│   ├── dependency-graph.md
│   └── feature-map.md
├── skills/
├── workflows/
└── source-code/
```

---

## Brain Components

### [master-memory.md](file:///d:/jarvis/brain/master-memory.md)
* **Purpose**: Compressed project intelligence. This is the first file every agent reads.
* **Contains**: Architecture summary, key decisions, important patterns, known issues, roadmap snapshot.
* **Target Size**: Under 5,000 words.

### [memory.md](file:///d:/jarvis/brain/memory.md)
* **Purpose**: Central project summary.
* **Contains**: What the project does, key features, current state, active work.

### [architecture.md](file:///d:/jarvis/brain/architecture.md)
* **Purpose**: Complete architectural understanding.
* **Contains**: Frontend, backend, middleware, database, services, integrations.

### [patterns.md](file:///d:/jarvis/brain/patterns.md)
* **Purpose**: Store approved implementation patterns.
* **Example**: Authentication Pattern, Preferred API Pattern, Database Access Pattern, UI Component Pattern.

### [decisions.md](file:///d:/jarvis/brain/decisions.md)
* **Purpose**: Store important engineering decisions.
* **Example**: Decision: Use Supabase; Reason: Fast implementation and scalability; Alternatives: Firebase, MongoDB.

### [mistakes.md](file:///d:/jarvis/brain/mistakes.md)
* **Purpose**: Prevent repeated failures.
* **Example**: Problem: Infinite middleware redirect; Cause: Authentication route not excluded; Fix: Add auth route bypass; Status: Resolved.

### [glossary.md](file:///d:/jarvis/brain/glossary.md)
* **Purpose**: Store project terminology.
* **Example**: Workspace, Tenant, Campaign, Organization, Subscription.

### [dependency-graph.md](file:///d:/jarvis/brain/dependency-graph.md)
* **Purpose**: Map file relationships.
* **Example**: Frontend → API Layer → Services → Database.

### [feature-map.md](file:///d:/jarvis/brain/feature-map.md)
* **Purpose**: Map features to files.
* **Example**: Authentication; Files: login.tsx, middleware.ts, auth.ts; Dependencies: Database, Session Service.

### [roadmap.md](file:///d:/jarvis/brain/roadmap.md)
* **Purpose**: Store future direction.
* **Contains**: Upcoming features, planned architecture changes, product milestones.

---

## Agent System

### Architect Agent
* **Responsibilities**: Analyze requirements, review architecture, generate implementation plans.
* **Output**: `implementation-plan.md`

### Developer Agent
* **Responsibilities**: Write code, implement features, follow architecture.
* **Input**: Project Brain, Implementation Plan

### Reviewer Agent
* **Responsibilities**: Code quality review, security review, architectural compliance.
* **Output**: `review-report.md`

### QA Agent
* **Responsibilities**: Run tests, verify builds, validate functionality.
* **Output**: `qa-report.md`

### Memory Agent
* **Responsibilities**: Update `memory.md`, `patterns.md`, `decisions.md`, `mistakes.md`, `master-memory.md`. This agent is responsible for project learning.

---

## Development Workflow

### Before Every Task
Agents MUST:
1. Read `master-memory.md`
2. Read `architecture.md`
3. Read `patterns.md`
4. Read `decisions.md`

Only then begin implementation.

### During Task
Agents:
1. Create plan
2. Implement feature
3. Run tests
4. Review output

### After Task
Memory Agent:
1. Records new patterns
2. Records decisions
3. Records mistakes fixed
4. Updates compressed memory

---

## Token Optimization Strategy

* **Without Project Brain**: Repository Scan → 100,000+ Tokens Per Task
* **With Project Brain**: 
  * `master-memory.md` → 2,000–5,000 Tokens
  * `architecture.md` → 1,000–3,000 Tokens
  * `patterns.md` → 500–2,000 Tokens
  * **Result**: 70–95% reduction in context loading.

---

## Success Metrics

* **Intelligence Metrics**: Architecture accuracy, pattern reuse rate, decision recall rate.
* **Productivity Metrics**: Feature completion speed, reduced debugging cycles, faster onboarding.
* **Cost Metrics**: Token reduction, context compression ratio, repository scan reduction.

---

## Future Roadmap

* **Phase 1**: Persistent Project Memory
* **Phase 2**: Multi-Agent Coordination
* **Phase 3**: Automatic Knowledge Extraction
* **Phase 4**: Autonomous Refactoring
* **Phase 5**: Self-Improving Engineering Teams (continuous improvement through refactoring, benchmarking, security analysis, and documentation evolution)
