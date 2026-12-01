# 4-Domain English A/B Showcase Report (Frontend / LLM / Agent / OSS Survey)

- **Total Reading Time**: Reduced from **`254s` to `240s`** (average word-count delta **`+2.0%`** with higher invariant & kill-criteria density).
- **SQLite Lookup Overhead**: **`< 2ms`** in-process (`~30ms` cold CLI subprocess).

| Case | Group A Words (Time) | Group B Words (Time) | Word Delta | Matched SQLite Nodes | Key Alignment Gain |
| --- | --- | --- | --- | --- | --- |
| **1. Web Frontend · 80 chunks/s Streaming Jank** | 352w (~84s) | **205w (~49s)** | **-41.8%** | `React Fiber & startTransition` (anchor), `requestAnimationFrame (rAF)` (anchor), `MLA & RadixAttention Block Invalidation` (frontier) | Strips Fiber/rAF textbook definitions; isolates O(N^2) re-parse invariant |
| **2. LLM Inference · 8x TTFT Spike from Dynamic Prefix** | 294w (~70s) | **235w (~56s)** | **-20.1%** | `KV Cache & Prefix Caching` (anchor), `MLA & RadixAttention Block Invalidation` (frontier), `Webpack Content-Hash Cascade Invalidation` (anchor) | Bridges Radix block invalidation via Webpack content-hash cascade analogy |
| **3. Agent Architecture · Biased Prompt & Glossary Lock** | 197w (~47s) | **271w (~65s)** | **+37.6%** | `Subagent Handoff Isolation` (anchor), `KV Cache & Prefix Caching` (anchor) | Pushes back on sycophantic shared-context hunch using Pugh 0-Baseline matrix |
| **4. OSS Agent Survey · Claude Code vs Aider vs Cline vs OpenHands** | 221w (~53s) | **292w (~70s)** | **+32.1%** | `Claude Code (Agentic Search)` (anchor), `Aider RepoMap (Tree-sitter PageRank)` (familiar) | Replaces 4 isolated blurbs with Claude Code 0-Baseline matrix + HTML board |
