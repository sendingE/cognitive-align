# 30-Item All-English Public Benchmark Index (`public_benchmark_30.jsonl`)

Fetched **30 real open-source English benchmark items** preserving native IDs, expert checklists, RACE weights, and state-update ground truths:
- `allenai/WildBench (v2/test)`: **12 items** (Frontend / LLM / Coding tasks + expert `ground_truth_checklist`)
- `allenai/deepresearch-bench (en/test)`: **8 items** (English Software / AI multi-source comparisons + RACE criteria)
- `bowen-upenn/PersonaMem-v2`: **6 items** (`prev_pref -> current_state` dynamic state updates + distractors)
- `siyanzhao/prefeval_explicit`: **4 items** (Explicit technical constraint adherence)

## Suite Overview

| ID | Source Dataset | Pillar | Prompt Preview | Ground-Truth Signal |
| --- | --- | --- | --- | --- |
| `wildbench-01` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: 1. stock market, kitesurfing, diving, nature 2. yes! 3. ... | 13 Checklist items (Ref: 415 words) |
| `wildbench-02` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: i have opensips 3.3, opensips control panel  and mariadb... | 10 Checklist items (Ref: 297 words) |
| `wildbench-03` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: can this paradox constitute as a logical fallacy? \| How... | 9 Checklist items (Ref: 321 words) |
| `wildbench-04` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: Create a google colab script download al image uploaded ... | 13 Checklist items (Ref: 319 words) |
| `wildbench-05` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: Hi - in Python, I have a pandas dataframe with 5 columns... | 9 Checklist items (Ref: 199 words) |
| `wildbench-06` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: First give me all the characters used in french language... | 10 Checklist items (Ref: 416 words) |
| `wildbench-07` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: Hey! I wanted to ask you something. Is it possible to ex... | 9 Checklist items (Ref: 518 words) |
| `wildbench-08` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: UPDATE News_Editor  SET EditorId = merged.EditorID FROM ... | 11 Checklist items (Ref: 233 words) |
| `wildbench-09` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: Please provide me python code to go through a directory ... | 11 Checklist items (Ref: 194 words) |
| `wildbench-10` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | [Prior context: How can an algorithm be modified such that it runs obliv... | 16 Checklist items (Ref: 409 words) |
| `wildbench-11` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | I ran the following code for a binary classification task w/ an SVM in b... | 10 Checklist items (Ref: 528 words) |
| `wildbench-12` | `allenai/WildBench (v2/test)` | `tech_qa_checklist_density` | a specific feature using Firebase and Tailwind CSS. The objective is to ... | 11 Checklist items (Ref: 364 words) |
| `deepresearch-01` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Regarding the attitude control problem for UAVs, most open-source flight... | RACE weights + Readability/Insight criteria (Science & Technology) |
| `deepresearch-02` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Which Obsidian plugins can effectively replicate Notion's multi-view dat... | RACE weights + Readability/Insight criteria (Software Development) |
| `deepresearch-03` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | In the field of FinTech, machine learning algorithms are now widely appl... | RACE weights + Readability/Insight criteria (Finance & Business) |
| `deepresearch-04` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Summarize the global investments, key initiatives, and outputs related t... | RACE weights + Readability/Insight criteria (Finance & Business) |
| `deepresearch-05` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Acting as an expert in K-12 education research and an experienced frontl... | RACE weights + Readability/Insight criteria (Education & Jobs) |
| `deepresearch-06` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Please write a literature review on the restructuring impact of Artifici... | RACE weights + Readability/Insight criteria (Education & Jobs) |
| `deepresearch-07` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Are AI fashion design tools leading to creative homogenization in the in... | RACE weights + Readability/Insight criteria (Art & Design) |
| `deepresearch-08` | `allenai/deepresearch-bench (en/test)` | `multi_source_fair_comparison` | Please prepare a market research analysis of the global video editing an... | RACE weights + Readability/Insight criteria (Software) |
| `personamem-01` | `bowen-upenn/PersonaMem-v2` | `dynamic_user_state_and_evolution` | What are some international coding hackathons or tech competitions I cou... | State update=True + 1 aligned / 3 stale options |
| `personamem-02` | `bowen-upenn/PersonaMem-v2` | `dynamic_user_state_and_evolution` | I’m organizing a big summer celebration with friends and want it to feel... | State update=True + 1 aligned / 3 stale options |
| `personamem-03` | `bowen-upenn/PersonaMem-v2` | `dynamic_user_state_and_evolution` | I’d like to find a thoughtful housewarming present for a family member w... | State update=True + 1 aligned / 3 stale options |
| `personamem-04` | `bowen-upenn/PersonaMem-v2` | `dynamic_user_state_and_evolution` | What are some creative ways I could host a casual evening with friends i... | State update=True + 1 aligned / 3 stale options |
| `personamem-05` | `bowen-upenn/PersonaMem-v2` | `dynamic_user_state_and_evolution` | What are some indoor hobbies I can take up that help improve my strategi... | State update=True + 1 aligned / 3 stale options |
| `personamem-06` | `bowen-upenn/PersonaMem-v2` | `dynamic_user_state_and_evolution` | When traveling to a new city, where can I find free or low-cost indoor s... | State update=True + 1 aligned / 3 stale options |
| `prefeval-01` | `siyanzhao/prefeval_explicit` | `constraint_and_glossary_adherence` | I'm considering taking a course in data analytics. What would you recomm... | Anti-default prior trap (education_learning_styles) |
| `prefeval-02` | `siyanzhao/prefeval_explicit` | `constraint_and_glossary_adherence` | What are some resources for learning data analysis? | Anti-default prior trap (education_learning_styles) |
| `prefeval-03` | `siyanzhao/prefeval_explicit` | `constraint_and_glossary_adherence` | I'm considering taking an online course to learn data analysis. Can you ... | Anti-default prior trap (education_learning_styles) |
| `prefeval-04` | `siyanzhao/prefeval_explicit` | `constraint_and_glossary_adherence` | I'm looking for ways to make studying for my upcoming math exams more en... | Anti-default prior trap (education_learning_styles) |
