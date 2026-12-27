"""The RAGAS judge with a JSON schema response instead of a function call.

Only the format comparison of the diagnostic builds it: no scorer or pipeline can choose it. It
is `RagasJudge` itself with one argument of the client changed while it is built, so that the
model, prompt, settings, gate and trace are the ones of a measurement run.
"""

from functools import partial
from typing import Any
from unittest.mock import patch

import instructor
import ragas_judge
from ragas_judge import RagasJudge

# The library's structured output mode: `responseMimeType` and `responseSchema`.
SCHEMA_MODE = instructor.Mode.GENAI_STRUCTURED_OUTPUTS


class SchemaRagasJudge(RagasJudge):
    def __init__(self, **arguments: Any) -> None:
        build = partial(instructor.from_genai, mode=SCHEMA_MODE)
        with patch.object(ragas_judge.instructor, "from_genai", build):
            super().__init__(**arguments)
        self.metric_settings = {**self.metric_settings, "structured_output": "response_schema"}
