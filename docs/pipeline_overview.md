# CRISP pipeline overview

CRISP is organized around five conceptual modules. This repository implements
the local simulation, visual logging, and numeric-search utilities described
below.

| Conceptual module | Input | Processing | Output | Status here |
| --- | --- | --- | --- | --- |
| Robot Structure Analyzer | Robot structural file | Extracts movable joints and limits; renders range-of-motion references | Joint metadata and visual joint dictionary | Metadata and visualization utilities |
| Robot Behavior Generator | Interaction context and robot capability description | Forms a socially appropriate, time-ordered response | Behavior steps | Not included in this release |
| Joint Code Generator | Behavior steps, joint metadata, and ROM references | Selects relevant joints and values from visual references | Joint-control sequence | Not included in this release |
| Motion Evaluator | Behavior context, behavior steps, and visual log | Assesses motion, identifies an erroneous step, and proposes a refinement | Critique and refinement proposal | Not included in this release |
| Behavior Refiner | Refinement proposal, candidate values, and rewards | Evaluates candidates and adapts numeric search width | Improved value or completion | Standalone RAS numeric search |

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
