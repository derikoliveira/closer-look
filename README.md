# closer-look

AI-assisted document extraction with confidence-based human review.

> Work in progress: final project (TCC).

## Idea

Companies still spend a lot of time manually checking documents. This project explores using an LLM to extract the key fields from those documents, estimating how confident the model is in each field, and sending only the uncertain ones to a person for review. Corrections can then feed back into the extraction.

The goal is to compare the process before and after: how much time, cost and error the review takes with and without the automation.

## Data

Only public data:

- **Invoices:** receipts from the Câmara dos Deputados parliamentary expense quota ([CEAP](https://dadosabertos.camara.leg.br/swagger/api.html?tab=staticfile)), which come with hand-entered fields to compare against.
- **Contracts:** public contracts from PNCP, through its [public API](https://pncp.gov.br/api/consulta/swagger-ui/index.html).

The focus is on digital PDFs, as they usually arrive at a company, not scans or photos.

The documents carry personal data, so everything after the download reads an anonymized copy: CPFs, names of natural persons, e-mails and phone numbers are swapped for synthetic values, the same ones in the text and in the ground truth. The mapping back to the real values stays in `data/private/`, which never leaves the machine.

## Setup

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv sync
uv run scripts/download_invoices.py --year 2026 --limit 50
uv run scripts/anonymize.py --year 2026    # swaps CPFs, names, e-mails, phones; read data/anon/2026/review.txt
uv run scripts/build_truth.py --year 2026  # ground-truth sheet to check by hand
```

## References

The ones the report builds on, from its bibliography:

- [Confidence Estimation for Information Extraction](https://aclanthology.org/N04-4028/) (Culotta and McCallum, 2004)
- [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html) (Guo et al., 2017)
- [Calibrating Structured Output Predictors for Natural Language Processing](https://doi.org/10.18653/v1/2020.acl-main.188) (Jagannatha and Yu, 2020)
- [What Makes Good In-Context Examples for GPT-3?](https://doi.org/10.18653/v1/2022.deelio-1.10) (Liu et al., 2022)
- [Self-Consistency Improves Chain of Thought Reasoning in Language Models](https://arxiv.org/abs/2203.11171) (Wang et al., 2023)
- [Can LLMs Express Their Uncertainty?](https://arxiv.org/abs/2306.13063) (Xiong et al., 2024)
- [Beyond Accuracy: Model Confidence in Key Information Extraction with Conformal Prediction](https://doi.org/10.1007/s10032-026-00572-y) (Rombach and Mehdiyev, 2026)
