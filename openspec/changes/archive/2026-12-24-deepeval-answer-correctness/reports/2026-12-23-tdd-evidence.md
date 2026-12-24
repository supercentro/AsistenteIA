# TDD evidence

Command, from `backend/`: `python -m pytest tests/unit/test_judge_*.py -q -p no:cacheprovider`.
The profile pins of `test_judge_profiles.py` passed before the refactor, as task 2.1 asks.

## Before the implementation

```
ERROR tests/unit/test_judge_correctness.py
ERROR tests/unit/test_judge_results.py
ERROR tests/unit/test_judge_transport.py
ERROR tests/unit/test_judge_trial.py
ERROR tests/unit/test_judge_deepeval_command.py::test_a_stand_in_trial_writes_report_trace_and_manifest
ERROR tests/unit/test_judge_deepeval_command.py::test_a_real_run_is_refused_before_the_authorisation[no labels]
ERROR tests/unit/test_judge_deepeval_command.py::test_a_real_run_is_refused_before_the_authorisation[draft plan]
ERROR tests/unit/test_judge_deepeval_command.py::test_a_real_run_is_refused_before_the_authorisation[control not correct]
ERROR tests/unit/test_judge_deepeval_command.py::test_a_cap_above_the_ceiling_is_refused
FAILED tests/unit/test_judge_isolation.py::test_module_imports_only_the_standard_library_and_the_harness[tests.evaluation.judge.correctness]
FAILED tests/unit/test_judge_isolation.py::test_module_imports_only_the_standard_library_and_the_harness[tests.evaluation.judge.trial]
FAILED tests/unit/test_judge_isolation.py::test_module_imports_only_the_standard_library_and_the_harness[tests.evaluation.judge.results]
3 failed, 194 passed, 9 errors in 4.23s
```

The compare of a trial report was added later, also test first (1 failed, 7 passed: `KeyError: 'header'`).

## Before the fixes of the adversarial review

```
FAILED tests/unit/test_judge_deepeval_command.py::test_a_plan_of_another_input_is_refused[source_sha256]
FAILED tests/unit/test_judge_deepeval_command.py::test_a_plan_of_another_input_is_refused[cases]
FAILED tests/unit/test_judge_results.py::test_a_trial_that_did_not_pass_is_not_a_baseline
FAILED tests/unit/test_judge_trial.py::test_a_run_closed_by_unusable_results_is_not_measured
FAILED tests/unit/test_judge_trial.py::test_a_rejected_request_is_asked_again_and_gates_are_not_measured
FAILED tests/unit/test_judge_trial.py::test_a_difference_of_exactly_the_threshold_passes
FAILED tests/unit/test_judge_trial.py::test_a_resume_plans_no_classification_for_an_answer_already_correct
7 failed, 247 passed in 4.88s
```

`test_an_unusable_control_is_not_reported_as_missed` (second review) failed before its fix (1 failed, 255 passed).

## Deviation

Several guards of the review already existed and only lacked a test, so those tests passed when written. The
reviewer's mutation check compensates: 15 of 16 removed guards made a test fail; the remaining one is covered since by
`test_stability_with_too_few_pairs_is_not_measured`, which was not mutation-checked again.
