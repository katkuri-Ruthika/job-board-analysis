# Student job board: application funnel analysis

Three months of applications (July to September 2026) on a student job board,
used to answer three business questions. The dataset is made up for the task.

| Question | Answer |
|---|---|
| Which source brings the most hires per 100 applications? | Referral (10.7), but not in every role category |
| Are applicants who finish all 4 steps shortlisted more often? | Yes: 48% vs 9% |
| Do paid roles reply faster than unpaid ones? | Yes: median 3 vs 7 days; never replied 13% vs 30% |

![Share of applications with a reply by day, paid vs unpaid](outputs/reply_speed_paid_vs_unpaid.png)

## Run it

    pip install -r requirements.txt
    python analysis.py

The script prints every number used in the note and writes the chart, the cleaned
data and the role-level table to `outputs/`.

## Files

- `analysis.py`: cleaning, checks, the three answers and the chart
- `note.md`, `note.pdf`: note to the manager
- `data/`: the input file, unchanged
- `outputs/`: chart, cleaned data, role-level table, printed results

## Method

- Exact duplicate rows are dropped; labels are standardised; blank sources are kept as `unknown`.
- Rates use all applications in the group as the denominator.
- "Never heard back" means `days_to_first_reply` is blank in this extract.
- Median reply time covers only applications that got a reply.
- Referral is compared with other sources using Fisher's exact test.
- Results are observational and do not show cause.

## Use of AI

Claude (an AI tool by Anthropic) wrote the first version of the analysis script,
the chart, the note and this README.

**What I changed:** _fill this in before submitting._
