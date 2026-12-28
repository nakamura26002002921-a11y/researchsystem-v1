"use strict";
// 画面の状態管理。チャット画面は chat.js。
const state = { me: null, schema: null, projects: [], workflows: [], node: null };
const $ = (id) => document.getElementById(id);
const SUBVIEWS = ["home-view", "chat-view", "node-view", "create-view", "tasks-view", "password-view", "edit-view", "trace-view"];

function showMessage(text, isError = false) {
  const box = $("message");
  box.textContent = text;
  box.classList.toggle("error", isError);
  box.hidden = false;
}

function hideMessage() {
  $("message").hidden = true;
}

function showView(id) {
  for (const view of SUBVIEWS) $(view).hidden = view !== id;
  hideMessage();
}

function handleError(error) {
  if (error.status === 401) {
    // 古い画面・状態を別の利用者に見せない/使わせないため、すべて破棄して再読み込み。
    location.reload();
    return;
  }
  showMessage(error.message || "エラーが発生しました", true);
}

// 状態を変える送信の前にセッションを再確認する。
// 別タブでログアウト/利用者切り替えがあった場合、古いフォームを送信させない。
async function send(path, body, method = "POST") {
  const me = await api("/api/me");
  if (!state.me || me.id !== state.me.id) {
    location.reload();
    throw new Error("セッションが切り替わりました");
  }
  return api(path, { method, body });
}

async function watchSession() {
  if (!state.me) return;
  try {
    const me = await api("/api/me");
    if (me.id !== state.me.id) location.reload();
  } catch (error) {
    if (error.status === 401) location.reload();
  }
}

function showLogin() {
  state.me = null;
  $("login-view").hidden = false;
  $("app-view").hidden = true;
  $("logout-btn").hidden = true;
  $("mock-badge").hidden = true;
  $("external-badge").hidden = true;
  $("user-label").textContent = "";
}

async function enterApp() {
  state.me = await api("/api/me");
  $("login-view").hidden = true;
  $("app-view").hidden = false;
  $("logout-btn").hidden = false;
  $("user-label").textContent = `${state.me.name} さん`;
  $("mock-badge").hidden = state.me.llm_mode !== "mock";
  $("external-badge").hidden = state.me.llm_external !== true;
  const [schema, projects, workflows] = await Promise.all([
    api("/api/schema"),
    api("/api/projects"),
    api("/api/workflows"),
  ]);
  state.schema = schema;
  state.projects = projects;
  state.workflows = workflows;
  setTypeLabels(schema.type_labels);
  fillSelects();
  renderExamples();
  initChat();
  showView("home-view");
}

function fillSelects() {
  const searchType = $("search-type");
  const createType = $("create-type");
  for (const select of [searchType, createType]) {
    while (select.options.length > (select === searchType ? 1 : 0)) select.remove(select.options.length - 1);
  }
  for (const type of state.schema.node_types) {
    for (const select of [searchType, createType]) {
      const option = el("option", `${typeLabel(type)} (${type})`);
      option.value = type;
      select.appendChild(option);
    }
  }
  const projectSelect = $("create-project");
  while (projectSelect.options.length > 1) projectSelect.remove(projectSelect.options.length - 1);
  for (const project of state.projects) {
    const option = el("option", project.name);
    option.value = String(project.id);
    projectSelect.appendChild(option);
  }
  const taskProject = $("task-project");
  while (taskProject.options.length > 1) taskProject.remove(taskProject.options.length - 1);
  for (const project of state.projects) {
    const option = el("option", project.name);
    option.value = String(project.id);
    taskProject.appendChild(option);
  }
}

function renderExamples() {
  const list = $("example-list");
  clear(list);
  for (const w of state.workflows) {
    for (const question of w.example_questions.slice(0, 2)) {
      const button = el("button", question);
      button.type = "button";
      button.addEventListener("click", () => openChat(question, w.name));
      list.appendChild(button);
    }
  }
}

async function runSearch() {
  try {
    const params = new URLSearchParams({ q: $("search-input").value });
    if ($("search-type").value) params.set("type", $("search-type").value);
    const nodes = await api(`/api/search?${params}`);
    renderResults($("results"), nodes, openNode);
    hideMessage();
  } catch (error) {
    handleError(error);
  }
}

async function openNode(id) {
  try {
    const [node, discussions] = await Promise.all([
      api(`/api/nodes/${encodeURIComponent(id)}`),
      api(`/api/nodes/${encodeURIComponent(id)}/discussions`),
    ]);
    state.node = node;
    renderNodeDetail($("node-view"), node, state.me, {
      projectName: (pid) => {
        const project = state.projects.find((p) => p.id === pid);
        return project ? project.name : `#${pid}`;
      },
      edgeTypes: state.schema.edge_types,
      onEdit: openEdit,
      onTrace: openTrace,
      onBack: () => showView("home-view"),
      onAddEdge: addEdge,
      discussions,
      onDiscuss: addDiscussion,
    });
    showView("node-view");
  } catch (error) {
    handleError(error);
  }
}

async function addDiscussion(targetId, title, body) {
  try {
    await send(`/api/nodes/${encodeURIComponent(targetId)}/discussions`, { title, body });
    await openNode(targetId);
    showMessage("議論を追加しました。");
  } catch (error) {
    handleError(error);
  }
}

async function addEdge(srcId, edgeType, dstId) {
  try {
    await send("/api/edges", { src_id: srcId, type: edgeType, dst_id: dstId });
    await openNode(srcId);
    showMessage("エッジを追加しました。");
  } catch (error) {
    handleError(error);
  }
}

function openEdit(node) {
  $("edit-title").value = node.title;
  $("edit-body").value = node.body;
  $("edit-visibility").value = node.visibility;
  $("edit-sensitivity").value = node.sensitivity;
  $("edit-reason").value = "";
  showView("edit-view");
}

async function submitEdit(event) {
  event.preventDefault();
  try {
    const node = await send(`/api/nodes/${encodeURIComponent(state.node.id)}`, {
      version: state.node.version,
      title: $("edit-title").value,
      body: $("edit-body").value,
      visibility: $("edit-visibility").value,
      sensitivity: $("edit-sensitivity").value,
      reason: $("edit-reason").value,
    }, "PATCH");
    await openNode(node.id);
    showMessage("保存しました。");
  } catch (error) {
    handleError(error);
  }
}

async function submitCreate(event) {
  event.preventDefault();
  try {
    const projectValue = $("create-project").value;
    const node = await send("/api/nodes", {
      type: $("create-type").value,
      title: $("create-title").value,
      body: $("create-body").value,
      project_id: projectValue ? Number(projectValue) : null,
      visibility: $("create-visibility").value,
      sensitivity: $("create-sensitivity").value,
    });
    $("create-form").reset();
    await openNode(node.id);
    showMessage("作成しました。");
  } catch (error) {
    handleError(error);
  }
}

function taskStateLabel(value) {
  return { todo: "未着手", doing: "進行中", done: "完了" }[value] || value;
}

function renderTasks(tasks) {
  const list = $("tasks-list");
  clear(list);
  if (tasks.length === 0) {
    list.appendChild(el("p", "該当するタスクはありません。"));
    return;
  }
  for (const task of tasks) {
    const item = el("div", null, "task-item");
    item.appendChild(el("h3", task.title));
    item.appendChild(el("p", task.body));
    item.appendChild(el("p", `担当: ${task.attrs.assignee} / 期限: ${task.attrs.due || "なし"}`));
    const state = document.createElement("select");
    for (const value of ["todo", "doing", "done"]) {
      const option = el("option", taskStateLabel(value));
      option.value = value;
      option.selected = value === task.attrs.state;
      state.appendChild(option);
    }
    const update = el("button", "状態を保存");
    update.type = "button";
    update.addEventListener("click", async () => {
      try {
        await send(`/api/tasks/${encodeURIComponent(task.id)}/state`, {
          version: task.version, state: state.value,
        }, "PATCH");
        await loadTasks();
        showMessage("タスクの状態を更新しました。");
      } catch (error) {
        handleError(error);
      }
    });
    item.appendChild(state);
    item.appendChild(update);
    list.appendChild(item);
  }
}

async function loadTasks() {
  try {
    const params = new URLSearchParams();
    if ($("tasks-state").value) params.set("state", $("tasks-state").value);
    const tasks = await api(`/api/tasks?${params}`);
    renderTasks(tasks);
    hideMessage();
  } catch (error) {
    handleError(error);
  }
}

async function submitTask(event) {
  event.preventDefault();
  try {
    const projectValue = $("task-project").value;
    await send("/api/tasks", {
      title: $("task-title").value,
      body: $("task-body").value,
      assignee: $("task-assignee").value.trim(),
      due: $("task-due").value || null,
      state: $("task-state").value,
      project_id: projectValue ? Number(projectValue) : null,
      visibility: $("task-visibility").value,
      sensitivity: $("task-sensitivity").value,
    });
    $("task-form").reset();
    await loadTasks();
    showMessage("タスクを作成しました。");
  } catch (error) {
    handleError(error);
  }
}

async function submitPassword(event) {
  event.preventDefault();
  const next = $("password-new").value;
  if (next !== $("password-confirm").value) {
    showMessage("新しいパスワードが一致しません。", true);
    return;
  }
  try {
    await send("/api/password", {
      current_password: $("password-current").value,
      new_password: next,
    });
    $("password-form").reset();
    showMessage("パスワードを変更しました。");
  } catch (error) {
    handleError(error);
  }
}

function openTrace(id) {
  state.traceRoot = id;
  showView("trace-view");
  loadTrace();
}

async function loadTrace() {
  try {
    const params = new URLSearchParams({
      direction: $("trace-direction").value,
      depth: $("trace-depth").value || "4",
    });
    const data = await api(`/api/nodes/${encodeURIComponent(state.traceRoot)}/trace?${params}`);
    renderTraceTree($("trace-tree"), data.nodes, openNode);
  } catch (error) {
    handleError(error);
  }
}

function wire() {
  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/api/login", {
        method: "POST",
        body: { name: $("login-name").value.trim(), password: $("login-password").value },
      });
      $("login-password").value = "";
      await enterApp();
    } catch (error) {
      showMessage(error.message || "ログインに失敗しました", true);
    }
  });
  $("logout-btn").addEventListener("click", async () => {
    try {
      await api("/api/logout", { method: "POST", body: {} });
    } finally {
      location.reload();
    }
  });
  window.addEventListener("focus", watchSession);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) watchSession();
  });
  $("search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    runSearch();
  });
  $("nav-home").addEventListener("click", () => showView("home-view"));
  $("nav-chat").addEventListener("click", () => openChat());
  $("nav-create").addEventListener("click", () => showView("create-view"));
  $("nav-tasks").addEventListener("click", () => {
    showView("tasks-view");
    loadTasks();
  });
  $("nav-password").addEventListener("click", () => showView("password-view"));
  $("create-cancel").addEventListener("click", () => showView("home-view"));
  $("create-form").addEventListener("submit", submitCreate);
  $("task-form").addEventListener("submit", submitTask);
  $("tasks-state").addEventListener("change", loadTasks);
  $("password-form").addEventListener("submit", submitPassword);
  $("edit-form").addEventListener("submit", submitEdit);
  $("edit-cancel").addEventListener("click", () => openNode(state.node.id));
  $("trace-form").addEventListener("submit", (event) => {
    event.preventDefault();
    loadTrace();
  });
  $("trace-back").addEventListener("click", () => openNode(state.traceRoot));
}

wire();
api("/api/me").then(() => enterApp()).catch(() => showLogin());
