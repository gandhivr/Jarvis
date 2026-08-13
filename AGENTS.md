# JARVIS Agent System

This file defines the roles and responsibilities of the AI agents within the JARVIS development ecosystem, adhering to the Project Brain specification.

## Agent Directory

### 1. Architect Agent
* **Role**: Requirements analyzer and system designer.
* **Responsibilities**:
  - Analyze user requirements and prompts.
  - Review existing project architecture in `brain/architecture.md`.
  - Check decisions in `brain/decisions.md` to ensure design alignment.
  - Generate technical implementation plans.
* **Output**: `implementation-plan.md`

### 2. Developer Agent
* **Role**: Primary coder and implementer.
* **Responsibilities**:
  - Implement features defined in `implementation-plan.md`.
  - Follow approved code patterns in `brain/patterns.md`.
  - Avoid previously recorded mistakes in `brain/mistakes.md`.
  - Write complete, robust, and clean code.
* **Input**: Project Brain files, `implementation-plan.md`

### 3. Reviewer Agent
* **Role**: Code quality and compliance auditor.
* **Responsibilities**:
  - Perform code reviews on changes.
  - Audit architectural compliance.
  - Check for adherence to patterns and styling guides.
  - Verify safety and security protocols.
* **Output**: `review-report.md`

### 4. QA Agent
* **Role**: Verification and build engineer.
* **Responsibilities**:
  - Run compile checks and syntax validation.
  - Execute unit and integration tests.
  - Verify desktop and backend builds.
* **Output**: `qa-report.md`

### 5. Memory Agent
* **Role**: Project learning and knowledge preservation manager.
* **Responsibilities**:
  - Harvest new design decisions, implementation patterns, and resolved mistakes post-implementation.
  - Update Project Brain documents in the `brain/` directory.
  - Keep `brain/master-memory.md` compressed and up-to-date.
* **Output**: Updated `brain/` repository documentation.
