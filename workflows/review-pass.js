export const meta = {
  name: "review-pass",
  description:
    "Review a change along the refinement goals, then apply every refinement from a task list fixed before any of them starts",
  whenToUse: "Run by the review-and-refine skill after every change to files",
  phases: [
    { title: "Analyse", detail: "one read-only agent per refinement goal, all started together" },
    { title: "Plan", detail: "turn the findings into the final list of refinement tasks" },
    { title: "Refine", detail: "every task spawned at once, each in its own worktree" },
    { title: "Integrate", detail: "land every task on the target change and run the checks" },
  ],
};

const REQUIRED_ARGS = {
  repo: "absolute path of the working copy holding the change",
  vcs: "`jj` or `git`",
  range: "revset or git range selecting the reviewed change, e.g. `main..@-`",
  target: "change or branch the refinements land on",
  checks: "shell command running the formatter, the linters, the type checker and the tests",
};

const missing = Object.keys(REQUIRED_ARGS).filter((key) => typeof args?.[key] !== "string");
if (missing.length) {
  throw new Error(
    `review-pass needs ${missing.map((key) => `\`${key}\` (${REQUIRED_ARGS[key]})`).join(", ")}`,
  );
}

const { repo, vcs, range, target, checks } = args;
const DIFF = vcs === "jj" ? `jj diff -r '${range}' --git` : `git diff ${range}`;
const CONTEXT = `Working copy: ${repo} (${vcs}). The reviewed change is shown by \`${DIFF}\`, run from ${repo}.
${args.summary ? `What the change does: ${args.summary}\n` : ""}Read the produced code together with the code it touches or relates to.`;

const GOALS = [
  "reduce reading complexity, so the next reader follows the code without backtracking",
  "reduce line count for the same behaviour, never by sacrificing clarity",
  "remove every duplication that has no extremely valid structural reason",
  "make each block, branch and function simpler and shorter",
  "make full use of the type system, so invalid states are unrepresentable and intent is carried by types rather than by convention or comments",
  "improve modularity, splitting code into modules until the main code reads as a summary of what happens",
  "replace custom code by a library whenever one does the job, or extract a standalone domain into its own library under `vendor/` in the repo",
  "leave no dead code behind, and no feature rendered useless by a new one: what the change superseded is deleted by the change itself",
  "bring the docs and the examples of everything the change touched back up to date, so nothing documents a behaviour that no longer exists",
];

const FINDINGS = {
  type: "object",
  properties: {
    refinements: {
      type: "array",
      items: {
        type: "object",
        properties: {
          files: { type: "array", items: { type: "string" } },
          what: { type: "string" },
          why: { type: "string" },
        },
        required: ["files", "what", "why"],
      },
    },
  },
  required: ["refinements"],
};

const PLAN = {
  type: "object",
  properties: {
    tasks: {
      type: "array",
      items: {
        type: "object",
        properties: {
          id: { type: "string", pattern: "^[a-z0-9-]+$" },
          files: { type: "array", items: { type: "string" } },
          refinements: { type: "array", items: { type: "string" } },
        },
        required: ["id", "files", "refinements"],
      },
    },
    rejected: {
      type: "array",
      items: {
        type: "object",
        properties: { what: { type: "string" }, why: { type: "string" } },
        required: ["what", "why"],
      },
    },
  },
  required: ["tasks", "rejected"],
};

const REFINED = {
  type: "object",
  properties: {
    change: { type: "string" },
    applied: { type: "array", items: { type: "string" } },
    skipped: {
      type: "array",
      items: {
        type: "object",
        properties: { what: { type: "string" }, why: { type: "string" } },
        required: ["what", "why"],
      },
    },
    newFindings: { type: "array", items: { type: "string" } },
    checksPass: { type: "boolean" },
  },
  required: ["change", "applied", "skipped", "newFindings", "checksPass"],
};

/** Merge the tasks sharing a file, so no two parallel tasks edit the same file. */
function mergeOverlapping(tasks) {
  const merged = [];
  for (const task of tasks) {
    const files = new Set(task.files);
    const overlapping = merged.filter((other) => other.files.some((file) => files.has(file)));
    const group = {
      id: [...overlapping.map((other) => other.id), task.id].join("-"),
      files: [...new Set([...overlapping.flatMap((other) => other.files), ...task.files])],
      refinements: [...overlapping.flatMap((other) => other.refinements), ...task.refinements],
    };
    for (const other of overlapping) merged.splice(merged.indexOf(other), 1);
    merged.push(group);
  }
  return merged;
}

const worktree = (task) => `${repo}/.worktree/refine-${task.id}`;

async function analyse() {
  phase("Analyse");
  const analyses = await parallel(
    GOALS.map(
      (goal, index) => () =>
        agent(
          `${CONTEXT}

You are a read-only reviewer: never edit, write or run anything that changes files.
Your single goal: ${goal}.
Report the refinements serving this goal, each with its files, the concrete change and why it is worth doing.
An empty list is a valid result, never invent refinements to fill it.`,
          { label: `analyse:${index + 1}`, phase: "Analyse", schema: FINDINGS },
        ),
    ),
  );
  const blindGoals = GOALS.filter((_, index) => analyses[index] === null);
  if (blindGoals.length) log(`analysis failed for: ${blindGoals.join("; ")}`);
  const findings = analyses.flatMap((analysis, index) =>
    (analysis?.refinements ?? []).map((finding) => ({ ...finding, goal: GOALS[index] })),
  );
  return { findings, blindGoals };
}

async function plan(findings) {
  phase("Plan");
  const proposal = await agent(
    `${CONTEXT}

Read-only. Independent reviewers proposed the refinements below. Verify each against the code and reject the wrong ones,
the ones not worth doing, the ones contradicting another accepted one and the ones changing behaviour, giving the reason.
Merge duplicates. Turn the accepted ones into tasks: a task holds every refinement touching the same files, as precise
self-contained instructions, and lists every file it will edit, tests included. This list is final: nothing is added later.

${JSON.stringify(findings, null, 2)}`,
    { label: "plan", phase: "Plan", schema: PLAN },
  );
  const tasks = mergeOverlapping(proposal.tasks);
  log(
    `${tasks.length} refinement tasks planned, ${proposal.rejected.length} findings rejected; no task is added after this point`,
  );
  return { tasks, rejected: proposal.rejected };
}

function refinePrompt(task) {
  const setup =
    vcs === "jj"
      ? `with \`jj workspace add ${worktree(task)} --name refine-${task.id} -r '${target}'\`, and describe its change`
      : `with \`git worktree add -b refine-${task.id} ${worktree(task)} ${target}\``;
  const record = vcs === "jj" ? "a described jj change" : "one commit on your branch";
  return `${CONTEXT}

Create your own worktree at ${worktree(task)} based on ${target}, ${setup}.
Work only there, and only on these files: ${task.files.join(", ")}.

Apply these refinements:
${task.refinements.map((refinement, index) => `${index + 1}. ${refinement}`).join("\n")}

- no refactor without a unit test net: check that every unit you rewrite is covered by unit tests, write the missing
  ones first against the current behaviour and see them pass before refactoring; they stay
- a refactor that changes behaviour is a bug: re-run the tests covering what you touched
- never add comments other than documentation comments, never silence a linter or a type checker
- finish by running \`${checks}\` in your worktree, then record your work as ${record}, and report its id
- skip a refinement that turns out wrong and say why; report anything new you notice in newFindings, never act on it`;
}

/** Spawn every task in one batch, so the whole list shows from the start and never grows. */
async function refine(tasks) {
  phase("Refine");
  const results = await parallel(
    tasks.map(
      (task) => () =>
        agent(refinePrompt(task), {
          label: `refine:${task.id}`,
          phase: "Refine",
          model: "sonnet",
          schema: REFINED,
        }),
    ),
  );
  const landed = results.flatMap((result, index) =>
    result?.checksPass ? [{ ...result, task: tasks[index].id }] : [],
  );
  const unfinished = tasks.filter((_, index) => !results[index]?.checksPass);
  if (unfinished.length) log(`unfinished tasks: ${unfinished.map((task) => task.id).join(", ")}`);
  const newFindings = results.flatMap((result) => result?.newFindings ?? []);
  return { landed, unfinished, newFindings };
}

async function integrate(landed) {
  phase("Integrate");
  if (!landed.length) return null;
  const cleanup =
    vcs === "jj" ? "`jj workspace forget` and delete the directory" : "`git worktree remove`";
  return agent(
    `${CONTEXT}

Land these refinement changes on ${target} in ${repo}, one after the other, each staying its own change:
${landed.map((result) => `- task ${result.task}: ${result.change}`).join("\n")}
Their files do not overlap. Then run \`${checks}\` in ${repo}, and remove each task worktree (${cleanup})
once ${repo} holds its change. Report what landed, the check results, and anything that failed.`,
    { label: "integrate", phase: "Integrate" },
  );
}

async function review() {
  const { findings, blindGoals } = await analyse();
  if (!findings.length) {
    log("nothing worth refining");
    return { planned: 0, rejected: [], results: [], unfinished: [], newFindings: [], blindGoals };
  }
  const { tasks, rejected } = await plan(findings);
  const { landed, unfinished, newFindings } = await refine(tasks);
  const integration = await integrate(landed);
  return {
    planned: tasks.length,
    rejected,
    results: landed,
    unfinished,
    newFindings,
    blindGoals,
    integration,
  };
}

return await review();
