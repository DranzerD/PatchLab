# Audit environment

Windows x64, OS build 26300. CPython 3.11.9, Ollama 0.40.17, Docker Engine 29.9.2. No forced CPU flag. Device placement, electricity consumption and background system load were not recorded for individual trials.

Model tag qwen3:4b, digest 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7. The image digest, source fingerprints, normalized split fingerprints, inference seeds, output-token ceilings and pipeline fingerprint are recorded per trial. Dependency versions are in requirements-audit.txt. That dependency set installed successfully into a clean environment and passed pip check.

Trial order is encoded by patchlab/benchmark.py. Use scripts/analyze.py for the audit matrix. The earlier patchlab.summary command is a descriptive per-task utility and does not enforce matching configurations.
