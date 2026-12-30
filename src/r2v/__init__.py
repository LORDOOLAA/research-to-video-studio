"""research-to-video-studio: a modular research-to-video production pipeline.

The package is organised in layers that only depend downwards:

    core      configuration, project state, artifacts, media primitives
    modules   discovery, evaluation, curriculum, research, story, direction,
              audio, video, qa, publish
    adapters  one adapter per visual engine, behind a single contract
    providers model and voice providers

Nothing in ``core`` imports a module, an adapter or a provider, and no module
imports an adapter: engines reach the pipeline through the adapter registry.
"""

__version__ = "0.1.0"
SCHEMA_VERSION = 1
