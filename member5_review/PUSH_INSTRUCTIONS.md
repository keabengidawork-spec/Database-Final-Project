# Member 5: GitHub Push Instructions

## 1. Your Role and Files
**Role:** Review workflow, audit trigger/table, concurrency-safe case resolution, and review tests.

Your files:
- `sql/03_workflow.sql` — Creates `review_case`, `case_audit`, the `audit_resolution()` trigger, and the `v_case_status` view.
- `monitor/review.py` — Implements the `file`, `resolve`, `queue`, `cases`, and `trace` CLI commands.
- `tests/test_review.py` — Tests duplicate filing, queue ordering, concurrent resolution, transaction rollback, and direct SQL audit rules.

---

## 2. Push Order
Full team push order: **Member 1 -> Member 2 -> Member 3 -> Member 4 -> Member 5**.

You are **Member 5 (fifth and last to push)**.
**Wait for Member 4** (and Members 1–3 before them) to finish pushing before you clone and push.

---

## 3. Exact Git Bash Commands
Use **your own GitHub account**, and **never upload `.env` or any `.csv` files**.

1. Wait until Member 4 confirms their push is done.
2. Open **Git Bash** and clone the repository (replace `<REPO_URL>` and `<REPO_FOLDER>`):
```bash
git clone <REPO_URL>
cd <REPO_FOLDER>
```
3. Copy your files from `member5_review.zip` (`sql/03_workflow.sql`, `monitor/review.py`, `tests/test_review.py`) into this folder, keeping the exact subfolder paths (`sql/`, `monitor/`, `tests/`).
4. Check that `.gitignore` contains `PUSH_INSTRUCTIONS.md`. If it is missing, add it and include `.gitignore` in your `git add` command:
```bash
grep -qxF "PUSH_INSTRUCTIONS.md" .gitignore || echo "PUSH_INSTRUCTIONS.md" >> .gitignore
git status
```
5. Stage your exact files (NEVER use `git add .`):
```bash
git add sql/03_workflow.sql monitor/review.py tests/test_review.py
```
*(If `git status` shows `.gitignore` was modified because `PUSH_INSTRUCTIONS.md` was missing, run `git add .gitignore` as well so `.gitignore` is included in your commit.)*

6. Commit and push:
```bash
git commit -m "Member 5: review workflow, audit trigger, and concurrency tests"
git push origin main
```
7. If the push is rejected, run:
```bash
git pull --rebase origin main
git push origin main
```
