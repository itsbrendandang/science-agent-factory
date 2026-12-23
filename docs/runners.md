# Runners

Runners define the execution environment used by workers and scorers. They live under [`runners/<name>.yaml`](../runners/).

## `linux-science`

Defined in [`runners/linux-science.yaml`](../runners/linux-science.yaml):

- **OS / Arch:** `linux` / `x86_64`
- **Base Image:** `node:22-bookworm`
- **Tooling installed by `setupCommands`:** `ca-certificates`, `curl`, `git`, `python3`, `python3-venv`, `jq`, `ripgrep`, and [`uv`](https://docs.astral.sh/uv/) for Python 3.12 environments.
- **Safety defaults:** Appends `NO_PAID_CALLS=1` and `PAID_SWITCH_LOCKED=1` to `~/.bashrc` so verification and tests fail closed against billed API or model calls.

## Local Use

You can reproduce the same environment locally with Docker:

```bash
docker run --rm -it \
  -e NO_PAID_CALLS=1 \
  -e PAID_SWITCH_LOCKED=1 \
  -v "$PWD:/work" -w /work \
  node:22-bookworm bash
```
