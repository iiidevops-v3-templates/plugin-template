"use strict";

const TEXTS = {
  en: {
    checks: "Checks",
    notes: "Notes of this project",
    noteText: "Text of the note",
    add: "Add",
    files: "Files of this project",
    file: "File to upload",
    upload: "Upload",
    download: "Download",
    members: "Members, as the platform told the plugin",
    events: "Events, as the platform told the plugin",
    refresh: "Refresh",
    allEvents: "Show those of all projects and users (administrators)",
    none: "None yet",
    good: "OK",
    bad: "Failed",
    waiting: "Not tried yet",
    received: "Received",
    type: "Event",
    times: "Times",
    data: "Data",
    chooseFile: "Choose a file first",
    check_page: "The page knows its project, language and theme",
    check_service: "The service answers, with its database",
    check_user: "The service asks the platform who you are",
    check_password: "The service got the password from the settings",
    check_comparison: "The service compared itself with the platform",
    check_note: "Add a note",
    check_upload: "Upload a file",
    check_download: "Download a file",
  },
  "zh-TW": {
    checks: "檢查結果",
    notes: "這個專案的筆記",
    noteText: "筆記內容",
    add: "新增",
    files: "這個專案的檔案",
    file: "要上傳的檔案",
    upload: "上傳",
    download: "下載",
    members: "成員（由平台告知外掛）",
    events: "事件（由平台告知外掛）",
    refresh: "重新整理",
    allEvents: "顯示所有專案與使用者的事件（限管理員）",
    none: "目前沒有資料",
    good: "成功",
    bad: "失敗",
    waiting: "尚未測試",
    received: "收到時間",
    type: "事件",
    times: "次數",
    data: "內容",
    chooseFile: "請先選擇檔案",
    check_page: "頁面取得專案、語言與佈景主題",
    check_service: "服務與它的資料庫有回應",
    check_user: "服務向平台查詢您是誰",
    check_password: "服務收到設定中的密碼",
    check_comparison: "服務已與平台完整比對",
    check_note: "新增筆記",
    check_upload: "上傳檔案",
    check_download: "下載檔案",
  },
};
const CHECKS = ["page", "service", "user", "password", "comparison", "note", "upload", "download"];

const $ = (id) => document.getElementById(id);
const results = {}; // of the checks: { state: "good" | "bad", detail }
let project; // its id
let texts = TEXTS.en;
let locale = "en";
let data = { events: [] };

/** Text is only ever added as text: names and notes come from people. */
const element = (tag, content, properties = {}) => {
  const made = Object.assign(document.createElement(tag), properties);
  made.append(...[content].flat());
  return made;
};
const time = (value) => new Date(value).toLocaleString(locale);

// --- the service --- //

/** The platform adds a token for the user, checks the project and passes the request on to the service. */
async function call(path, init) {
  const response = await DevOpsPlugin.fetch(path, init);
  if (response.ok) return response;
  const problem = await response.json().catch(() => ({})); // of the service, or of the platform before it
  throw new Error(`${response.status} ${problem.message ?? problem.detail ?? ""}`);
}
const get = async (path) => (await call(path)).json();
const inProject = (path) => `/projects/${project}${path}`;

/** Runs `action` and shows what came of it. It returns the detail to show. */
async function check(name, action) {
  try {
    results[name] = { state: "good", detail: (await action()) ?? "" };
  } catch (error) {
    results[name] = { state: "bad", detail: error.message };
  }
  showChecks();
}

// --- showing --- //

function showChecks() {
  $("checks").replaceChildren(
    ...CHECKS.map((name) => {
      const { state, detail = "" } = results[name] ?? {};
      const cell = element("td", texts[state ?? "waiting"]);
      if (state) cell.dataset.state = state;
      return element("tr", [element("td", texts[`check_${name}`]), cell, element("td", detail)]);
    }),
  );
}

function showList(id, items, show) {
  $(id).replaceChildren(...(items.length ? items.map(show) : [element("li", texts.none)]));
}

function showEvents(events) {
  const head = element("tr", ["received", "type", "times", "data"].map((name) => element("th", texts[name])));
  const rows = events.map((event) =>
    element("tr", [
      element("td", time(event.received_at)),
      element("td", event.type),
      element("td", String(event.times)),
      element("td", element("code", JSON.stringify(event.data))),
    ]),
  );
  $("events").replaceChildren(head, ...(rows.length ? rows : [element("tr", element("td", texts.none))]));
}

function showTexts() {
  document.documentElement.lang = locale;
  document.querySelectorAll("[data-text]").forEach((node) => (node.textContent = texts[node.dataset.text]));
  document.querySelectorAll("[data-label]").forEach((node) => (node.ariaLabel = texts[node.dataset.label]));
}

// --- loading --- //

async function loadNotes() {
  showList("notes", await get(inProject("/notes")), (note) =>
    element("li", `${note.text} (${note.author}, ${time(note.at)})`),
  );
}

async function loadFiles() {
  showList("files", await get(inProject("/files")), (file) => {
    const button = element("button", texts.download, {
      onclick: () =>
        check("download", async () => {
          await DevOpsPlugin.download(inProject(`/files/${file.id}`), file.name);
          return file.name;
        }),
    });
    return element("li", [`${file.name} (${file.size} bytes, ${time(file.at)}) `, button]);
  });
}

async function load() {
  showTexts();
  showChecks();
  await check("service", async () => {
    data = await get(inProject("/overview"));
    $("greeting").textContent = data.greeting;
    $("members").textContent = data.members.map(({ username, role }) => `${username} (${role})`).join(", ") || texts.none;
    showEvents(data.events);
    await Promise.all([loadNotes(), loadFiles()]);
    return data.version;
  });
  if (results.service.state === "good") {
    await check("password", () => {
      if (!data.has_password) throw new Error();
    });
    await check("comparison", () => {
      if (!data.comparison.includes("UTC")) throw new Error(data.comparison);
      return data.comparison;
    });
  }
  await check("user", async () => {
    const user = await get("/me");
    return `${user.full_name} (${user.username})`;
  });
}

// --- what people do --- //

const upload = (name, body) =>
  call(inProject(`/files?name=${encodeURIComponent(name)}`), { method: "POST", body }).then((answer) => answer.json());

// A page cannot submit a form, so it handles clicks
$("add-note").onclick = () =>
  check("note", async () => {
    await call(inProject("/notes"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("note").value }),
    });
    $("note").value = "";
    await loadNotes();
  });

$("add-file").onclick = () =>
  check("upload", async () => {
    const [file] = $("file").files;
    if (!file) throw new Error(texts.chooseFile);
    await upload(file.name, file);
    await loadFiles();
    return file.name;
  });

$("refresh").onclick = load;
$("all-events").onclick = async () => {
  try {
    showEvents(await get("/received-events"));
  } catch (error) {
    $("events").replaceChildren(element("tr", element("td", error.message)));
  }
};

DevOpsPlugin.onContext((context) => {
  locale = context.locale in TEXTS ? context.locale : "en";
  texts = TEXTS[locale];
  document.documentElement.dataset.theme = context.theme;
  project = context.project.id;
  results.page = { state: "good", detail: `${context.project.name}, ${context.locale}, ${context.theme}` };
  load();
});
