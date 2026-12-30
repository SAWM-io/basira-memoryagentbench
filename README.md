# SAWM & Basira on MemoryAgentBench

![SAWM & Basira on MemoryAgentBench: 78.1 overall on all 2,071 questions](assets/memoryagentbench-card.png)

SAWM & Basira is a long-term memory API for AI agents. On [MemoryAgentBench](https://github.com/HUST-AI-HYZ/MemoryAgentBench)
(ICLR 2026), Basira with Claude Opus 5.6 as the reader scores **78.1 overall** on the 14 sources of the paper's main
table, 2,071 questions. Every answer and every judge reply is in this repository, with a script that recounts the scores.

## Compare

Scores out of 100. Overall is the mean of the four groups, as in the paper.

| System | Retrieval | Learning | Long texts | Changing facts | Overall | Reader | Run by |
|---|---:|---:|---:|---:|---:|---|---|
| **SAWM & Basira** | **95.1** | **56.4** | **79.1** | **82.0** | **78.1** | Claude Opus 5.6 | SAWM |
| [Omega Memory](https://github.com/HUST-AI-HYZ/MemoryAgentBench/issues/29#issuecomment-8153338973) ¹ | 94.9 | 55.1 | 70.2 | 73.5 | 73.4 | Claude Opus 5.6 | Future AGI |
| [Maqai S1](https://github.com/HUST-AI-HYZ/MemoryAgentBench/issues/31) | 89.1 | 52.2 | 55.2 | 68.5 | 66.2 | not disclosed | 36ZERO Vision |
| [LongMemOS](https://github.com/HUST-AI-HYZ/MemoryAgentBench/issues/26) | | | | 50.5 | 63.6 | DeepSeek V4.1 Flash | LongMemOS |

¹ With the same scoring as ours. Omega's own headline accepts only valid JSON for DetectiveQA and is 73.25.

Each team ran its own system. The figures of the other systems are copied from their posts on 30 December 2026.

## Our scores by source

| Group | Source | Questions | Metric | Score |
|---|---|---:|---|---:|
| Retrieval | `ruler_qa1_197K` | 100 | substring match | 98.0 |
| Retrieval | `ruler_qa2_421K` | 100 | substring match | 85.0 |
| Retrieval | `longmemeval_s*` | 300 | GPT-4o judge | 98.0 |
| Retrieval | `eventqa_full` | 500 | EventQA recall | 99.4 |
| Learning | `icl_banking77_5900shot_balance` | 100 | exact match | 96.0 |
| Learning | `icl_clinic150_7050shot_balance` | 100 | exact match | 100.0 |
| Learning | `icl_nlu_8296shot_balance` | 100 | exact match | 92.0 |
| Learning | `icl_trec_coarse_6600shot_balance` | 100 | exact match | 94.0 |
| Learning | `icl_trec_fine_6400shot_balance` | 100 | exact match | 92.0 |
| Learning | `recsys_redial_full` | 200 | recall@5 | 18.0 |
| Long texts | `infbench_sum_eng_shots2` | 100 | GPT-4o F1 | 68.0 |
| Long texts | `detective_qa` | 71 | exact match | 90.1 |
| Changing facts | `factconsolidation_sh_262k` | 100 | substring match | 97.0 |
| Changing facts | `factconsolidation_mh_262k` | 100 | substring match | 67.0 |

As in the paper, the five `icl` sources are averaged first, then averaged with `recsys_redial_full`.
Film recommendations: recall@1 is 7.3 and recall@10 is 27.5.

With the answers from the benchmark's own audit tool, which follows the latest fact in each text, FactConsolidation is
100 in single hop and 90 in multi hop.

## Setup

| Item | Setting |
|---|---|
| Benchmark | Code at commit `477003a`, dataset `ai-hyz/MemoryAgentBench` at revision `7ea0669` |
| Memory | Basira production cloud API, one memory per text, split into numbered parts of at most 1,000 characters |
| Recall | Basira's default adaptive recall |
| Reader | `claude-opus-5-6` in Claude Code, one new session per question, with `recall` as its only tool: no files and no web |
| Prompts | The benchmark's prompts for memory agents, no limit on output tokens |
| Work per question | About 5 model turns on average, about 30 for the novels |
| Judge | `gpt-4o-2024-08-06` with the benchmark's prompts. Its script names `gpt-4o-2024-05-13`, which OpenAI has retired |
| Scoring | The label without `label:` for the `icl` sources, the `answer` field for DetectiveQA. With raw exact match, both are 0 and the overall is 55.0 |
| Reader cost | $783 at list price for the answers in the main table, $492 of it for FactConsolidation |
| Dates | 29 and 30 December 2026 |

In `infbench_sum_eng_shots2_no63`, the text is Harold MacGrath's *The Goose Girl* and the reference summary describes
Shannon Hale's novel of the same name. Our score of 0 on it is counted.

## Check the numbers

```bash
python3 scripts/rescore.py
```

It needs only Python, no network and no model calls. It recounts every score above from the answers.

| Path | Content |
|---|---|
| `results/<source>.jsonl` | For each question: the question, the expected answer, our answer, turns, tokens and cost. For the novels, our summary only |
| `results/judge_longmemeval.jsonl`, `results/judge_infbench.jsonl` | Every reply of the GPT-4o judge |
| `results/summary.json` | The scores, written by the script |
| `comparison/published.json` | The figures of the other systems, with their sources |
| `data/` | The film list and the latest facts, from MemoryAgentBench and its audit tool |
| `scripts/rescore.py` | The recount |
| `charts/charts.py` | Draws the card |

To compare your own system question by question, use the `id` of each row: source, text number in the dataset file and
question number. `qa_pair_id` is the identifier given by the dataset.

## License

MIT for the files that we wrote. The questions, the expected answers and the files in `data/` come from
[MemoryAgentBench](https://github.com/HUST-AI-HYZ/MemoryAgentBench) (MIT, copyright 2026 Yuanzhe Hu), see `LICENSE`.
