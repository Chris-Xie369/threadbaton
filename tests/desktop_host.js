// A disposable simulation for package regression only, never evidence of live Desktop.
const fs = require("node:fs");
const vm = require("node:vm");
const {randomUUID: uid} = require("node:crypto");
const {execFileSync, spawnSync} = require("node:child_process");
const assert = require("node:assert/strict");
const root = process.cwd(), projectId = uid(), owner = process.env.CODEX_THREAD_ID;
const settings = {model:"example", reasoning_effort:"medium", sandbox:"workspace-write",
                  approval_policy:"on-request"};
const home = process.env.CODEX_HOME;
const head = execFileSync("git", ["rev-parse", "HEAD"], {encoding:"utf8"}).trim();
for (const dir of ["sessions","archived_sessions"]) fs.mkdirSync(home + "/" + dir, {recursive:true});
const rows = [], reply = value => ({content:[{text:JSON.stringify(value)}]});
const base = {hostId:"local", cwd:root, projectId};
const coordinate = vm.runInThisContext(fs.readFileSync(
  ".agents/skills/threadbaton/scripts/desktop.js", "utf8"));
const location = (id, archived) =>
  home + (archived ? "/archived_sessions/" : "/sessions/") + "trial-" + id + ".jsonl";
function write(row, type, payload) {
  fs.appendFileSync(location(row.id,false), JSON.stringify({type, payload}) + "\n");
}
function turn(row, prompt, first) {
  const id = uid();
  write(row,"event_msg",{type:"task_started",turn_id:id});
  write(row,"turn_context", {turn_id:id,cwd:root,model:"example",effort:"medium",
    sandbox_policy:{type:"workspace-write"},approval_policy:"on-request"});
  const items = [{type:"functionCallOutput",name:first?"create_thread":"send_message_to_thread",
    output:{text:"<source_thread_id>"+owner+"</source_thread_id><input>"+prompt+"</input>",
            truncated:false}}];
  if (first) {
    assert(!prompt.includes("private goal"));
    items.push({type:"commandExecution",cwd:root,status:"completed",exitCode:0,
      command:"pwd -P && git rev-parse --show-toplevel && git rev-parse HEAD",
      output:{truncated:false,text:[root,root,head,""].join("\n")}});
    items.push({type:"agentMessage",text:prompt.split("\n").at(-1)});
  } else {
    assert(prompt.includes("private goal"));
    const payload = JSON.parse(prompt.split("\n").at(-1));
    const i = rows.length;
    if (i === 2) assert(prompt.includes("change two") && prompt.includes("first.py")
                        && prompt.includes("value=1") && !prompt.includes("uncommitted"));
    for (const name of Object.keys(payload.files)) payload.files[name] = "value="+i+"\n";
    const e = uid();
    items.push({type:"contextCompaction",id:e});
    write(row,"compacted",{window_number:1,first_window_id:"one",previous_window_id:"one",
          window_id:"two",compaction_response_id:e});
    items.push({type:"agentMessage",text:JSON.stringify(payload)});
  }
  write(row,"event_msg",{type:"task_complete",turn_id:id});
  row.turns.unshift({id,items,status:"completed",error:null});
  return id;
}
const api = {
  exec_command({cmd,workdir}) {
    assert.equal(workdir,root);
    const p = spawnSync("/bin/sh", ["-c",cmd], {encoding:"utf8",cwd:root});
    return {exit_code:p.status,output:p.stdout + p.stderr};
  },
  mcp__codex_app__list_projects:()=>reply({projects:[
    {...base,projectKind:"local",isGitRepository:true,path:root}]}),
  mcp__codex_app__list_threads:({archived})=>reply({threads:rows.filter(r=>r.archived===archived)}),
  mcp__codex_app__create_thread({prompt,target,model,thinking}) {
    assert.equal(model,settings.model);
    assert.equal(thinking,settings.reasoning_effort);
    assert(rows.length < 2 && rows.every(r=>r.archived));
    assert.equal(target.projectId,projectId);
    assert.equal(target.environment.type,"local");
    const row = {...base,id:uid(),status:{type:"idle"},model:"example",reasoningEffort:"medium",
                 turns:[],archived:false};
    rows.push(row);
    write(row,"session_meta",{id:row.id,cwd:root,originator:"Codex Desktop",
                              thread_source:"agent_created_thread"});
    turn(row,prompt,true);
    return reply({hostId:"local",threadId:row.id});
  },
  mcp__codex_app__read_thread({threadId}) {
    const row=rows.at(-1);
    assert.equal(threadId,row.id);
    return reply({thread:row,turns:row.turns,page:{hasMore:false,order:"newest_first"}});
  },
  mcp__codex_app__send_message_to_thread({threadId,prompt,model,thinking}) {
    assert.equal(model,settings.model);
    assert.equal(thinking,settings.reasoning_effort);
    const row=rows.at(-1);
    assert(!row.archived && row.id===threadId && row.turns.length===1);
    return reply({threadId,turnId:turn(row,prompt,false)});
  },
  mcp__codex_app__set_thread_archived({threadId,archived}) {
    const row=rows.at(-1);
    assert(archived && !row.archived && row.id===threadId && row.turns.length===2);
    assert(!fs.existsSync(rows.length===1?"first.py":"second.py"));
    row.archived=true;
    fs.renameSync(location(threadId,false),location(threadId,true));
    return reply({threadId,archived});
  }
};
const plan={goal:"private goal",check:"syntax",switch:"milestone",steps:[
  {task:"one",files:["first.py"]},{task:"two",change:"change two",files:["second.py"]}]};
const failure = process.argv[2];
let attempted = 0;
if (failure) {
  const method = {create:"create_thread", send:"send_message_to_thread",
                  archive:"set_thread_archived", unknown:"create_thread"}[failure];
  api["mcp__codex_app__" + method] = () => {
    attempted++;
    return {isError:true, content:[{type:"text", text:failure === "unknown" ? "timeout" :
      "MCP tool call requires approval, but approval policy is never"}]};
  };
}
coordinate(api,{root,authorized:true,plan,settings}).then(result=>{
  assert(!failure);
  assert.equal(result.workers,2);
  assert(rows.every(r=>r.archived && r.turns.length===2));
  console.log(JSON.stringify(result));
}).catch(error=>{
  if (!failure) { console.error(error); process.exitCode=1; return; }
  assert.equal(attempted, 1);
  assert.equal(error.message, failure === "unknown" ? "native_request_unconfirmed" :
               "desktop_approval_unavailable");
  assert(!fs.existsSync("first.py"));
  console.log(JSON.stringify({failure}));
});
