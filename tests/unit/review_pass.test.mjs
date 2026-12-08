import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";

const SCRIPT = new URL("../../workflows/review-pass.js", import.meta.url);
const AsyncFunction = (async () => {}).constructor;

const ARGS = {
  repo: "/repo",
  vcs: "jj",
  range: "main..@-",
  target: "@",
  checks: "make check",
};

function analysis(refinements = []) {
  return { refinements };
}

function plan(tasks, rejected = []) {
  return { tasks, rejected };
}

function refined(task) {
  return {
    change: `change-${task}`,
    applied: ["done"],
    skipped: [],
    newFindings: [],
    checksPass: true,
  };
}

/** Build the answer callback of a run whose agents all succeed, except the `overrides` by label. */
function answering(tasks, overrides = {}) {
  return (label) => {
    if (label in overrides) return overrides[label];
    if (label.startsWith("analyse:")) return analysis([{ files: ["a.py"], what: "x", why: "y" }]);
    if (label === "plan") return plan(tasks);
    if (label.startsWith("refine:")) return refined(label.slice("refine:".length));
    return "integrated";
  };
}

/**
 * Run the workflow script against stubbed workflow hooks.
 *
 * `answer(label)` returns what the agent labelled `label` hands back.
 * Every agent call is recorded with the `parallel()` batch it was spawned in.
 */
async function runWorkflow({ args = ARGS, answer }) {
  const body = readFileSync(SCRIPT, "utf8").replace(/^export const meta/m, "const meta");
  const calls = [];
  const logs = [];
  let batch = null;
  let batches = 0;
  const agent = async (prompt, opts = {}) => {
    calls.push({ label: opts.label, batch, prompt });
    return answer(opts.label ?? "");
  };
  const parallel = async (thunks) => {
    batch = batches++;
    const pending = thunks.map((thunk) => thunk().catch(() => null));
    batch = null;
    return Promise.all(pending);
  };
  const pipeline = () => {
    throw new Error("pipeline is not expected");
  };
  const phase = () => {};
  const log = (message) => logs.push(message);
  const run = new AsyncFunction("agent", "parallel", "pipeline", "phase", "log", "args", body);
  const result = await run(agent, parallel, pipeline, phase, log, args);
  return { result, calls, logs };
}

function labelled(calls, prefix) {
  return calls.filter((call) => call.label.startsWith(prefix));
}

describe("review-pass workflow", () => {
  it("starts every analysis agent in a single batch", async () => {
    const { calls } = await runWorkflow({ answer: () => analysis() });

    const analyses = labelled(calls, "analyse:");
    assert.equal(analyses.length, 9);
    assert.equal(new Set(analyses.map((call) => call.batch)).size, 1);
  });

  it("stops after the analysis when nothing is worth refining", async () => {
    const { result, calls } = await runWorkflow({ answer: () => analysis() });

    assert.deepEqual(labelled(calls, "plan"), []);
    assert.deepEqual(result, {
      planned: 0,
      rejected: [],
      landed: [],
      unfinished: [],
      newFindings: [],
      blindGoals: [],
      integration: null,
    });
  });

  it("spawns every planned task at once, before any of them lands", async () => {
    const { calls, logs } = await runWorkflow({
      answer: answering([
        { id: "a", files: ["a.py"], refinements: ["r1"] },
        { id: "b", files: ["b.py"], refinements: ["r2"] },
        { id: "c", files: ["c.py"], refinements: ["r3"] },
      ]),
    });

    const refinements = labelled(calls, "refine:");
    assert.equal(refinements.length, 3);
    assert.equal(new Set(refinements.map((call) => call.batch)).size, 1);
    assert.notEqual(refinements[0].batch, null);
    assert.ok(logs.some((line) => line.includes("3 refinement tasks")));
  });

  it("merges planned tasks that share a file into one task", async () => {
    const { calls, result } = await runWorkflow({
      answer: answering([
        { id: "a", files: ["a.py"], refinements: ["r1"] },
        { id: "b", files: ["b.py", "a.py"], refinements: ["r2"] },
        { id: "c", files: ["b.py", "c.py"], refinements: ["r3"] },
        { id: "d", files: ["d.py"], refinements: ["r4"] },
      ]),
    });

    const refinements = labelled(calls, "refine:");
    assert.equal(refinements.length, 2);
    const merged = refinements.find((call) => call.prompt.includes("r1"));
    for (const instruction of ["r1", "r2", "r3"]) assert.ok(merged.prompt.includes(instruction));
    assert.equal(result.planned, 2);
  });

  it("works each task in its own worktree and integrates them once", async () => {
    const { calls } = await runWorkflow({
      answer: answering([
        { id: "a", files: ["a.py"], refinements: ["r1"] },
        { id: "b", files: ["b.py"], refinements: ["r2"] },
      ]),
    });

    const [first, second] = labelled(calls, "refine:");
    assert.match(first.prompt, /\/repo\/\.worktree\/refine-a/);
    assert.match(second.prompt, /\/repo\/\.worktree\/refine-b/);
    const integrations = labelled(calls, "integrate");
    assert.equal(integrations.length, 1);
    assert.match(integrations[0].prompt, /change-a/);
  });

  it("reports the tasks that failed instead of dropping them", async () => {
    const { result } = await runWorkflow({
      answer: answering(
        [
          { id: "a", files: ["a.py"], refinements: ["r1"] },
          { id: "b", files: ["b.py"], refinements: ["r2"] },
          { id: "c", files: ["c.py"], refinements: ["r3"] },
        ],
        {
          "refine:a": null,
          "refine:b": { ...refined("b"), checksPass: false },
        },
      ),
    });

    assert.deepEqual(
      result.unfinished.map((task) => task.id),
      ["a", "b"],
    );
  });

  it("rejects a vcs that is neither jj nor git", async () => {
    await assert.rejects(
      runWorkflow({ args: { ...ARGS, vcs: "hg" }, answer: () => analysis() }),
      /vcs/,
    );
  });

  it("rejects a run missing its arguments", async () => {
    await assert.rejects(runWorkflow({ args: { repo: "/repo" }, answer: () => analysis() }), /vcs/);
  });
});
