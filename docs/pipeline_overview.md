# CRISP pipeline overview (documentation only)

CRISP is organized around five conceptual modules. This repository implements
only the local simulation, visual logging, and numeric-search utilities shown
in brackets below; it deliberately provides no executable orchestration.

| Conceptual module | Conceptual input | Conceptual output | Status here |
| --- | --- | --- | --- |
| Robot Structure Analyzer | Robot structural file | controllable joints, limits, morphology, visual joint dictionary | Metadata and visual dictionary utilities only |
| Robot Behavior Generator | Interaction situation and robot capability description | time-ordered behavior steps | Not implemented |
| Joint Code Generator | behavior steps, joint metadata, visual dictionary | joint-control sequence | Not implemented |
| Motion Evaluator | behavior context and visual log | critique and, if needed, refinement information | Not implemented |
| Behavior Refiner | a proposed numeric adjustment and external rewards | improved joint value or completion | Standalone RAS numeric search only |

The omitted modules are prompt-based LLM/VLM components in the research system.
Their interface can be expressed only at a high level here: structured robot
and scenario data in; behavior plans, controls, critiques, or refinement
information out. No prompt, scoring rule, parser, model client, or connection
between those interfaces is released.

## Conceptual data flow

```text
Robot structural file
        |
        v
Robot Structure Analyzer ----> joint metadata + ROM full/zoom images
        |                                      |
        |                                      v
        |                         Joint Code Generator (not released)
        v                                      |
Robot Behavior Generator (not released)        v
        |                              predefined joint controls
        +--------------------------------------+
                                               |
                                               v
                     simulator + Keyframe-based Visual Logger
                         (full and zoomed keyframe images)
                                               |
                                               v
                         Motion Evaluator (not released)
                                               |
                                               v
                         Behavior Refiner (not released)
                                               |
                                      RAS numeric search [released]
```

The visual logger's image pairs are conceptually inputs to the Motion
Evaluator. RAS is conceptually internal to the Behavior Refiner; it is exposed
here solely as a standalone numeric algorithm that accepts externally supplied
candidate rewards.

## Non-executable pseudocode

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

This is a documentation diagram, not a controller specification. The complete
generate–evaluate–regenerate loop is intentionally absent.
