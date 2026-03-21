# File Doctor

## Purpose
Autonomously detect, fix, and re-run a broken `.m` MATLAB script, then enforce a
numeric output constraint by iteratively reducing the controller gain (Kp) until the
simulation result is within bounds.

This is MatClaw's **self-healing** skill — it demonstrates the full Research → Plan →
Execute loop on a real engineering problem that requires both code understanding and math.

## When to Use
- User reports a script is crashing or producing wrong output.
- Phrases like "crashing", "fix this script", "fix the math", "self heal", "fix and run".
- The user specifies an output constraint: "keep the output under 100".

## RPI Loop

### Research
- Read the `.m` file from disk (guarded by `file_access.guard_file_access()`).
- Run the file in MATLAB to capture the live error message.

### Plan
- Parse any numeric constraint from the user's sentence (e.g. "under 100" → 100.0).
- Prepare context: original source, crash error, constraint value.

### Execute
1. **Bug fix phase** — invoke `DebugAgent.analyze_and_fix_file()` to repair crashes
   (type errors, undefined variables, dimension mismatches) via LLM + heuristics.
   The agent writes a `.bak` backup then overwrites the source file.
2. **Constraint-check loop** — run the fixed file; if the printed `Final Result: X`
   exceeds the constraint, reduce `Kp` in the source by 10× and re-run (up to 8 times).
   With `Kp = 1 000 000` and constraint `< 100`, 6 reductions reach `Kp = 1.0` → output = 50.

## Inputs

| Parameter | Type | Description |
|-----------|------|-------------|
| `file_path` | `str` | Path to the `.m` file (relative or absolute). |
| `constraint` | `float` (optional) | Maximum acceptable value of `Final Result:`. |
| `constraint_text` | `str` (optional) | Full user sentence, passed to LLM as context. |

## Outputs (`SkillResult.data` fields)

| Field | Type | Description |
|-------|------|-------------|
| `bugs_found` | `list[str]` | Error messages found and fixed. |
| `original_code` | `str` | Source before any modifications. |
| `fixed_code` | `str` | Source after all modifications. |
| `final_output` | `float \| None` | Value parsed from `Final Result:` line. |
| `constraint` | `float \| None` | The constraint passed in. |
| `constraint_met` | `bool` | True if `final_output <= constraint`. |
| `iterations` | `int` | Number of Kp-halving iterations performed. |
| `applied_to_source` | `bool` | True if the fix was written back to the file. |

## Example

**Broken file:**
```matlab
motor_data.gain = '5.0';   % BUG 1: string, not number
Kp = 1000000;              % BUG 2: gain too high
output = time * Kp * motor_data.gain;
disp(['Final Result: ', num2str(output(end))]);
```

**User trigger:**
> "MatClaw, this script is crashing. Fix the math errors and find a gain that keeps the output under 100. test_control.m"

**Result:**
- BUG 1 fixed: `motor_data.gain = 5.0`
- BUG 2 fixed: `Kp` reduced from 1 000 000 → 1.0 over 6 iterations
- Final output: `50` ✅ (< 100)
