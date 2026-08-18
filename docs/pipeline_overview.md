# CRISP pipeline overview

CRISP is organized around five conceptual modules. This repository implements
the local simulation, visual logging, and numeric-search utilities described
below.

| Conceptual module | Conceptual input | Conceptual output | Status here |
| --- | --- | --- | --- |
| Robot Structure Analyzer | Robot structural file | controllable joints, limits, morphology, visual joint dictionary | Metadata and visual dictionary utilities only |
| Robot Behavior Generator | Interaction situation and robot capability description | time-ordered behavior steps | Not included in this release |
| Joint Code Generator | behavior steps, joint metadata, visual dictionary | joint-control sequence | Not included in this release |
| Motion Evaluator | behavior context and visual log | critique and, if needed, refinement information | Not included in this release |
| Behavior Refiner | a proposed numeric adjustment and external rewards | improved joint value or completion | Standalone RAS numeric search only |

The remaining modules are prompt-based LLM/VLM components in the research
system. At a high level, they transform structured robot and scenario data into
behavior plans, controls, critiques, or refinement information. Prompt
templates, scoring rules, parsers, model clients, and their orchestration are
not included here.

## Conceptual data flow

```text
Robot structural file
        |
        v
Robot Structure Analyzer ----> joint metadata + ROM full/zoom images
        |                                      |
        |                                      v
        |                         Joint Code Generator (not included)
        v                                      |
Robot Behavior Generator (not included)        v
        |                              predefined joint controls
        +--------------------------------------+
                                               |
                                               v
                     simulator + Keyframe-based Visual Logger
                         (full and zoomed keyframe images)
                                               |
                                               v
                         Motion Evaluator (not included)
                                               |
                                               v
                         Behavior Refiner (not included)
                                               |
                                      RAS numeric search [included]
```

The visual logger's image pairs are conceptually inputs to the Motion
Evaluator. RAS is conceptually internal to the Behavior Refiner; it is exposed
here solely as a standalone numeric algorithm that accepts externally supplied
candidate rewards.

## Pipeline sketch

```text
analyze robot structure and make ROM visual references
form behavior steps from a situation and robot capabilities
form bounded joint controls from each behavior step and visual references
simulate controls; log full/zoom keyframes
evaluate the visual log
if a numeric joint adjustment is required:
    repeatedly evaluate externally proposed candidate values
    update only the candidate search width with RAS
```

This diagram summarizes the full research pipeline; the repository contains
the utilities identified above.
