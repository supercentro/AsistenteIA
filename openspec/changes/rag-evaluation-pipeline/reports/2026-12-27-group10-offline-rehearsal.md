# Group 10: offline rehearsal of the format comparison (2026-12-27)

Base `e7bd0db`, branch `feature/rag-eval-format-comparison`, uncommitted. Image `aeval-frozen/ragas:e7bd0db`, code mounted read only. No Gemini request.

## Request bodies (`verify_formats.py`, `--network none`, the two archived inputs)

Each pair differs only in `tools`, `toolConfig`, `generationConfig.responseMimeType` and `generationConfig.responseSchema`. `contents`, `systemInstruction`, `maxOutputTokens` 4096, `temperature`, `topP` and `safetySettings` are equal, and both schemas declare the same fields and descriptions. The same check runs `diagnose.py --compare-formats` and confirms that each request is in the format of its arm.

Mutation check (a copy whose schema arm builds `RagasJudge`): the check fails. It compensates that the schema adapter had no failing run of its own before it was written.

```text
=== real
== follow-02, statements: control 151eae0b5f7e51df, schema cf3e2dd6ef4f33b7
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== follow-02, verdicts: control 92d524941f51685a, schema d285c4f90767fd54
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== ans-hi04, statements: control fd8db0aafed7bef6, schema 061617adbbc354cf
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== ans-hi04, verdicts: control 41eb9ca117b6f61e, schema 0f2172f15aa32be3
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== diagnose.py: exit 0, 40 requests, in the order of the arms: True
hosts contacted or looked up: ['127.0.0.1']
all checks passed
exit 0
=== MUTATED
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== follow-02, verdicts: control 92d524941f51685a, schema d285c4f90767fd54
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== ans-hi04, verdicts: control 41eb9ca117b6f61e, schema 0f2172f15aa32be3
   differ: generationConfig.responseMimeType, generationConfig.responseSchema, toolConfig, tools
== diagnose.py: exit 0, 40 requests, in the order of the arms: False
hosts contacted or looked up: ['127.0.0.1']
FAILED diagnose.py: the format sent is not the one of the arm
FAILED diagnose.py: the report declares {'tools': None, 'schema': None}
2 checks failed
exit 1
```

## Rehearsal through the host command (stand-in, internal network)

`--cut 4`, `--unusable 3` (empty outputs) and `--fail-after 9`. The reading of the `cut` run was made with marks generated to cover every claim: it shows the mechanics, not a judgement.

```text
clean exit 0 requests 40 {('schema', 'scored'): 10, ('tools', 'scored'): 10} sheet 20 settings {'tools': None, 'schema': 'response_schema'}
cut exit 0 requests 36 {('schema', 'scored'): 8, ('schema', 'unusable'): 2, ('tools', 'scored'): 8, ('tools', 'unusable'): 2} sheet 20 settings {'tools': None, 'schema': 'response_schema'}
empty exit 0 requests 37 {('schema', 'scored'): 9, ('schema', 'unusable'): 1, ('tools', 'scored'): 8, ('tools', 'unusable'): 2} sheet 20 settings {'tools': None, 'schema': 'response_schema'}
lost exit 1 requests 15 {('schema', 'lost'): 2, ('schema', 'not_sent'): 6, ('schema', 'scored'): 2, ('tools', 'lost'): 1, ('tools', 'not_sent'): 7, ('tools', 'scored'): 2} sheet 20 settings {'tools': None, 'schema': 'response_schema'}
reading: does not meet
schema follow-02 1: no usable output
schema ans-hi04 1: no usable output
tools follow-02 1: no usable output
tools ans-hi04 1: no usable output
faithfulness of follow-02 (input of pilot run 2), 5 times per format
faithfulness of ans-hi04 (input of pilot run 1), 5 times per format
40 requests planned, cap 50 with the passing retries
ledger: 12 left of 509
would be refused: a real run needs --allow-real-provider
docker resources unchanged (306 lines)
ledger before ed9a7e5069ce2fd8 after ed9a7e5069ce2fd8
```

`verify_offline.py` of the measurement adapter: all checks passed.
