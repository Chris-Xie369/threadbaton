// Foreground Codex Desktop adapter. This function is called by the authorized
// coordinator only. Its host argument supplies the official native tool calls.
(async function coordinate(host, options, report = () => {}) {
  const {root, plan, settings, authorized} = options;
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  const check = (ok, reason) => { if (!ok) throw new Error(reason); };
  const unpack = response => {
    check(response && !response.isError, "native_request_unconfirmed");
    return JSON.parse(response.content[0].text);
  };
  async function writeReceipt(response) {
    // Only the host's exact pre-dispatch rejection rules out a lost receipt.
    if (response?.isError === true && response.content?.length === 1 &&
        response.content[0]?.text === "MCP tool call requires approval, but approval policy is never") {
      await local("denied");
      throw new Error("desktop_approval_unavailable");
    }
    return unpack(response);
  }
  check(typeof root === "string" && root.startsWith("/") && authorized === true,
        "explicit_project_authorization_required");
  for (const name of ["list_projects", "list_threads", "read_thread", "create_thread",
                       "send_message_to_thread", "set_thread_archived"]) {
    check(typeof host["mcp__codex_app__" + name] === "function", "native_tools_unavailable");
  }

  let state;
  function requestCommand(action, params = {}) {
    const guard = state ? {run: state.run, seq: state.seq} : {};
    const request = JSON.stringify({action, ...guard, ...params});
    check(!/[\r\n]/.test(request), "invalid_input");
    // Keep data out of shell syntax. Never convert response text to code.
    return "python3 -IB .agents/skills/threadbaton/scripts/coordinator.py " +
      "<<'THREADBATON_DATA'\n" + request + "\nTHREADBATON_DATA";
  }
  async function local(action, params = {}) {
    const cmd = requestCommand(action, params);
    let proc = await host.exec_command({cmd, workdir: root, yield_time_ms: 30000,
                                        max_output_tokens: 45000});
    if (proc.session_id) {
      proc = await host.write_stdin({session_id: proc.session_id, chars: "", yield_time_ms: 90000});
    }
    check(!proc.session_id, "local_outcome_unknown");
    let data;
    try { data = JSON.parse(proc.output); } catch { throw new Error("local_response_invalid"); }
    check(proc.exit_code === 0 && !data.blocked, data.blocked || "local_action_failed");
    const changed = !state || state.phase !== data.phase || data.count !== state.count;
    state = data;
    if (changed || state.paused) report({
      phase: state.phase, step: state.steps_done, workers: state.workers.length,
      count: state.count, paused: state.paused, reason: state.reason,
      tests: state.result?.tests, files: Object.keys(state.result?.outputs || {}),
      timing: state.result?.timing, max_gap: state.result?.max_gap
    });
  }

  async function project() {
    const all = unpack(await host.mcp__codex_app__list_projects({})).projects;
    const matches = all.filter(p => p.path === root && p.hostId === "local"
                                  && p.projectKind === "local" && p.isGitRepository === true);
    check(matches.length === 1 && matches[0].projectId, "project_not_unique");
    if (state) check(matches[0].projectId === state.project, "project_changed");
    return matches[0].projectId;
  }

  async function listed(archived, wanted) {
    const found = new Set();
    let cursor;
    for (let page = 0; page < 10; page++) {
      const result = unpack(await host.mcp__codex_app__list_threads({
        mode: "history", source: "codex", hostId: "local", limit: 50, archived, cursor
      }));
      for (const t of result.threads) {
        if (wanted.includes(t.id)) {
          check(t.hostId === "local" && t.projectId === state.project && t.cwd === root,
                "worker_project_changed");
          found.add(t.id);
        } else if (!archived && t.id !== state.owner && t.cwd === root) {
          const status = t.status?.type || t.status;
          check(["idle", "notLoaded"].includes(status), "another_worker_active");
        }
      }
      if (found.size === wanted.length || !result.nextCursor) return found.size === wanted.length;
      cursor = result.nextCursor;
    }
    throw new Error("history_search_incomplete");
  }

  async function membership(allArchived = false) {
    await project();
    const ids = state.workers;
    const old = allArchived ? ids : ids.slice(0, -1);
    const active = allArchived ? [] : ids.slice(-1);
    for (let attempt = 0; attempt < 12; attempt++) {
      if (await listed(false, active) && (!old.length || await listed(true, old))) return;
      await wait(1000); // Only retry reading the exact receipt. Never create again.
    }
    throw new Error("worker_not_listed");
  }

  const read = async (threadId, detail) => {
    const result = unpack(await host.mcp__codex_app__read_thread({
      threadId, hostId: "local", includeTurns: true, turnLimit: 3, itemLimit: 100,
      includeOutputs: detail, maxOutputCharsPerItem: detail ? 20000 : 0
    }));
    const {thread, turns, page} = result;
    check(thread.id === threadId && thread.cwd === root && thread.hostId === "local",
          "wrong_thread");
    check(page?.hasMore === false && page.order === "newest_first" &&
          !page.nextCursor && !turns.some(t => t.nextItemCursor), "incomplete_history");
    return result;
  };

  function sampleOf({thread, turns}, detail) {
    const sample = {
      id: thread.id, cwd: thread.cwd, hostId: thread.hostId, model: thread.model,
      reasoningEffort: thread.reasoningEffort, status: thread.status?.type, complete: true,
      turns: turns.map(t => ({
        id: t.id, status: t.status, error: !!t.error,
        compactions: t.items.filter(i => i.type === "contextCompaction").map(i => i.id)
      }))
    };
    if (detail) {
      const items = turns[0].items;
      const delegation = items.filter(i => i.type === "functionCallOutput");
      const first = turns.length === 1;
      check(delegation.length === 1 && delegation[0].name ===
            (first ? "create_thread" : "send_message_to_thread") &&
            delegation[0].output?.truncated === false, "wrong_delegation");
      const from = delegation[0].output.text.match(/<source_thread_id>([^<]+)<\/source_thread_id>/);
      sample.source = from?.[1];
      sample.clean = items.every(i => {
        if (i.type === "commandExecution") {
          return first && i.cwd === root && i.status === "completed" && i.exitCode === 0;
        }
        return ["agentMessage", "reasoning", "contextCompaction", "functionCallOutput",
                "plan"].includes(i.type);
      });
      sample.commands = items.filter(i => i.type === "commandExecution");
      const last = items.filter(i => i.type === "agentMessage").at(-1);
      check(last?.text && !last.truncated, "missing_answer");
      sample.answer = last.text;
    }
    return sample;
  }

  async function watch() {
    const worker = state.workers.at(-1);
    const count = state.phase === "identifying" ? 1 : 2;
    let follower, timing;
    if (count === 2) {
      follower = await host.exec_command({cmd: requestCommand("follow"), workdir: root,
                                          yield_time_ms: 250, max_output_tokens: 1000});
    }
    let idle = null;
    const started = Date.now();
    while (Date.now() - started < 900000) {
      const data = await read(worker, false);
      if (data.turns.length < count && Date.now() - started < 15000) {
        await wait(750);
        continue;
      }
      check(data.turns.length === count, "unexpected_turn_count");
      const top = data.turns[0];
      const ended = top.status === "completed" && data.thread.status?.type === "idle";
      const detail = ended && idle === top.id;
      const full = detail ? await read(worker, true) : data;
      check(full.turns[0]?.id === top.id, "turn_changed");
      if (detail) {
        await membership();
        if (follower && !timing) {
          if (follower.session_id) {
            follower = await host.write_stdin({session_id: follower.session_id, chars: "",
                                               yield_time_ms: 10000, max_output_tokens: 1000});
          }
          check(follower.exit_code === 0, "passive_observer_incomplete");
          timing = JSON.parse(follower.output);
        }
      }
      await local("sample", {sample: {...sampleOf(full, detail), timing}});
      if (state.paused || !["identifying", "working"].includes(state.phase)) return;
      idle = ended ? top.id : null;
      await wait(ended ? 350 : 2000);
    }
    throw new Error("observation_timeout");
  }

  async function issue() {
    const create = state.phase === "ready";
    await membership(create);
    await local("intent");
    const prompt = state.prompt;
    // A pause or a checkout change during the intent report cancels dispatch.
    await local("dispatch");
    const threadId = state.workers.at(-1);
    if (state.phase === "creating") {
      const receipt = await writeReceipt(await host.mcp__codex_app__create_thread({
        target: {type: "project", projectId: state.project, environment: {type: "local"}},
        title: "ThreadBaton · " + (state.steps_done + 1),
        model: state.settings.model, thinking: state.settings.reasoning_effort, prompt
      }));
      check(receipt.hostId === "local" && receipt.threadId, "creation_not_confirmed");
      await local("receipt", {thread: receipt.threadId});
    } else if (state.phase === "sending") {
      const receipt = await writeReceipt(await host.mcp__codex_app__send_message_to_thread({
        threadId, hostId: "local", prompt,
        model: state.settings.model, thinking: state.settings.reasoning_effort
      }));
      check(receipt.threadId === threadId && receipt.turnId, "send_not_confirmed");
      await local("receipt", {thread: threadId, turn: receipt.turnId});
    } else if (state.phase === "archiving") {
      check(threadId && threadId !== state.owner, "archive_guard");
      const receipt = await writeReceipt(await host.mcp__codex_app__set_thread_archived({
        threadId, hostId: "local", source: "codex", archived: true
      }));
      check(receipt.threadId === threadId && receipt.archived === true, "archive_not_confirmed");
      await local("receipt", {thread: threadId, archived: true});
    } else throw new Error("invalid_intent");
  }

  const projectId = await project();
  if (options.resume !== undefined) {
    check(!plan && !settings && /^[a-f0-9]{12}$/.test(options.resume), "invalid_resume");
    await local("resume", {authorized, checkpoint: options.resume, project: projectId});
  } else {
    await local("start", {authorized, plan, settings, project: projectId});
  }
  while (!state.paused && !["done", "stopped"].includes(state.phase)) {
    if (["ready", "identified", "proposed"].includes(state.phase)) {
      await issue();
    } else if (["identifying", "working"].includes(state.phase)) {
      await membership();
      await watch();
    } else if (state.phase === "checking_archive") {
      await membership(true);
      await local("archive_checked", {thread: state.workers.at(-1)});
    } else if (state.phase === "retired") {
      await membership(true);
      await local("apply");
    } else throw new Error("unknown_outcome_do_not_retry");
  }
  return {phase: state.phase, paused: state.paused, reason: state.reason,
          steps_done: state.steps_done, workers: state.workers.length};
})
