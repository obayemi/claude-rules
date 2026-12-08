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
    task,
    change: `change-${task}`,
    applied: ["done"],
    skipped: [],
    newFindings: [],
    checksPass: true,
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
    calls.push({ label: opts.label, phase: opts.phase, batch, prompt, opts });
    return answer(opts.label ?? "", prompt);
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
    assert.equal(result.planned, 0);
  });

  it("spawns every planned task at once, before any of them lands", async () => {
    const { calls, logs } = await runWorkflow({
      answer: (label) => {
        if (label.startsWith("analyse:"))
          return analysis([{ files: ["a.py"], what: "x", why: "y" }]);
        if (label === "plan")
          return plan([
            { id: "a", files: ["a.py"], refinements: ["r1"] },
            { id: "b", files: ["b.py"], refinements: ["r2"] },
            { id: "c", files: ["c.py"], refinements: ["r3"] },
          ]);
        if (label.startsWith("refine:")) return refined(label.slice("refine:".length));
        return "integrated";
      },
    });

    const refinements = labelled(calls, "refine:");
    assert.equal(refinements.length, 3);
    assert.equal(new Set(refinements.map((call) => call.batch)).size, 1);
    assert.notEqual(refinements[0].batch, null);
    assert.ok(logs.some((line) => line.includes("3 refinement tasks")));
  });

  it("merges planned tasks that share a file into one task", async () => {
    const { calls, result } = await runWorkflow({
      answer: (label) => {
        if (label.startsWith("analyse:"))
          return analysis([{ files: ["a.py"], what: "x", why: "y" }]);
        if (label === "plan")
          return plan([
            { id: "a", files: ["a.py"], refinements: ["r1"] },
            { id: "b", files: ["b.py", "a.py"], refinements: ["r2"] },
            { id: "c", files: ["b.py", "c.py"], refinements: ["r3"] },
            { id: "d", files: ["d.py"], refinements: ["r4"] },
          ]);
        if (label.startsWith("refine:")) return refined(label.slice("refine:".length));
        return "integrated";
      },
    });

    const refinements = labelled(calls, "refine:");
    assert.equal(refinements.length, 2);
    const merged = refinements.find((call) => call.prompt.includes("r1"));
    for (const instruction of ["r1", "r2", "r3"]) assert.ok(merged.prompt.includes(instruction));
    assert.equal(result.planned, 2);
  });

  it("works each task in its own worktree and integrates them once", async () => {
    const { calls } = await runWorkflow({
      answer: (label) => {
        if (label.startsWith("analyse:"))
          return analysis([{ files: ["a.py"], what: "x", why: "y" }]);
        if (label === "plan")
          return plan([
            { id: "a", files: ["a.py"], refinements: ["r1"] },
            { id: "b", files: ["b.py"], refinements: ["r2"] },
          ]);
        if (label.startsWith("refine:")) return refined(label.slice("refine:".length));
        return "integrated";
      },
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
      answer: (label) => {
        if (label.startsWith("analyse:"))
          return analysis([{ files: ["a.py"], what: "x", why: "y" }]);
        if (label === "plan")
          return plan([
            { id: "a", files: ["a.py"], refinements: ["r1"] },
            { id: "b", files: ["b.py"], refinements: ["r2"] },
            { id: "c", files: ["c.py"], refinements: ["r3"] },
          ]);
        if (label === "refine:a") return null;
        if (label === "refine:b") return { ...refined("b"), checksPass: false };
        if (label.startsWith("refine:")) return refined(label.slice("refine:".length));
        return "integrated";
      },
    });

    assert.deepEqual(
      result.unfinished.map((task) => task.id),
      ["a", "b"],
    );
  });

  it("rejects a run missing its arguments", async () => {
    await assert.rejects(runWorkflow({ args: { repo: "/repo" }, answer: () => analysis() }), /vcs/);
  });
});
