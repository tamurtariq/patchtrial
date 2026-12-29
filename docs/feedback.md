# Independent maintainer check

Can you make a decision about one workflow change without help? Stop after ten minutes or at the first blocker. You need Python 3.11+ and a temporary virtual environment. No Git checkout, client credentials, paid calls or live runs are required.

1. Follow the [quick start](../README.md#try-the-alpha). Note setup time and the first confusing step. Run `patchtrial demo` once. Does the output explain why the change is on hold?
2. Pick a change you already evaluated. Before scoring, write down your own decision. Use one passing control and one target from your existing results. If you have no results handy, use the [sample JSON](../README.md#bring-your-own-results) as a practice run.
3. Save the report as `trial.json`. Use anonymous case names. Only mark a case `holdout` if its input stayed hidden until the change was frozen. Use `known` for everything else and `blocked` for a missing result. Run `patchtrial judge trial.json` once.
4. Compare the verdict with your decision. Would you keep, change or discard the proposal? What evidence was missing? If setup failed, stop there.

[Send a short report](https://github.com/tamurtariq/patchtrial/issues/new?template=alpha-feedback.md). Issues are public. Share counts and a paraphrased symptom only. Keep private code, logs, paths, credentials and unrevealed inputs out of the report.

The first pilot seeks three independent maintainers. We will track unaided completion, minutes to first verdict, cleanup problems and whether anyone returns with a second case. Demo results count as usability feedback only.
