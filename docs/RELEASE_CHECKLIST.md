# Release checklist

Checked after creating the release tree on 2026-08-02. The checks below cover
`crisp_public_release/` only; original workspace files were neither changed nor
included.

| Check | Result | Evidence / action |
| --- | --- | --- |
| Actual research prompts | Pass | No prompt text, few-shot example, rubric, or template file was copied. Documentation states only module-level boundaries. |
| API keys and secret-like tokens | Pass | Static scan found no key-pattern match. |
| OpenAI/VLM/API calls or response parsing | Pass | Static scan of executable files found no API client, network, or response-parsing integration. |
| Behavior generator / joint-code generator / motion evaluator | Pass | No executable implementation. Only documentation describes their conceptual roles. |
| Automatic replanning or full controller | Pass | No controller, generated-code parser, `exec`, or `eval` call is present. |
| Ablation and human-study material | Pass | No ablation code, generated study media, CSV, or participant data copied. |
| Personal information | Pass | No personal data or local user path was found by the release scan. |
| Local absolute paths | Pass | Static scan found no Unix home-directory path, Windows-drive path, or file URI. Config paths are relative. |
| Original notebook | Pass | No `.ipynb` file is present. |
| Unverified third-party robot asset | Pass | No third-party robot XML, mesh, texture, image, or video is included. `tests/assets/minimal_arm.xml` is a newly authored minimal test fixture. |
| Generated media | Pass | No copied PNG/JPEG/MP4/AVI/MOV files are present; `sample_outputs/` contains only an explanatory README. |
| Dependency declaration | Pass | Runtime dependencies are declared in `pyproject.toml` and `requirements.txt`; pytest is declared as a development extra. |
| Functional test status | See below | Unit tests passed; renderer-dependent integration is skipped only because this environment cannot create an off-screen GL context. |

## Static commands used

The final scan searched executable files for network/API markers and dynamic
execution, searched the full release for absolute local paths and secret-like
tokens, and listed notebook/media extensions. All searches returned no matches
for prohibited executable content.

## Test status

The final local test command is:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q
```

Expected local status recorded for this release: six tests pass and the single
renderer/video integration test is skipped with an explicit message if MuJoCo
cannot initialize an off-screen renderer. This workspace's EGL and OSMesa
backends were unavailable, so image/video capture must be rerun on a host with
a usable MuJoCo off-screen OpenGL backend before publication.
